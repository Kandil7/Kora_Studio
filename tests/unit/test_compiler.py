"""Tests for TimelineCompiler — FFmpeg filter graph generation.

Reference: P8 from architectural hardening review
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.engines.compiler import CompilerConfig, CompilerResult, TimelineCompiler
from kora.engines.timeline import (
    ClipType,
    Timeline,
    TimelineClip,
    TimelineTrack,
    TrackType,
)


class TestCompilerConfig:
    """CompilerConfig model."""

    def test_defaults(self) -> None:
        cfg = CompilerConfig()
        assert cfg.fps == 30
        assert cfg.resolution == (1920, 1080)
        assert cfg.codec == "libx264"
        assert cfg.crf == 23

    def test_custom(self) -> None:
        cfg = CompilerConfig(fps=24, resolution=(1280, 720), crf=18)
        assert cfg.fps == 24
        assert cfg.resolution == (1280, 720)
        assert cfg.crf == 18


class TestCompilerResult:
    """CompilerResult model."""

    def test_defaults(self) -> None:
        r = CompilerResult()
        assert r.success is False
        assert r.output_path == ""
        assert r.error == ""

    def test_success(self) -> None:
        r = CompilerResult(success=True, output_path="/tmp/out.mp4", file_size_bytes=1024)
        assert r.success is True
        assert r.file_size_bytes == 1024


class TestTimelineCompiler:
    """TimelineCompiler command generation."""

    def test_empty_timeline(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(fps=30, resolution=(1920, 1080))
        cmd = compiler.build_command(timeline, "output.mp4")
        assert "ffmpeg" in cmd
        assert "-y" in cmd
        assert "output.mp4" in cmd

    def test_single_image_track(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            source_path="background.png",
                            duration_frames=150,
                        )
                    ],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "-loop" in cmd
        assert "1" in cmd
        assert "-i" in cmd
        assert "background.png" in cmd
        assert "-filter_complex" in cmd

    def test_single_video_track(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.VIDEO,
                            source_path="scene.mp4",
                            duration_frames=300,
                        )
                    ],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "scene.mp4" in cmd

    def test_multiple_clips_concat(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            source_path="img1.png",
                            duration_frames=90,
                        ),
                        TimelineClip(
                            id="c2",
                            type=ClipType.IMAGE,
                            source_path="img2.png",
                            duration_frames=90,
                        ),
                    ],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "img1.png" in cmd
        assert "img2.png" in cmd
        assert "concat=" in " ".join(cmd) or "xfade=" in " ".join(cmd)

    def test_audio_track(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            duration_frames=90,
                        )
                    ],
                ),
                TimelineTrack(
                    id="a1",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(
                            id="ac1",
                            type=ClipType.TTS,
                            source_path="dialogue.mp3",
                            duration_frames=90,
                            volume=1.0,
                        )
                    ],
                ),
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "dialogue.mp3" in cmd
        assert "-map" in cmd

    def test_multiple_audio_tracks_mix(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=90)],
                ),
                TimelineTrack(
                    id="a1",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(
                            id="ac1",
                            type=ClipType.TTS,
                            source_path="dialogue.mp3",
                            duration_frames=90,
                        )
                    ],
                ),
                TimelineTrack(
                    id="a2",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(
                            id="ac2",
                            type=ClipType.AUDIO,
                            source_path="music.mp3",
                            duration_frames=90,
                            volume=0.3,
                        )
                    ],
                ),
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "dialogue.mp3" in cmd
        assert "music.mp3" in cmd
        # Verify amix is in filter_complex
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "amix=" in filter_complex

    def test_encoder_settings(self) -> None:
        compiler = TimelineCompiler(CompilerConfig(crf=18, preset="slow"))
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "-crf" in cmd
        assert "18" in cmd
        assert "-preset" in cmd
        assert "slow" in cmd

    def test_resolution_in_filter(self) -> None:
        compiler = TimelineCompiler(CompilerConfig(resolution=(1280, 720)))
        timeline = Timeline(
            fps=30,
            resolution=(1280, 720),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            source_path="bg.png",
                            duration_frames=30,
                        )
                    ],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "1280" in filter_complex
        assert "720" in filter_complex

    def test_preview_command(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            source_path="bg.png",
                            duration_frames=30,
                        )
                    ],
                )
            ],
        )
        preview = compiler.preview_command(timeline, "out.mp4")
        assert "ffmpeg" in preview
        assert "out.mp4" in preview
        assert "-filter_complex" in preview

    def test_compile_missing_ffmpeg(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        with TemporaryDirectory() as tmpdir:
            result = compiler.compile(timeline, str(Path(tmpdir) / "out.mp4"))
            # FFmpeg might not be available, but the command should be built
            assert result.ffmpeg_command != []

    def test_video_and_audio_filter_complex(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=90)],
                ),
                TimelineTrack(
                    id="a1",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(
                            id="ac1",
                            type=ClipType.TTS,
                            source_path="speech.mp3",
                            duration_frames=90,
                        )
                    ],
                ),
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        # Should have both video and audio filters
        assert "scale=" in filter_complex or "null" in filter_complex
        assert "volume=" in filter_complex or "anull" in filter_complex

    def test_silence_clip(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="a1",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(
                            id="sil1",
                            type=ClipType.SILENCE,
                            duration_frames=90,
                        )
                    ],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "anullsrc" in " ".join(cmd)


class TestSubtitleBurnIn:
    """Subtitle burn-in via FFmpeg subtitles filter."""

    def test_generate_ass_from_timeline_subtitles(self, tmp_path: Path) -> None:
        from kora.engines.timeline import SubtitleEntry

        subtitles = [
            SubtitleEntry(id="s1", text="مرحبا", start_frame=0, end_frame=60),
            SubtitleEntry(id="s2", text="عالم الكورة", start_frame=60, end_frame=120),
        ]
        ass_path = tmp_path / "subs.ass"
        result = TimelineCompiler.generate_ass(subtitles, fps=30, output_path=ass_path)

        assert result == ass_path
        assert ass_path.exists()
        content = ass_path.read_text(encoding="utf-8-sig")
        assert "[Script Info]" in content
        assert "[Events]" in content
        assert "مرحبا" in content
        assert "عالم الكورة" in content

    def test_build_command_with_subtitle_path(self, tmp_path: Path) -> None:
        from kora.engines.timeline import SubtitleEntry

        # Create a real ASS file
        subtitles = [
            SubtitleEntry(id="s1", text="Hello", start_frame=0, end_frame=30),
        ]
        ass_path = tmp_path / "test.ass"
        TimelineCompiler.generate_ass(subtitles, fps=30, output_path=ass_path)

        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4", subtitle_path=str(ass_path))
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "subtitles=" in filter_complex

    def test_build_command_without_subtitle(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "subtitles=" not in filter_complex

    def test_build_command_with_nonexistent_subtitle(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4", subtitle_path="/nonexistent/file.ass")
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        # Should NOT have subtitles filter since file doesn't exist
        assert "subtitles=" not in filter_complex

    def test_resolve_codec_gpu_nvenc_available(self) -> None:
        compiler = TimelineCompiler(CompilerConfig(use_gpu=True))
        with patch("kora.engines.video.detect_nvenc", return_value=True):
            codec = compiler._resolve_codec()
            assert codec == "h264_nvenc"

    def test_resolve_codec_gpu_nvenc_unavailable(self) -> None:
        compiler = TimelineCompiler(CompilerConfig(use_gpu=True))
        with patch("kora.engines.video.detect_nvenc", return_value=False):
            codec = compiler._resolve_codec()
            assert codec == "libx264"

    def test_resolve_codec_no_gpu(self) -> None:
        compiler = TimelineCompiler(CompilerConfig(use_gpu=False))
        codec = compiler._resolve_codec()
        assert codec == "libx264"

    def test_compile_ffmpeg_nonzero_exit(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "Error: invalid codec"
        with patch("kora.engines.compiler.subprocess.run", return_value=mock_result):
            with TemporaryDirectory() as tmpdir:
                result = compiler.compile(timeline, str(Path(tmpdir) / "out.mp4"))
                assert result.success is False
                assert "FFmpeg failed with code 1" in result.error

    def test_compile_timeout(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        import subprocess as _subprocess

        with patch(
            "kora.engines.compiler.subprocess.run",
            side_effect=_subprocess.TimeoutExpired(cmd="ffmpeg", timeout=600),
        ):
            with TemporaryDirectory() as tmpdir:
                result = compiler.compile(timeline, str(Path(tmpdir) / "out.mp4"))
                assert result.success is False
                assert "timeout" in result.error.lower()

    def test_compile_file_not_found(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        with patch(
            "kora.engines.compiler.subprocess.run",
            side_effect=FileNotFoundError("ffmpeg not found"),
        ):
            with TemporaryDirectory() as tmpdir:
                result = compiler.compile(timeline, str(Path(tmpdir) / "out.mp4"))
                assert result.success is False
                assert "not found" in result.error.lower()

    def test_compile_generic_exception(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        with patch(
            "kora.engines.compiler.subprocess.run",
            side_effect=RuntimeError("disk full"),
        ):
            with TemporaryDirectory() as tmpdir:
                result = compiler.compile(timeline, str(Path(tmpdir) / "out.mp4"))
                assert result.success is False
                assert "disk full" in result.error

    def test_multi_clip_video_track(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.VIDEO,
                            source_path="scene1.mp4",
                            duration_frames=90,
                        ),
                        TimelineClip(
                            id="c2",
                            type=ClipType.VIDEO,
                            source_path="scene2.mp4",
                            duration_frames=90,
                        ),
                    ],
                )
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "scene1.mp4" in cmd
        assert "scene2.mp4" in cmd
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "concat=" in filter_complex or "xfade=" in filter_complex

    def test_multiple_video_tracks_overlay(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            source_path="bg.png",
                            duration_frames=90,
                        )
                    ],
                ),
                TimelineTrack(
                    id="v2",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c2",
                            type=ClipType.IMAGE,
                            source_path="overlay.png",
                            duration_frames=90,
                        )
                    ],
                ),
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "overlay=" in filter_complex

    def test_empty_video_track_skipped(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(id="v1", type=TrackType.VIDEO, clips=[]),
                TimelineTrack(
                    id="a1",
                    type=TrackType.AUDIO,
                    clips=[
                        TimelineClip(
                            id="ac1",
                            type=ClipType.TTS,
                            source_path="speech.mp3",
                            duration_frames=90,
                        )
                    ],
                ),
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        assert "speech.mp3" in cmd

    def test_empty_audio_track_skipped(self) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[
                        TimelineClip(
                            id="c1",
                            type=ClipType.IMAGE,
                            source_path="bg.png",
                            duration_frames=90,
                        )
                    ],
                ),
                TimelineTrack(id="a1", type=TrackType.AUDIO, clips=[]),
            ],
        )
        cmd = compiler.build_command(timeline, "out.mp4")
        filter_idx = cmd.index("-filter_complex")
        filter_complex = cmd[filter_idx + 1]
        assert "amix=" not in filter_complex

    def test_compile_success(self, tmp_path: Path) -> None:
        compiler = TimelineCompiler()
        timeline = Timeline(
            fps=30,
            resolution=(1920, 1080),
            tracks=[
                TimelineTrack(
                    id="v1",
                    type=TrackType.VIDEO,
                    clips=[TimelineClip(id="c1", type=ClipType.IMAGE, duration_frames=30)],
                )
            ],
        )
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr = ""
        output_file = tmp_path / "out.mp4"
        output_file.write_bytes(b"\x00" * 100)
        with patch("kora.engines.compiler.subprocess.run", return_value=mock_result):
            result = compiler.compile(timeline, str(output_file))
            assert result.success is True
            assert result.output_path == str(output_file)
            assert result.file_size_bytes == 100
