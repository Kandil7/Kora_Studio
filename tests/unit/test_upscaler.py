"""Tests for upscaler engine."""

from kora.engines.upscaler import (
    UpscaleMode,
    UpscaleRequest,
    UpscaleResult,
    UpscalerEngine,
)


class TestUpscaleMode:
    def test_modes(self):
        assert UpscaleMode.LANCZOS == "lanczos"
        assert UpscaleMode.ESRGAN == "esrgan"


class TestUpscaleRequest:
    def test_default_request(self):
        req = UpscaleRequest(input_path="test.mp4")
        assert req.target_resolution == (1920, 1080)
        assert req.mode == UpscaleMode.LANCZOS


class TestUpscalerEngine:
    def setup_method(self):
        self.engine = UpscalerEngine()

    def test_missing_input(self):
        result = self.engine.upscale(UpscaleRequest(input_path="nonexistent.mp4"))
        assert result.success is False
        assert "not found" in result.error

    def test_unsupported_format(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("data")
        result = self.engine.upscale(UpscaleRequest(input_path=str(f)))
        assert result.success is False
        assert "Unsupported" in result.error

    def test_upscale_video_missing(self):
        result = self.engine.upscale_video("nonexistent.mp4", "out.mp4")
        assert result.success is False

    def test_supported_formats(self):
        assert ".mp4" in self.engine.SUPPORTED_FORMATS
        assert ".png" in self.engine.SUPPORTED_FORMATS
        assert ".jpg" in self.engine.SUPPORTED_FORMATS

    def test_model_not_available(self):
        assert not self.engine.is_model_available("nonexistent.pth")
