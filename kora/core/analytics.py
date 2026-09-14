"""Analytics schema — episode metrics and content analytics.

Reference: docs/23-ops-observability-analytics.md
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Platform(StrEnum):
    """Publishing platforms."""

    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    X = "x"


class ContentFormat(StrEnum):
    """Content formats."""

    SHORT = "short"  # < 60s
    MEDIUM = "medium"  # 1-5 min
    LONG = "long"  # > 5 min


class EpisodeMetrics(BaseModel):
    """Metrics for a published episode."""

    episode_id: str
    platform: Platform
    format: ContentFormat = ContentFormat.SHORT

    # Publishing
    published_at: str = ""
    title: str = ""
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    thumbnail_variant: str = ""

    # Performance
    impressions: int = 0
    views: int = 0
    ctr: float = 0.0  # click-through rate
    retention: float = 0.0  # average watch percentage
    watch_time_seconds: float = 0.0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    subscriber_gain: int = 0

    # Content analysis
    hook_score: float = 0.0  # 0-10
    comedy_score: float = 0.0  # 0-10
    character_consistency: float = 0.0  # 0-10

    @property
    def engagement_rate(self) -> float:
        """Engagement rate (likes + comments + shares) / views."""
        if self.views == 0:
            return 0.0
        return (self.likes + self.comments + self.shares) / self.views

    @property
    def cost_per_view(self) -> float:
        """Cost per view (placeholder — needs cost data)."""
        return 0.0


class ProductionMetrics(BaseModel):
    """Production metrics for an episode."""

    episode_id: str

    # Timing
    script_generation_time: float = 0.0
    tts_generation_time: float = 0.0
    visual_generation_time: float = 0.0
    render_time: float = 0.0
    total_pipeline_time: float = 0.0

    # Resources
    peak_vram_gb: float = 0.0
    peak_ram_gb: float = 0.0
    disk_used_gb: float = 0.0
    gpu_utilization_avg: float = 0.0

    # Quality
    qc_pass: bool = False
    qc_blockers: int = 0
    qc_warnings: int = 0
    human_review_passed: bool = False

    # Cost estimate
    gpu_hours: float = 0.0
    electricity_kwh: float = 0.0
    external_api_cost: float = 0.0

    @property
    def efficiency_score(self) -> float:
        """Efficiency = pipeline_time / (actual_duration * 10)."""
        if self.total_pipeline_time == 0:
            return 0.0
        return min(10.0, 100.0 / self.total_pipeline_time)


class AnalyticsStore:
    """In-memory analytics store (v0.4 placeholder).

    v0.5 will add SQLite persistence for analytics.
    """

    def __init__(self) -> None:
        self._episode_metrics: dict[str, EpisodeMetrics] = {}
        self._production_metrics: dict[str, ProductionMetrics] = {}

    def record_episode(self, metrics: EpisodeMetrics) -> None:
        """Record episode performance metrics."""
        self._episode_metrics[metrics.episode_id] = metrics

    def record_production(self, metrics: ProductionMetrics) -> None:
        """Record production metrics."""
        self._production_metrics[metrics.episode_id] = metrics

    def get_episode(self, episode_id: str) -> EpisodeMetrics | None:
        """Get episode metrics."""
        return self._episode_metrics.get(episode_id)

    def get_production(self, episode_id: str) -> ProductionMetrics | None:
        """Get production metrics."""
        return self._production_metrics.get(episode_id)

    def list_episodes(self) -> list[EpisodeMetrics]:
        """List all episode metrics."""
        return list(self._episode_metrics.values())

    def list_production(self) -> list[ProductionMetrics]:
        """List all production metrics."""
        return list(self._production_metrics.values())

    def summary(self) -> dict:
        """Get analytics summary."""
        episodes = self.list_episodes()
        production = self.list_production()

        total_views = sum(e.views for e in episodes)
        total_engagement = sum(e.likes + e.comments + e.shares for e in episodes)
        avg_retention = sum(e.retention for e in episodes) / len(episodes) if episodes else 0.0

        return {
            "total_episodes": len(episodes),
            "total_views": total_views,
            "total_engagement": total_engagement,
            "avg_retention": avg_retention,
            "total_production_time": sum(p.total_pipeline_time for p in production),
            "avg_vram_peak": (
                sum(p.peak_vram_gb for p in production) / len(production) if production else 0.0
            ),
        }
