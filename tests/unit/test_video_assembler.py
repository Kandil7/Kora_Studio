"""Tests for video assembly engine (kora/engines/video.py)."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.engines.video import VideoAssembler, VideoConfig, detect_nvenc


class TestDetectNvenc:
    @patch("kora.engines.video.subprocess.run")
    def test_nvenc_found(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="h264_nvenc ffmpeg version 6.0")
        assert detect_nvenc() is True

    @patch("kora.engines.video.subprocess.run")
    def test_nvenc_not_found(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="libx264 ffmpeg version 6.0")
        assert detect_nvenc() is False

    @patch("kora.engines.video.subprocess.run", side_effect=FileNotFoundError)
    def test_ffmpeg_not_installed(self, mock_run) -> None:
        assert detect_nvenc() is False


class TestVideoConfig:
    def test_defaults(self) -> None:
        cfg = VideoConfig()
        assert cfg.fps == 30
        assert cfg.use_gpu is False
        assert cfg.codec == "libx264"


class TestVideoAssembler:
    def test_missing_audio(self) -> None:
        asm = VideoAssembler()
        result = asm.assemble_from_audio("/tmp/nonexistent.mp3", "/tmp/out.mp4")
        assert result.success is False
        assert "not found" in result.error

    def test_resolve_codec_cpu(self) -> None:
        asm = VideoAssembler(VideoConfig(use_gpu=False))
        assert asm._resolve_codec() == "libx264"

    @patch("kora.engines.video.detect_nvenc", return_value=True)
    def test_resolve_codec_gpu_nvenc(self, mock_nvenc) -> None:
        asm = VideoAssembler(VideoConfig(use_gpu=True))
        assert asm._resolve_codec() == "h264_nvenc"

    @patch("kora.engines.video.detect_nvenc", return_value=False)
    def test_resolve_codec_gpu_fallback(self, mock_nvenc) -> None:
        asm = VideoAssembler(VideoConfig(use_gpu=True))
        assert asm._resolve_codec() == "libx264"

    @patch("kora.engines.video.subprocess.run")
    @patch("kora.engines.video.Path.exists", return_value=True)
    def test_assemble_timeline_empty(self, mock_exists, mock_run) -> None:
        asm = VideoAssembler()
        result = asm.assemble_timeline([], "/tmp/out.mp4")
        assert result.success is False
        assert "No audio" in result.error

    def test_build_ffmpeg_command_no_bg(self) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_text("fake")
            output = Path(tmpdir) / "out.mp4"

            with patch.object(VideoAssembler, "_get_duration", return_value=5.0):
                asm = VideoAssembler(VideoConfig(resolution=(1280, 720)))
                cmd = asm._build_ffmpeg_command(str(audio), str(output))
                assert "ffmpeg" in cmd
                assert "-y" in cmd
                assert str(output) in cmd
                assert "libx264" in cmd
