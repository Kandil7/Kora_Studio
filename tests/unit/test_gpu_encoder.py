"""Tests for gpu_encoder engine."""

from kora.engines.gpu_encoder import (
    EncoderType,
    GPUEncoder,
    QualityProfile,
    PROFILES,
)


class TestEncoderType:
    def test_encoders(self):
        assert EncoderType.H264_NVENC == "h264_nvenc"
        assert EncoderType.HEVC_NVENC == "hevc_nvenc"
        assert EncoderType.LIBX264 == "libx264"


class TestQualityProfile:
    def test_default_profile(self):
        p = QualityProfile(
            name="test",
            encoder=EncoderType.LIBX264,
            preset="medium",
            crf=23,
            pixel_format="yuv420p",
        )
        assert p.crf == 23
        assert p.extra_args == []


class TestGPUEncoder:
    def setup_method(self):
        self.encoder = GPUEncoder()

    def test_profiles_exist(self):
        assert "fast_1080p" in PROFILES
        assert "broadcast_hevc" in PROFILES

    def test_get_profile_missing(self):
        result = self.encoder.get_profile("nonexistent")
        assert result is None

    def test_best_encoder_fallback(self):
        # Will fallback to libx264 if no NVENC
        best = self.encoder.best_encoder()
        assert isinstance(best, EncoderType)

    def test_build_encode_args(self):
        profile = PROFILES["fast_1080p"]
        args = self.encoder.build_encode_args(profile)
        assert "-c:v" in args
        assert "-preset" in args
        assert "-pix_fmt" in args

    def test_available_encoders(self):
        encoders = self.encoder.available_encoders()
        assert isinstance(encoders, list)
