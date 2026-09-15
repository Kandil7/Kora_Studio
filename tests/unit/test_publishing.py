"""Tests for publishing engine (P12).

Covers:
- ExportFormat configuration per platform
- Platform validation (file size, title, description, tags)
- Metadata generation from episode data
- Export result handling
- Multi-platform export
"""

from pathlib import Path

import pytest

from kora.engines.publishing import (
    ExportFormat,
    ExportResult,
    EpisodeMetadata,
    Platform,
    PLATFORM_FORMATS,
    PublishingEngine,
)


class TestExportFormat:
    def test_youtube_format(self):
        fmt = PLATFORM_FORMATS[Platform.YOUTUBE]
        assert fmt.max_duration_seconds == 43200
        assert fmt.resolution == (1920, 1080)
        assert fmt.max_tags == 500

    def test_tiktok_format(self):
        fmt = PLATFORM_FORMATS[Platform.TIKTOK]
        assert fmt.max_duration_seconds == 600
        assert fmt.resolution == (1080, 1920)  # Vertical
        assert fmt.max_file_size_mb == 287

    def test_instagram_format(self):
        fmt = PLATFORM_FORMATS[Platform.INSTAGRAM]
        assert fmt.max_duration_seconds == 90

    def test_twitter_format(self):
        fmt = PLATFORM_FORMATS[Platform.TWITTER]
        assert fmt.max_duration_seconds == 140
        assert fmt.resolution == (1280, 720)


class TestEpisodeMetadata:
    def test_defaults(self):
        meta = EpisodeMetadata(title="Test", description="Desc")
        assert meta.title == "Test"
        assert meta.language == "ar"
        assert meta.is_kids_content is False

    def test_with_tags(self):
        meta = EpisodeMetadata(
            title="Test",
            description="Desc",
            tags=["comedy", "arabic"],
        )
        assert len(meta.tags) == 2


class TestPublishingEngine:
    def test_init(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path / "publish"))
        assert (tmp_path / "publish").exists()

    def test_get_export_format(self):
        engine = PublishingEngine()
        fmt = engine.get_export_format(Platform.YOUTUBE)
        assert fmt.platform == Platform.YOUTUBE
        assert fmt.max_duration_seconds == 43200

    def test_list_platforms(self):
        engine = PublishingEngine()
        platforms = engine.list_platforms()
        assert len(platforms) == 5
        assert any(p["platform"] == "youtube" for p in platforms)


class TestValidation:
    def test_validate_missing_file(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        meta = EpisodeMetadata(title="Test", description="Desc")
        issues = engine.validate_for_platform(tmp_path / "nonexistent.mp4", Platform.YOUTUBE, meta)
        assert any("File not found" in i for i in issues)

    def test_validate_title_too_long(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        # Create dummy video file
        video = tmp_path / "test.mp4"
        video.write_bytes(b"\x00" * 1024)

        meta = EpisodeMetadata(
            title="x" * 200,  # Exceeds YouTube limit
            description="Desc",
        )
        issues = engine.validate_for_platform(video, Platform.YOUTUBE, meta)
        assert any("Title too long" in i for i in issues)

    def test_validate_description_too_long(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        video = tmp_path / "test.mp4"
        video.write_bytes(b"\x00" * 1024)

        meta = EpisodeMetadata(
            title="Test",
            description="x" * 6000,  # Exceeds YouTube limit
        )
        issues = engine.validate_for_platform(video, Platform.YOUTUBE, meta)
        assert any("Description too long" in i for i in issues)

    def test_validate_too_many_tags(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        video = tmp_path / "test.mp4"
        video.write_bytes(b"\x00" * 1024)

        meta = EpisodeMetadata(
            title="Test",
            description="Desc",
            tags=[f"tag{i}" for i in range(100)],  # Exceeds TikTok limit (30)
        )
        issues = engine.validate_for_platform(video, Platform.TIKTOK, meta)
        assert any("Too many tags" in i for i in issues)

    def test_validate_passes(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        video = tmp_path / "test.mp4"
        video.write_bytes(b"\x00" * 1024)

        meta = EpisodeMetadata(
            title="Test Episode",
            description="A funny Arabic comedy episode",
            tags=["comedy"],
        )
        issues = engine.validate_for_platform(video, Platform.YOUTUBE, meta)
        assert len(issues) == 0


class TestMetadataGeneration:
    def test_generate_metadata(self):
        engine = PublishingEngine()
        meta = engine.generate_metadata("ep001", "حلقة مضحكة")
        assert meta.title == "حلقة مضحكة"
        assert "كوميدي" in meta.tags
        assert "عربي" in meta.tags

    def test_generate_with_custom_tags(self):
        engine = PublishingEngine()
        meta = engine.generate_metadata("ep001", "Test", tags=["custom", "tags"])
        assert "custom" in meta.tags
        assert "tags" in meta.tags


class TestExport:
    def test_export_missing_file(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        meta = EpisodeMetadata(title="Test", description="Desc")
        result = engine.export_for_platform(tmp_path / "nonexistent.mp4", Platform.YOUTUBE, meta)
        assert result.success is False
        assert result.error is not None

    def test_export_success(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        video = tmp_path / "test.mp4"
        video.write_bytes(b"\x00" * 1024)

        meta = EpisodeMetadata(
            title="Test Episode",
            description="A funny episode",
            tags=["comedy"],
        )
        result = engine.export_for_platform(
            video, Platform.YOUTUBE, meta, output_name="test_export.mp4"
        )
        assert result.success is True
        assert result.platform == Platform.YOUTUBE
        assert result.file_size_bytes == 1024
        assert result.output_path is not None

        # Check output exists
        assert Path(result.output_path).exists()

        # Check metadata saved
        meta_path = Path(result.output_path).parent / "test_export.mp4.metadata.json"
        assert meta_path.exists()

    def test_export_all_platforms(self, tmp_path):
        engine = PublishingEngine(output_dir=str(tmp_path))
        video = tmp_path / "test.mp4"
        video.write_bytes(b"\x00" * 1024)

        meta = EpisodeMetadata(
            title="Test Episode",
            description="A funny episode",
            tags=["comedy"],
        )
        results = engine.export_all_platforms(video, meta)
        assert len(results) == 5
        # YouTube should succeed (file is tiny)
        assert results[Platform.YOUTUBE].success is True
        # TikTok should also succeed (file is tiny)
        assert results[Platform.TIKTOK].success is True


class TestExportResult:
    def test_defaults(self):
        result = ExportResult()
        assert result.success is False
        assert result.warnings == []

    def test_with_warnings(self):
        result = ExportResult(
            success=True,
            warnings=["Low quality video"],
        )
        assert result.success is True
        assert len(result.warnings) == 1
