"""Tests for analytics module.

Reference: docs/23-ops-observability-analytics.md
"""

from __future__ import annotations

from kora.core.analytics import (
    AnalyticsStore,
    ContentFormat,
    EpisodeMetrics,
    Platform,
    ProductionMetrics,
)


class TestEpisodeMetrics:
    """EpisodeMetrics model."""

    def test_defaults(self) -> None:
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE)
        assert m.views == 0
        assert m.engagement_rate == 0.0

    def test_engagement_rate(self) -> None:
        m = EpisodeMetrics(
            episode_id="ep01",
            platform=Platform.YOUTUBE,
            views=1000,
            likes=50,
            comments=10,
            shares=5,
        )
        assert m.engagement_rate == 0.065

    def test_engagement_rate_zero_views(self) -> None:
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE)
        assert m.engagement_rate == 0.0


class TestProductionMetrics:
    """ProductionMetrics model."""

    def test_defaults(self) -> None:
        m = ProductionMetrics(episode_id="ep01")
        assert m.qc_pass is False
        assert m.efficiency_score == 0.0

    def test_efficiency_score(self) -> None:
        m = ProductionMetrics(episode_id="ep01", total_pipeline_time=10.0)
        assert m.efficiency_score == 10.0


class TestAnalyticsStore:
    """AnalyticsStore operations."""

    def test_record_and_get(self) -> None:
        store = AnalyticsStore()
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE, views=100)
        store.record_episode(m)

        result = store.get_episode("ep01")
        assert result is not None
        assert result.views == 100

    def test_record_production(self) -> None:
        store = AnalyticsStore()
        m = ProductionMetrics(episode_id="ep01", peak_vram_gb=12.5)
        store.record_production(m)

        result = store.get_production("ep01")
        assert result is not None
        assert result.peak_vram_gb == 12.5

    def test_list_episodes(self) -> None:
        store = AnalyticsStore()
        store.record_episode(EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE))
        store.record_episode(EpisodeMetrics(episode_id="ep02", platform=Platform.TIKTOK))

        assert len(store.list_episodes()) == 2

    def test_summary(self) -> None:
        store = AnalyticsStore()
        store.record_episode(
            EpisodeMetrics(
                episode_id="ep01",
                platform=Platform.YOUTUBE,
                views=1000,
                retention=0.65,
            )
        )
        store.record_production(
            ProductionMetrics(episode_id="ep01", total_pipeline_time=30.0, peak_vram_gb=13.0)
        )

        summary = store.summary()
        assert summary["total_episodes"] == 1
        assert summary["total_views"] == 1000
        assert summary["avg_retention"] == 0.65


class TestPlatform:
    """Platform enum."""

    def test_all_platforms(self) -> None:
        platforms = [p.value for p in Platform]
        assert "youtube" in platforms
        assert "tiktok" in platforms


class TestContentFormat:
    """ContentFormat enum."""

    def test_all_formats(self) -> None:
        formats = [f.value for f in ContentFormat]
        assert "short" in formats
        assert "medium" in formats
        assert "long" in formats
