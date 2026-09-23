"""Tests for publishing enhancements (Plan Sections 8.1-8.3)."""

from __future__ import annotations

import pytest

from kora.engines.publishing import (
    DisclaimerGenerator,
    DisclaimerType,
    Platform,
    PlatformConfig,
    PublishingMetadata,
    PublishingOptimizer,
    PublishingRequest,
    PublishingResult,
)


def make_test_request() -> PublishingRequest:
    return PublishingRequest(
        episode_id="ep001",
        title="Hamza Scores the Winning Goal",
        description="Episode 1 of Al Am El Kora",
        characters=["hamza", "ragab"],
        platforms=[Platform.YOUTUBE, Platform.TIKTOK],
        episode_number=1,
    )


class TestPublishingOptimizer:
    def test_generate_basic(self):
        optimizer = PublishingOptimizer()
        request = make_test_request()
        result = optimizer.generate(request)
        assert isinstance(result, PublishingResult)
        assert result.episode_id == "ep001"
        assert len(result.metadata) == 2

    def test_youtube_metadata(self):
        optimizer = PublishingOptimizer()
        request = PublishingRequest(
            episode_id="ep001",
            title="Test Episode",
            platforms=[Platform.YOUTUBE],
        )
        result = optimizer.generate(request)
        yt = [m for m in result.metadata if m.platform == Platform.YOUTUBE][0]
        assert yt.platform == Platform.YOUTUBE
        assert "Test Episode" in yt.title
        assert len(yt.tags) > 0

    def test_tiktok_metadata(self):
        optimizer = PublishingOptimizer()
        request = PublishingRequest(
            episode_id="ep001",
            title="Test Episode",
            platforms=[Platform.TIKTOK],
        )
        result = optimizer.generate(request)
        tt = [m for m in result.metadata if m.platform == Platform.TIKTOK][0]
        assert tt.platform == Platform.TIKTOK

    def test_title_truncation(self):
        optimizer = PublishingOptimizer()
        request = PublishingRequest(
            episode_id="ep001",
            title="A" * 200,
            platforms=[Platform.YOUTUBE],
        )
        result = optimizer.generate(request)
        assert len(result.metadata[0].title) <= 100

    def test_disclaimers_generated(self):
        optimizer = PublishingOptimizer()
        request = make_test_request()
        result = optimizer.generate(request)
        assert len(result.disclaimers) > 0
        assert "fictional" in result.disclaimers

    def test_seo_keywords(self):
        optimizer = PublishingOptimizer()
        request = make_test_request()
        result = optimizer.generate(request)
        assert "arabic comedy" in result.seo_keywords
        assert "hamza comedy" in result.seo_keywords

    def test_posting_schedule(self):
        optimizer = PublishingOptimizer()
        request = make_test_request()
        result = optimizer.generate(request)
        assert "youtube" in result.posting_schedule
        assert "tiktok" in result.posting_schedule

    def test_characters_in_description(self):
        optimizer = PublishingOptimizer()
        request = make_test_request()
        result = optimizer.generate(request)
        yt = [m for m in result.metadata if m.platform == Platform.YOUTUBE][0]
        assert "hamza" in yt.description.lower()

    def test_hashtags_limited(self):
        optimizer = PublishingOptimizer()
        request = PublishingRequest(
            episode_id="ep001",
            title="Test",
            platforms=[Platform.YOUTUBE],
        )
        result = optimizer.generate(request)
        config = PlatformConfig(platform=Platform.YOUTUBE)
        assert len(result.metadata[0].hashtags) <= config.max_hashtags

    def test_tags_limited(self):
        optimizer = PublishingOptimizer()
        request = PublishingRequest(
            episode_id="ep001",
            title="Test",
            platforms=[Platform.YOUTUBE],
        )
        result = optimizer.generate(request)
        config = PlatformConfig(platform=Platform.YOUTUBE)
        assert len(result.metadata[0].tags) <= config.max_tags

    def test_default_platforms(self):
        optimizer = PublishingOptimizer()
        request = PublishingRequest(episode_id="ep001", title="Test")
        result = optimizer.generate(request)
        platforms = [m.platform for m in result.metadata]
        assert Platform.YOUTUBE in platforms
        assert Platform.TIKTOK in platforms


class TestDisclaimerGenerator:
    def test_generate_default(self):
        gen = DisclaimerGenerator()
        text = gen.generate_default()
        assert "fictional" in text.lower()
        assert "ai" in text.lower()

    def test_generate_specific_types(self):
        gen = DisclaimerGenerator()
        result = gen.generate([DisclaimerType.FICTIONAL, DisclaimerType.PARODY])
        assert DisclaimerType.FICTIONAL.value in result
        assert DisclaimerType.PARODY.value in result
        assert len(result) == 2

    def test_all_disclaimer_types(self):
        gen = DisclaimerGenerator()
        for dtype in DisclaimerType:
            texts = gen.generate([dtype])
            assert dtype.value in texts
            assert len(texts[dtype.value]) > 0


class TestPlatformConfig:
    def test_youtube_config(self):
        from kora.engines.publishing import PLATFORM_CONFIGS

        config = PLATFORM_CONFIGS[Platform.YOUTUBE]
        assert config.max_title_length == 100
        assert config.max_duration_seconds == 43200

    def test_tiktok_config(self):
        from kora.engines.publishing import PLATFORM_CONFIGS

        config = PLATFORM_CONFIGS[Platform.TIKTOK]
        assert config.max_duration_seconds == 600

    def test_aspect_ratios(self):
        from kora.engines.publishing import PLATFORM_CONFIGS

        config = PLATFORM_CONFIGS[Platform.YOUTUBE]
        assert "16:9" in config.aspect_ratios
        assert "9:16" in config.aspect_ratios


class TestPublishingMetadata:
    def test_metadata_model(self):
        meta = PublishingMetadata(
            platform=Platform.YOUTUBE,
            title="Test",
            description="Description",
            tags=["tag1"],
            hashtags=["#tag1"],
        )
        assert meta.language == "ar"
        assert meta.visibility == "public"


class TestEnums:
    def test_platforms(self):
        assert Platform.YOUTUBE == "youtube"
        assert len(list(Platform)) == 7

    def test_disclaimer_types(self):
        assert DisclaimerType.FICTIONAL == "fictional"
        assert len(list(DisclaimerType)) == 6
