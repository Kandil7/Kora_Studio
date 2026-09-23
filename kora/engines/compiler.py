"""Timeline compiler — translates Timeline JSON to FFmpeg filter graph.

Replaces the simple concat approach with a proper filter graph that supports:
- Multiple video/image tracks with overlay
- Multiple audio tracks with mixing
- Subtitle rendering (ASS)
- Transitions (crossfade, fade)
- Text overlays

Reference: ADR-010-episode-timeline-json-as-source-of-render-truth.md
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from pydantic import BaseModel, Field

from kora.engines.timeline import (
    ClipType,
    SubtitleEntry,
    Timeline,
)


class CompilerConfig(BaseModel):
    """Configuration for the timeline compiler."""

    fps: int = 30
    resolution: tuple[int, int] = (1920, 1080)
    codec: str = "libx264"
    audio_codec: str = "aac"
    audio_bitrate: str = "192k"
    video_bitrate: str = "4M"
    preset: str = "medium"
    crf: int = 23
    pixel_format: str = "yuv420p"
    background_color: str = "black"
    use_gpu: bool = False


class CompilerResult(BaseModel):
    """Result of timeline compilation."""

    success: bool = False
    output_path: str = ""
    duration_seconds: float = 0.0
    file_size_bytes: int = 0
    error: str = ""
    ffmpeg_command: list[str] = Field(default_factory=list)
    ffmpeg_stderr: str = ""


class TimelineCompiler:
    """Compiles a Timeline model into an FFmpeg command with filter graph.

    The compiler reads the Timeline JSON and generates a complex FFmpeg
    filter graph that handles:
    1. Video input: images, video clips, color backgrounds
    2. Audio input: TTS segments, SFX, music
    3. Filter operations: overlay, amix, acrossfade, subtitles
    4. Output encoding: H.264 + AAC
    """

    def __init__(self, config: CompilerConfig | None = None) -> None:
        self._config = config or CompilerConfig()

    @staticmethod
    def generate_ass(
        subtitles: list[SubtitleEntry],
        fps: int,
        output_path: Path,
        resolution: tuple[int, int] = (1920, 1080),
    ) -> Path:
        """Generate an ASS subtitle file from timeline SubtitleEntry list.

        Args:
            subtitles: List of SubtitleEntry from the timeline.
            fps: Timeline FPS for frame-to-time conversion.
            output_path: Path to write the ASS file.
            resolution: Timeline resolution for PlayRes matching.

        Returns:
            Path to the generated ASS file.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        w, h = resolution

        header = f"""[Script Info]
Title: عالم الكورة — Subtitles
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour,
BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle,
BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,48,&H00FFFFFF,&H0000FFFF,&H00000000,\
&H80000000,1,0,0,0,100,100,0,0,1,2,1,2,20,20,30,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        events: list[str] = []
        for sub in subtitles:
            start_sec = sub.start_frame / fps if fps > 0 else 0.0
            end_sec = sub.end_frame / fps if fps > 0 else 0.0

            h_start = int(start_sec // 3600)
            m_start = int((start_sec % 3600) // 60)
            s_start = int(start_sec % 60)
            cs_start = int((start_sec % 1) * 100)

            h_end = int(end_sec // 3600)
            m_end = int((end_sec % 3600) // 60)
            s_end = int(end_sec % 60)
            cs_end = int((end_sec % 1) * 100)

            start_str = f"{h_start}:{m_start:02d}:{s_start:02d}.{cs_start:02d}"
            end_str = f"{h_end}:{m_end:02d}:{s_end:02d}.{cs_end:02d}"

            # Escape special characters for ASS
            text = sub.text.replace("\\", "\\\\")
            text = text.replace("{", "\\{")
            text = text.replace("}", "\\}")

            # Add RTL override for Arabic
            import re

            arabic_range = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
            if arabic_range.search(text):
                text = f"{{\\rtl}}{text}"

            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{text}")

        content = header + "\n".join(events) + "\n"
        output_path.write_text(content, encoding="utf-8-sig")
        return output_path

    def _resolve_codec(self) -> str:
        """Return the video codec, preferring NVENC when GPU is enabled."""
        if self._config.use_gpu:
            from kora.engines.video import detect_nvenc

            if detect_nvenc():
                return "h264_nvenc"
        return self._config.codec

    def compile(
        self,
        timeline: Timeline,
        output_path: str,
        subtitle_path: str | None = None,
    ) -> CompilerResult:
        """Compile a Timeline to an FFmpeg command and execute it.

        Args:
            timeline: The Timeline model to compile.
            output_path: Path for the output video file.
            subtitle_path: Optional ASS subtitle file to burn into video.

        Returns:
            CompilerResult with success status and metadata.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = self.build_command(timeline, output_path, subtitle_path=subtitle_path)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,
            )

            if result.returncode == 0:
                file_size = output_file.stat().st_size if output_file.exists() else 0
                return CompilerResult(
                    success=True,
                    output_path=output_path,
                    duration_seconds=timeline.duration_seconds,
                    file_size_bytes=file_size,
                    ffmpeg_command=cmd,
                )
            else:
                return CompilerResult(
                    success=False,
                    error=f"FFmpeg failed with code {result.returncode}",
                    ffmpeg_command=cmd,
                    ffmpeg_stderr=result.stderr[:2000] if result.stderr else "",
                )
        except subprocess.TimeoutExpired:
            return CompilerResult(
                success=False,
                error="FFmpeg timeout (600s)",
                ffmpeg_command=cmd,
            )
        except FileNotFoundError:
            return CompilerResult(
                success=False,
                error="FFmpeg not found in PATH",
                ffmpeg_command=cmd,
            )
        except Exception as e:
            return CompilerResult(
                success=False,
                error=str(e),
                ffmpeg_command=cmd,
            )

    def build_command(
        self,
        timeline: Timeline,
        output_path: str,
        subtitle_path: str | None = None,
    ) -> list[str]:
        """Build the FFmpeg command with filter graph from a Timeline.

        This is the core compiler logic. It reads tracks, clips, and
        subtitles from the timeline and generates the appropriate
        FFmpeg inputs and filter complex.
        """
        cmd = ["ffmpeg", "-y"]

        # Collect inputs
        inputs: list[str] = []
        filter_parts: list[str] = []
        audio_outputs: list[str] = []

        w, h = timeline.resolution
        fps = timeline.fps

        # ── Video tracks ──────────────────────────────────────────────────
        video_tracks = timeline.get_video_tracks()
        video_outputs: list[str] = []

        for track_idx, vtrack in enumerate(video_tracks):
            if not vtrack.clips:
                continue

            track_label = f"vtrack{track_idx}"

            if len(vtrack.clips) == 1:
                # Single clip: direct input
                clip = vtrack.clips[0]
                input_label = f"video_{track_idx}_0"

                if clip.type == ClipType.IMAGE and clip.source_path:
                    cmd.extend(["-loop", "1", "-i", clip.source_path])
                    inputs.append(input_label)
                    # Scale and pad to resolution
                    filter_parts.append(
                        f"[{input_label}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={self._config.background_color},"
                        f"setsar=1,fps={fps}[{track_label}]"
                    )
                elif clip.type == ClipType.VIDEO and clip.source_path:
                    cmd.extend(["-i", clip.source_path])
                    inputs.append(input_label)
                    filter_parts.append(
                        f"[{input_label}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={self._config.background_color},"
                        f"setsar=1,fps={fps}[{track_label}]"
                    )
                else:
                    # Color background for placeholder clips
                    duration_sec = clip.duration_frames / fps if clip.duration_frames > 0 else 5.0
                    cmd.extend(
                        [
                            "-f",
                            "lavfi",
                            "-i",
                            f"color=c={self._config.background_color}:s={w}x{h}:d={duration_sec}:r={fps}",
                        ]
                    )
                    inputs.append(input_label)
                    filter_parts.append(f"[{input_label}:v]null[{track_label}]")

                video_outputs.append(f"[{track_label}]")

            else:
                # Multiple clips: concat with optional transitions
                clip_labels: list[str] = []
                cumulative_duration = 0.0

                for clip_idx, clip in enumerate(vtrack.clips):
                    input_label = f"video_{track_idx}_{clip_idx}"
                    duration_sec = clip.duration_frames / fps if clip.duration_frames > 0 else 5.0

                    # Base scale/pad filter
                    base_filter = (
                        f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={self._config.background_color},"
                        f"setsar=1,fps={fps}"
                    )

                    # Apply per-clip effects
                    effect_filter = ""
                    if clip.opacity < 1.0:
                        effect_filter += f",colorchannelmixer=aa={clip.opacity}"
                    if clip.scale != 1.0:
                        sw = int(w * clip.scale)
                        sh = int(h * clip.scale)
                        effect_filter += f",scale={sw}:{sh}"

                    if clip.type == ClipType.IMAGE and clip.source_path:
                        cmd.extend(["-loop", "1", "-i", clip.source_path])
                        filter_parts.append(
                            f"[{input_label}:v]{base_filter}{effect_filter},"
                            f"trim=duration={duration_sec},setpts=PTS-STARTPTS[{input_label}_trimmed]"
                        )
                    elif clip.type == ClipType.VIDEO and clip.source_path:
                        cmd.extend(["-i", clip.source_path])
                        filter_parts.append(
                            f"[{input_label}:v]{base_filter}{effect_filter},"
                            f"trim=duration={duration_sec},setpts=PTS-STARTPTS[{input_label}_trimmed]"
                        )
                    else:
                        cmd.extend(
                            [
                                "-f",
                                "lavfi",
                                "-i",
                                f"color=c={self._config.background_color}:s={w}x{h}:d={duration_sec}:r={fps}",
                            ]
                        )
                        if effect_filter:
                            filter_parts.append(
                                f"[{input_label}:v]{effect_filter}[{input_label}_trimmed]"
                            )
                        else:
                            filter_parts.append(f"[{input_label}:v]null[{input_label}_trimmed]")

                    clip_labels.append(f"[{input_label}_trimmed]")
                    cumulative_duration += duration_sec

                # Apply transitions between clips using xfade
                if len(clip_labels) == 1:
                    filter_parts.append(f"{clip_labels[0]}null[{track_label}]")
                else:
                    # Chain xfade filters for transitions
                    transition_duration = 0.5  # 0.5s crossfade default
                    prev_label = clip_labels[0]

                    for i in range(1, len(clip_labels)):
                        next_label = clip_labels[i]
                        out_label = f"xfade_{track_idx}_{i}"

                        # Calculate offset: cumulative duration minus transition
                        offset = cumulative_duration - (len(clip_labels) - i) * transition_duration
                        if offset < 0:
                            offset = 0

                        # Get transition type from timeline
                        transition_type = "fade"
                        if timeline.transitions:
                            for t in timeline.transitions:
                                if t.clip_a_id and t.clip_b_id:
                                    transition_type = t.type
                                    break

                        if transition_type == "crossfade":
                            filter_parts.append(
                                f"{prev_label}{next_label}xfade=transition=fade:duration={transition_duration}:offset={offset}[{out_label}]"
                            )
                        elif transition_type == "fade":
                            filter_parts.append(
                                f"{prev_label}{next_label}xfade=transition=fade:duration={transition_duration}:offset={offset}[{out_label}]"
                            )
                        else:
                            # Cut: just concat
                            filter_parts.append(
                                f"{prev_label}{next_label}concat=n=2:v=1:a=0[{out_label}]"
                            )

                        prev_label = f"[{out_label}]"

                    filter_parts.append(f"{prev_label}null[{track_label}]")

                video_outputs.append(f"[{track_label}]")

        # ── Audio tracks ──────────────────────────────────────────────────
        audio_tracks = timeline.get_audio_tracks()

        for track_idx, atrack in enumerate(audio_tracks):
            if not atrack.clips:
                continue

            track_label = f"atrack{track_idx}"
            clip_labels: list[str] = []

            for clip_idx, clip in enumerate(atrack.clips):
                input_label = f"audio_{track_idx}_{clip_idx}"

                if clip.source_path:
                    cmd.extend(["-i", clip.source_path])
                    # Apply volume and trim
                    volume = clip.volume
                    duration_sec = clip.duration_frames / fps if clip.duration_frames > 0 else 5.0
                    filter_parts.append(
                        f"[{input_label}:a]volume={volume},"
                        f"atrim=0:{duration_sec},asetpts=PTS-STARTPTS[{input_label}_trimmed]"
                    )
                    clip_labels.append(f"[{input_label}_trimmed]")
                elif clip.type == ClipType.SILENCE:
                    duration_sec = clip.duration_frames / fps if clip.duration_frames > 0 else 5.0
                    cmd.extend(
                        [
                            "-f",
                            "lavfi",
                            "-i",
                            "anullsrc=channel_layout=stereo:sample_rate=44100",
                        ]
                    )
                    filter_parts.append(
                        f"[{input_label}:a]atrim=0:{duration_sec},asetpts=PTS-STARTPTS[{input_label}_trimmed]"
                    )
                    clip_labels.append(f"[{input_label}_trimmed]")

            if clip_labels:
                if len(clip_labels) == 1:
                    filter_parts.append(f"{clip_labels[0]}anull[{track_label}]")
                else:
                    concat_inputs = "".join(clip_labels)
                    filter_parts.append(
                        f"{concat_inputs}concat=n={len(clip_labels)}:v=0:a=1[{track_label}]"
                    )
                audio_outputs.append(f"[{track_label}]")

        # ── Mix audio tracks ──────────────────────────────────────────────
        final_audio = None
        if audio_outputs:
            if len(audio_outputs) == 1:
                final_audio = audio_outputs[0]
            else:
                mix_inputs = "".join(audio_outputs)
                filter_parts.append(
                    f"{mix_inputs}amix=inputs={len(audio_outputs)}:duration=longest:dropout_transition=2[aout]"
                )
                final_audio = "[aout]"

        # ── Video output ──────────────────────────────────────────────────
        if video_outputs:
            if len(video_outputs) == 1:
                final_video = video_outputs[0]
            else:
                # Overlay multiple video tracks
                base = video_outputs[0]
                for overlay in video_outputs[1:]:
                    overlay_label = f"overlay_{video_outputs.index(overlay)}"
                    filter_parts.append(f"{base}{overlay}overlay=0:0[{overlay_label}]")
                    base = f"[{overlay_label}]"
                final_video = base
        else:
            # No video tracks: generate black background
            duration = timeline.duration_seconds or 5.0
            cmd.extend(
                [
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={self._config.background_color}:s={w}x{h}:d={duration}:r={fps}",
                ]
            )
            final_video = "[video_default]"

        # ── Subtitles ─────────────────────────────────────────────────────
        # Burn in ASS subtitles via FFmpeg subtitles filter
        if subtitle_path and Path(subtitle_path).exists():
            # Escape path for FFmpeg filter syntax (colons, backslashes, brackets)
            escaped_path = subtitle_path.replace("\\", "/").replace(":", "\\:")
            escaped_path = escaped_path.replace("[", "\\[").replace("]", "\\]")
            # Apply subtitles filter to the final video stream
            sub_label = "subtitled"
            filter_parts.append(f"{final_video}subtitles='{escaped_path}'[{sub_label}]")
            final_video = f"[{sub_label}]"

        # ── Build filter_complex ──────────────────────────────────────────
        if filter_parts:
            filter_complex = ";\n".join(filter_parts)
            cmd.extend(["-filter_complex", filter_complex])

        # ── Map outputs ───────────────────────────────────────────────────
        cmd.extend(["-map", final_video])
        if final_audio:
            cmd.extend(["-map", final_audio])

        # ── Encoding settings ─────────────────────────────────────────────
        codec = self._resolve_codec()
        cmd.extend(
            [
                "-c:v",
                codec,
                "-preset",
                self._config.preset,
                "-crf",
                str(self._config.crf),
                "-pix_fmt",
                self._config.pixel_format,
            ]
        )

        if final_audio:
            cmd.extend(
                [
                    "-c:a",
                    self._config.audio_codec,
                    "-b:a",
                    self._config.audio_bitrate,
                ]
            )

        # Duration limit
        if timeline.duration_seconds > 0:
            cmd.extend(["-t", str(timeline.duration_seconds)])

        cmd.append(output_path)
        return cmd

    def preview_command(
        self,
        timeline: Timeline,
        output_path: str = "output.mp4",
        subtitle_path: str | None = None,
    ) -> str:
        """Return the FFmpeg command as a string for preview/debugging."""
        cmd = self.build_command(timeline, output_path, subtitle_path=subtitle_path)
        # Quote arguments with spaces
        parts = []
        for arg in cmd:
            if " " in arg or ";" in arg or "[" in arg:
                parts.append(f"'{arg}'")
            else:
                parts.append(arg)
        return " ".join(parts)
