"""Tests for core analytics schema (kora/core/analytics.py)."""

from __future__ import annotations

import pytest

from kora.core.analytics import (
    AnalyticsStore,
    ContentFormat,
    EpisodeMetrics,
    Platform,
    ProductionMetrics,
)


class TestEpisodeMetrics:
    def test_defaults(self) -> None:
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE)
        assert m.views == 0
        assert m.engagement_rate == 0.0
        assert m.cost_per_view == 0.0

    def test_engagement_rate(self) -> None:
        m = EpisodeMetrics(
            episode_id="ep01",
            platform=Platform.TIKTOK,
            views=1000,
            likes=50,
            comments=10,
            shares=5,
        )
        assert m.engagement_rate == pytest.approx(0.065)

    def test_engagement_rate_zero_views(self) -> None:
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.INSTAGRAM, views=0)
        assert m.engagement_rate == 0.0

    def test_format_default(self) -> None:
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE)
        assert m.format == ContentFormat.SHORT


class TestProductionMetrics:
    def test_defaults(self) -> None:
        m = ProductionMetrics(episode_id="ep01")
        assert m.total_pipeline_time == 0.0
        assert m.efficiency_score == 0.0

    def test_efficiency_score(self) -> None:
        m = ProductionMetrics(episode_id="ep01", total_pipeline_time=10.0)
        assert m.efficiency_score == pytest.approx(10.0)

    def test_efficiency_score_capped(self) -> None:
        m = ProductionMetrics(episode_id="ep01", total_pipeline_time=1.0)
        assert m.efficiency_score == 10.0  # capped at 10


class TestAnalyticsStore:
    def test_record_and_get_episode(self) -> None:
        store = AnalyticsStore()
        m = EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE, views=500)
        store.record_episode(m)
        assert store.get_episode("ep01") is m
        assert store.get_episode("nonexistent") is None

    def test_record_and_get_production(self) -> None:
        store = AnalyticsStore()
        m = ProductionMetrics(episode_id="ep01", total_pipeline_time=15.0)
        store.record_production(m)
        assert store.get_production("ep01") is m
        assert store.get_production("nonexistent") is None

    def test_list_episodes(self) -> None:
        store = AnalyticsStore()
        store.record_episode(EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE))
        store.record_episode(EpisodeMetrics(episode_id="ep02", platform=Platform.TIKTOK))
        assert len(store.list_episodes()) == 2

    def test_list_production(self) -> None:
        store = AnalyticsStore()
        store.record_production(ProductionMetrics(episode_id="ep01"))
        assert len(store.list_production()) == 1

    def test_summary_empty(self) -> None:
        store = AnalyticsStore()
        s = store.summary()
        assert s["total_episodes"] == 0
        assert s["total_views"] == 0
        assert s["avg_retention"] == 0.0

    def test_summary_with_data(self) -> None:
        store = AnalyticsStore()
        store.record_episode(
            EpisodeMetrics(
                episode_id="ep01",
                platform=Platform.YOUTUBE,
                views=1000,
                likes=100,
                comments=20,
                shares=10,
                retention=0.75,
            )
        )
        store.record_production(ProductionMetrics(episode_id="ep01", total_pipeline_time=20.0))
        s = store.summary()
        assert s["total_episodes"] == 1
        assert s["total_views"] == 1000
        assert s["total_engagement"] == 130
        assert s["avg_retention"] == pytest.approx(0.75)
        assert s["total_production_time"] == 20.0

    def test_delete_episode(self) -> None:
        store = AnalyticsStore()
        store.record_episode(EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE))
        store.record_production(ProductionMetrics(episode_id="ep01"))
        assert store.delete_episode("ep01") is True
        assert store.get_episode("ep01") is None
        assert store.get_production("ep01") is None

    def test_delete_nonexistent(self) -> None:
        store = AnalyticsStore()
        assert store.delete_episode("nonexistent") is False

    def test_summary_persistence_label(self) -> None:
        store_memory = AnalyticsStore()
        assert store_memory.summary()["persistence"] == "memory"


class TestAnalyticsStoreSQLite:
    """Tests for SQLite-persisted AnalyticsStore."""

    def test_sqlite_persistence(self, tmp_path: object) -> None:
        from pathlib import Path

        db_path = str(Path(str(tmp_path)) / "analytics.db")

        # First store: write data
        store1 = AnalyticsStore(db_path=db_path)
        store1.record_episode(
            EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE, views=500)
        )
        store1.record_production(ProductionMetrics(episode_id="ep01", total_pipeline_time=10.0))
        store1.close()

        # Second store: load from same DB
        store2 = AnalyticsStore(db_path=db_path)
        ep = store2.get_episode("ep01")
        assert ep is not None
        assert ep.views == 500
        prod = store2.get_production("ep01")
        assert prod is not None
        assert prod.total_pipeline_time == 10.0
        store2.close()

    def test_sqlite_overwrite(self, tmp_path: object) -> None:
        from pathlib import Path

        db_path = str(Path(str(tmp_path)) / "analytics.db")

        store = AnalyticsStore(db_path=db_path)
        store.record_episode(
            EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE, views=100)
        )
        # Overwrite with new data
        store.record_episode(
            EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE, views=999)
        )
        ep = store.get_episode("ep01")
        assert ep is not None
        assert ep.views == 999
        store.close()

    def test_sqlite_delete(self, tmp_path: object) -> None:
        from pathlib import Path

        db_path = str(Path(str(tmp_path)) / "analytics.db")

        store = AnalyticsStore(db_path=db_path)
        store.record_episode(EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE))
        store.record_production(ProductionMetrics(episode_id="ep01"))
        assert store.delete_episode("ep01") is True
        assert store.get_episode("ep01") is None

        # Verify persisted deletion
        store.close()
        store2 = AnalyticsStore(db_path=db_path)
        assert store2.get_episode("ep01") is None
        store2.close()

    def test_sqlite_summary_persistence(self, tmp_path: object) -> None:
        from pathlib import Path

        db_path = str(Path(str(tmp_path)) / "analytics.db")

        store = AnalyticsStore(db_path=db_path)
        store.record_episode(
            EpisodeMetrics(episode_id="ep01", platform=Platform.YOUTUBE, views=1000)
        )
        s = store.summary()
        assert s["persistence"] == "sqlite"
        store.close()
