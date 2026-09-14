"""Tests for video assembly engine.

Reference: docs/17-quality-control-pipeline.md
"""

from __future__ import annotations

from kora.engines.video import VideoAssembler, VideoConfig, VideoResult


class TestVideoConfig:
    """VideoConfig defaults."""

    def test_defaults(self) -> None:
        config = VideoConfig()
        assert config.fps == 30
        assert config.resolution == (1920, 1080)
        assert config.codec == "libx264"


class TestVideoResult:
    """VideoResult model."""

    def test_defaults(self) -> None:
        result = VideoResult()
        assert result.success is False
        assert result.error == ""


class TestVideoAssembler:
    """VideoAssembler operations."""

    def test_missing_audio(self) -> None:
        assembler = VideoAssembler()
        result = assembler.assemble_from_audio(
            audio_path="/nonexistent/audio.mp3",
            output_path="/tmp/output.mp4",
        )
        assert result.success is False
        assert "not found" in result.error.lower()

    def test_empty_timeline(self) -> None:
        assembler = VideoAssembler()
        result = assembler.assemble_timeline(
            audio_files=[],
            output_path="/tmp/output.mp4",
        )
        assert result.success is False
        assert "no audio" in result.error.lower()

    def test_get_duration_missing_file(self) -> None:
        assembler = VideoAssembler()
        duration = assembler._get_duration("/nonexistent/file.mp3")
        assert duration == 0.0
