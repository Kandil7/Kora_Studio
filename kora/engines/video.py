"""Video assembly engine — timeline to MP4 via FFmpeg.

Reference: docs/17-quality-control-pipeline.md, docs/09-runtime-flows.md
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from pydantic import BaseModel


def detect_nvenc() -> bool:
    """Detect if NVENC (NVIDIA GPU encoding) is available in FFmpeg."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-encoders"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return "h264_nvenc" in result.stdout
    except Exception:
        return False


class VideoConfig(BaseModel):
    """Video rendering configuration."""

    fps: int = 30
    resolution: tuple[int, int] = (1920, 1080)
    codec: str = "libx264"
    audio_codec: str = "aac"
    bitrate: str = "4M"
    preset: str = "medium"
    crf: int = 23
    pixel_format: str = "yuv420p"
    use_gpu: bool = False


class VideoResult(BaseModel):
    """Result of video assembly."""

    success: bool = False
    output_path: str = ""
    duration_seconds: float = 0.0
    file_size_bytes: int = 0
    error: str = ""
    ffmpeg_output: str = ""


class VideoAssembler:
    """Assembles audio and images into video using FFmpeg."""

    def __init__(self, config: VideoConfig | None = None) -> None:
        self._config = config or VideoConfig()

    def assemble_from_audio(
        self,
        audio_path: str,
        output_path: str,
        background_image: str | None = None,
        subtitle_text: str | None = None,
        progress_callback: callable | None = None,
    ) -> VideoResult:
        """Assemble video from audio with optional background image.

        Args:
            progress_callback: Called as progress_callback(progress_pct: float 0.0-1.0)
                              during rendering. Only fires when FFmpeg progress pipe is available.
        """
        audio_file = Path(audio_path)
        if not audio_file.exists():
            return VideoResult(success=False, error=f"Audio not found: {audio_path}")

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = self._build_ffmpeg_command(
            audio_path=audio_path,
            output_path=output_path,
            background_image=background_image,
            subtitle_text=subtitle_text,
        )

        if progress_callback is not None:
            cmd.insert(1, "-progress")
            cmd.insert(2, "pipe:1")
            return self._run_ffmpeg_with_progress(cmd, audio_path, output_path, progress_callback)
        else:
            return self._run_ffmpeg_simple(cmd, audio_path, output_path)

    def assemble_timeline(
        self,
        audio_files: list[str],
        output_path: str,
        background_image: str | None = None,
        progress_callback: callable | None = None,
    ) -> VideoResult:
        """Assemble multiple audio files into a single video."""
        if not audio_files:
            return VideoResult(success=False, error="No audio files provided")

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        if len(audio_files) == 1:
            return self.assemble_from_audio(
                audio_path=audio_files[0],
                output_path=output_path,
                background_image=background_image,
                progress_callback=progress_callback,
            )

        concat_file = output_file.parent / "concat.txt"
        with open(concat_file, "w") as f:
            for af in audio_files:
                f.write(f"file '{Path(af).absolute()}'\n")

        temp_output = output_file.parent / "temp_concat.mp4"
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(temp_output),
        ]

        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            final_cmd = self._build_ffmpeg_command(
                audio_path=str(temp_output),
                output_path=output_path,
                background_image=background_image,
            )

            if progress_callback is not None:
                final_cmd.insert(1, "-progress")
                final_cmd.insert(2, "pipe:1")
                result_proc = self._run_ffmpeg_with_progress(
                    final_cmd, str(temp_output), output_path, progress_callback
                )
            else:
                result_proc = self._run_ffmpeg_simple(final_cmd, str(temp_output), output_path)

            concat_file.unlink(missing_ok=True)
            temp_output.unlink(missing_ok=True)

            return result_proc
        except Exception as e:
            concat_file.unlink(missing_ok=True)
            temp_output.unlink(missing_ok=True)
            return VideoResult(success=False, error=str(e))

    def _run_ffmpeg_simple(self, cmd: list[str], audio_path: str, output_path: str) -> VideoResult:
        """Run FFmpeg synchronously (no progress)."""
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                output_file = Path(output_path)
                return VideoResult(
                    success=True,
                    output_path=output_path,
                    duration_seconds=self._get_duration(audio_path),
                    file_size_bytes=output_file.stat().st_size if output_file.exists() else 0,
                    ffmpeg_output=result.stdout,
                )
            else:
                return VideoResult(
                    success=False,
                    error=f"FFmpeg failed with code {result.returncode}",
                    ffmpeg_output=result.stderr,
                )
        except subprocess.TimeoutExpired:
            return VideoResult(success=False, error="FFmpeg timeout (300s)")
        except Exception as e:
            return VideoResult(success=False, error=str(e))

    def _run_ffmpeg_with_progress(
        self,
        cmd: list[str],
        audio_path: str,
        output_path: str,
        progress_callback: callable,
    ) -> VideoResult:
        """Run FFmpeg with progress pipe, calling progress_callback(pct: float)."""
        total_duration = self._get_duration(audio_path)
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            # Parse progress pipe output from stdout
            out_time_ms = 0
            for line in proc.stdout:  # type: ignore
                line = line.strip()
                if line.startswith("out_time_ms="):
                    try:
                        out_time_ms = int(line.split("=", 1)[1])
                    except (ValueError, IndexError):
                        pass
                elif line == "progress=end":
                    break

                if total_duration > 0 and out_time_ms > 0:
                    pct = min(1.0, out_time_ms / (total_duration * 1_000_000))
                    progress_callback(pct)

            proc.wait(timeout=300)

            if proc.returncode == 0:
                output_file = Path(output_path)
                return VideoResult(
                    success=True,
                    output_path=output_path,
                    duration_seconds=total_duration,
                    file_size_bytes=output_file.stat().st_size if output_file.exists() else 0,
                )
            else:
                stderr = proc.stderr.read() if proc.stderr else ""
                return VideoResult(
                    success=False,
                    error=f"FFmpeg failed with code {proc.returncode}",
                    ffmpeg_output=stderr[:500],
                )
        except subprocess.TimeoutExpired:
            proc.kill()
            return VideoResult(success=False, error="FFmpeg timeout (300s)")
        except Exception as e:
            return VideoResult(success=False, error=str(e))

    def _resolve_codec(self) -> str:
        """Return the video codec, preferring NVENC when GPU is enabled."""
        if self._config.use_gpu and detect_nvenc():
            return "h264_nvenc"
        return self._config.codec

    def _build_ffmpeg_command(
        self,
        audio_path: str,
        output_path: str,
        background_image: str | None = None,
        subtitle_text: str | None = None,
    ) -> list[str]:
        """Build FFmpeg command."""
        codec = self._resolve_codec()
        cmd = ["ffmpeg", "-y"]

        if background_image:
            bg_file = Path(background_image)
            if bg_file.exists():
                cmd.extend(["-loop", "1", "-i", background_image])
                cmd.extend(["-i", audio_path])
                cmd.extend(
                    [
                        "-c:v",
                        codec,
                        "-tune",
                        "stillimage",
                        "-c:a",
                        self._config.audio_codec,
                        "-b:a",
                        "192k",
                        "-pix_fmt",
                        self._config.pixel_format,
                        "-shortest",
                        "-t",
                        str(self._get_duration(audio_path)),
                    ]
                )
            else:
                cmd.extend(
                    [
                        "-f",
                        "lavfi",
                        "-i",
                        f"color=c=black:s={self._config.resolution[0]}x{self._config.resolution[1]}:d={self._get_duration(audio_path)}:r={self._config.fps}",
                    ]
                )
                cmd.extend(["-i", audio_path])
                cmd.extend(
                    [
                        "-c:v",
                        codec,
                        "-c:a",
                        self._config.audio_codec,
                        "-pix_fmt",
                        self._config.pixel_format,
                        "-shortest",
                    ]
                )
        else:
            cmd.extend(
                [
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c=black:s={self._config.resolution[0]}x{self._config.resolution[1]}:d={self._get_duration(audio_path)}:r={self._config.fps}",
                ]
            )
            cmd.extend(["-i", audio_path])
            cmd.extend(
                [
                    "-c:v",
                    codec,
                    "-c:a",
                    self._config.audio_codec,
                    "-pix_fmt",
                    self._config.pixel_format,
                    "-shortest",
                ]
            )

        cmd.append(output_path)
        return cmd

    def _get_duration(self, media_path: str) -> float:
        """Get media duration using ffprobe."""
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    media_path,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            return float(result.stdout.strip())
        except Exception:
            return 0.0
