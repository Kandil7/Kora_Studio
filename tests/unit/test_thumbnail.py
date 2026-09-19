"""Tests for thumbnail automation engine.

Covers:
- ThumbnailRequest model
- ThumbnailResult model
- ThumbnailEngine generation
- Platform dimensions
- Multi-platform generation
"""

from kora.engines.thumbnail import (
    PLATFORM_DIMENSIONS,
    ThumbnailEngine,
    ThumbnailPlatform,
    ThumbnailRequest,
    ThumbnailResult,
    ThumbnailTemplate,
)


class TestThumbnailRequest:
    def test_defaults(self):
        req = ThumbnailRequest(episode_id="ep01", title_arabic="-test")
        assert req.platform == ThumbnailPlatform.YOUTUBE
        assert req.template == ThumbnailTemplate.EPISODE

    def test_custom_platform(self):
        req = ThumbnailRequest(
            episode_id="ep01",
            title_arabic="test",
            platform=ThumbnailPlatform.TIKTOK,
        )
        assert req.platform == ThumbnailPlatform.TIKTOK


class TestThumbnailResult:
    def test_success(self):
        result = ThumbnailResult(
            episode_id="ep01",
            output_path="/tmp/thumb.png",
            platform=ThumbnailPlatform.YOUTUBE,
            width=1280,
            height=720,
        )
        assert result.success is True

    def test_failure(self):
        result = ThumbnailResult(
            episode_id="ep01",
            output_path="",
            platform=ThumbnailPlatform.YOUTUBE,
            width=0,
            height=0,
            success=False,
            error="Generation failed",
        )
        assert result.success is False


class TestThumbnailEngine:
    def test_init_creates_dir(self, tmp_path):
        engine = ThumbnailEngine(tmp_path / "thumbnails")
        assert (tmp_path / "thumbnails").exists()

    def test_generate_placeholder(self, tmp_path):
        engine = ThumbnailEngine(tmp_path / "thumbnails")
        req = ThumbnailRequest(
            episode_id="ep01",
            title_arabic="اختبار",
            platform=ThumbnailPlatform.YOUTUBE,
        )
        result = engine.generate(req)
        assert result.success is True
        assert result.width == 1280
        assert result.height == 720

    def test_generate_tiktok(self, tmp_path):
        engine = ThumbnailEngine(tmp_path / "thumbnails")
        req = ThumbnailRequest(
            episode_id="ep01",
            title_arabic="تيك توك",
            platform=ThumbnailPlatform.TIKTOK,
        )
        result = engine.generate(req)
        assert result.width == 1080
        assert result.height == 1920

    def test_generate_all_platforms(self, tmp_path):
        engine = ThumbnailEngine(tmp_path / "thumbnails")
        results = engine.generate_all_platforms("ep01", "جميع المنصات")
        assert len(results) == len(ThumbnailPlatform)
        assert all(r.success for r in results)

    def test_get_platform_specs(self, tmp_path):
        engine = ThumbnailEngine(tmp_path / "thumbnails")
        specs = engine.get_platform_specs(ThumbnailPlatform.YOUTUBE)
        assert specs["width"] == 1280
        assert specs["height"] == 720
        assert specs["aspect_ratio"] == "1280:720"

    def test_platform_dimensions_complete(self):
        for platform in ThumbnailPlatform:
            assert platform in PLATFORM_DIMENSIONS
            w, h = PLATFORM_DIMENSIONS[platform]
            assert w > 0
            assert h > 0
