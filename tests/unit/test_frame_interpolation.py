"""Tests for frame_interpolation engine."""

from pathlib import Path

from kora.engines.frame_interpolation import (
    FrameInterpolationEngine,
    InterpolationMode,
    InterpolationRequest,
    InterpolationResult,
)


class TestInterpolationMode:
    def test_modes(self):
        assert InterpolationMode.X2 == "2x"
        assert InterpolationMode.X4 == "4x"
        assert InterpolationMode.X8 == "8x"


class TestInterpolationRequest:
    def test_default_request(self):
        req = InterpolationRequest(input_path="test.mp4")
        assert req.multiplier == InterpolationMode.X2
        assert req.model_name == "rife49.pth"

    def test_custom_request(self):
        req = InterpolationRequest(
            input_path="test.mp4",
            output_path="out.mp4",
            multiplier=InterpolationMode.X4,
        )
        assert req.multiplier == InterpolationMode.X4
        assert req.output_path == "out.mp4"


class TestInterpolationResult:
    def test_default_result(self):
        result = InterpolationResult()
        assert result.success is False
        assert result.multiplier == 2

    def test_success_result(self):
        result = InterpolationResult(
            success=True,
            input_fps=24,
            output_fps=48,
            multiplier=2,
        )
        assert result.success is True
        assert result.output_fps == 48


class TestFrameInterpolationEngine:
    def setup_method(self):
        self.engine = FrameInterpolationEngine()

    def test_model_not_available(self):
        # Model path may not exist in test env
        info = self.engine.get_model_info()
        assert "available" in info

    def test_interpolate_missing_file(self):
        result = self.engine.interpolate(InterpolationRequest(input_path="nonexistent.mp4"))
        assert result.success is False
        assert "not found" in result.error

    def test_interpolate_unsupported_format(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("data")
        result = self.engine.interpolate(InterpolationRequest(input_path=str(f)))
        assert result.success is False
        assert "Unsupported" in result.error

    def test_interpolate_clip_missing_file(self):
        result = self.engine.interpolate_clip("nonexistent.mp4", "output.mp4", multiplier=2)
        assert result.success is False

    def test_supported_formats(self):
        assert ".mp4" in self.engine.SUPPORTED_FORMATS
        assert ".mov" in self.engine.SUPPORTED_FORMATS
        assert ".mkv" in self.engine.SUPPORTED_FORMATS

    def test_get_video_info_missing(self):
        result = self.engine._get_video_info(Path("nonexistent.mp4"))
        assert result is None
