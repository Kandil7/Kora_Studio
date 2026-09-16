"""Analytics engine — performance feedback loop for episodes.

Tracks:
- Episode performance (views, likes, shares, CTR)
- Retention curves (where viewers drop off)
- Script effectiveness (hook success, punchline impact)
- TTS quality feedback (audience reactions)
- Improvement suggestions based on data

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class EpisodePerformance(BaseModel):
    """Performance metrics for a published episode."""

    episode_id: str
    platform: str
    views: int = 0
    likes: int = 0
    shares: int = 0
    comments: int = 0
    watch_time_seconds: float = 0.0
    average_view_duration: float = 0.0
    click_through_rate: float = 0.0  # CTR percentage
    retention_rate: float = 0.0  # % who watched to end
    engagement_rate: float = 0.0  # (likes + shares) / views
    published_at: str | None = None
    collected_at: str | None = None


class RetentionPoint(BaseModel):
    """A single point on the retention curve."""

    timestamp_seconds: float
    viewers_remaining: int
    retention_percentage: float


class RetentionCurve(BaseModel):
    """Complete retention curve for an episode."""

    episode_id: str
    total_viewers: int = 0
    points: list[RetentionPoint] = Field(default_factory=list)

    @property
    def average_retention(self) -> float:
        if not self.points:
            return 0.0
        return sum(p.retention_percentage for p in self.points) / len(self.points)

    @property
    def drop_off_points(self) -> list[RetentionPoint]:
        """Find significant drop-off points (>5% drop)."""
        if len(self.points) < 2:
            return []
        drops: list[RetentionPoint] = []
        for i in range(1, len(self.points)):
            prev = self.points[i - 1].retention_percentage
            curr = self.points[i].retention_percentage
            if prev - curr > 5.0:
                drops.append(self.points[i])
        return drops


class ScriptFeedback(BaseModel):
    """Feedback on script effectiveness."""

    episode_id: str
    hook_effectiveness: float = 0.0  # 0-10, based on early retention
    punchline_impact: float = 0.0  # 0-10, based on engagement spike
    pacing_score: float = 0.0  # 0-10, based on retention curve smoothness
    dialogue_quality: float = 0.0  # 0-10, based on comments analysis
    overall_score: float = 0.0
    suggestions: list[str] = Field(default_factory=list)


class ImprovementSuggestion(BaseModel):
    """A specific improvement suggestion based on data."""

    category: str  # hook, punchline, pacing, tts, visual
    priority: str  # high, medium, low
    description: str
    expected_impact: str  # e.g., "+5% retention"
    based_on: str  # metric or observation


class AnalyticsEngine:
    """Tracks episode performance and generates improvement suggestions.

    Data flow: publish → collect metrics → analyze → suggest → iterate
    """

    def __init__(self, data_dir: str = "projects/.kora/analytics") -> None:
        self._data_dir = Path(data_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def record_performance(self, performance: EpisodePerformance) -> Path:
        """Record episode performance metrics."""
        perf_file = self._data_dir / f"{performance.episode_id}_performance.json"
        perf_file.write_text(
            performance.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return perf_file

    def get_performance(self, episode_id: str) -> EpisodePerformance | None:
        """Load performance data for an episode."""
        perf_file = self._data_dir / f"{episode_id}_performance.json"
        if not perf_file.exists():
            return None
        data = perf_file.read_text(encoding="utf-8")
        return EpisodePerformance.model_validate_json(data)

    def record_retention(self, curve: RetentionCurve) -> Path:
        """Record retention curve data."""
        retention_file = self._data_dir / f"{curve.episode_id}_retention.json"
        retention_file.write_text(
            curve.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return retention_file

    def analyze_hook_effectiveness(self, curve: RetentionCurve) -> float:
        """Analyze hook effectiveness based on first 30 seconds.

        Returns score 0-10:
        - 10: 90%+ retained after 30s
        - 5: 50% retained
        - 0: <20% retained
        """
        if not curve.points:
            return 5.0  # No data, neutral score

        # Find retention at 30 seconds
        for point in curve.points:
            if point.timestamp_seconds >= 30.0:
                return min(10.0, point.retention_percentage / 10.0)

        # If curve is shorter than 30s, use final retention
        return min(10.0, curve.points[-1].retention_percentage / 10.0)

    def analyze_punchline_impact(self, curve: RetentionCurve, punchline_timestamp: float) -> float:
        """Analyze punchline impact based on engagement around punchline.

        Returns score 0-10 based on:
        - Retention before vs after punchline
        - Engagement spike
        """
        if len(curve.points) < 2:
            return 5.0

        # Find retention before and after punchline
        before = [p for p in curve.points if p.timestamp_seconds < punchline_timestamp]
        after = [p for p in curve.points if p.timestamp_seconds >= punchline_timestamp]

        if not before or not after:
            return 5.0

        avg_before = sum(p.retention_percentage for p in before) / len(before)
        avg_after = sum(p.retention_percentage for p in after) / len(after)

        # Good punchline: retention stabilizes or increases
        diff = avg_after - avg_before
        if diff > 0:
            return min(10.0, 5.0 + diff / 2.0)
        else:
            return max(0.0, 5.0 + diff / 2.0)

    def analyze_pacing(self, curve: RetentionCurve) -> float:
        """Analyze pacing based on retention curve smoothness.

        Good pacing = gradual decline, no sudden drops.
        Returns score 0-10.
        """
        drops = curve.drop_off_points
        if not drops:
            return 8.0  # Smooth curve

        # Penalize based on number and severity of drops
        penalty = sum(100 - p.retention_percentage for p in drops) / len(drops)
        return max(0.0, 8.0 - penalty / 10.0)

    def generate_suggestions(
        self, performance: EpisodePerformance, curve: RetentionCurve | None
    ) -> list[ImprovementSuggestion]:
        """Generate improvement suggestions based on performance data."""
        suggestions: list[ImprovementSuggestion] = []

        # CTR suggestions
        if performance.click_through_rate < 2.0:
            suggestions.append(
                ImprovementSuggestion(
                    category="hook",
                    priority="high",
                    description="CTR is low. Consider a more compelling title and thumbnail.",
                    expected_impact="+2-5% CTR",
                    based_on=f"CTR: {performance.click_through_rate:.1f}%",
                )
            )

        # Retention suggestions
        if performance.retention_rate < 50.0:
            suggestions.append(
                ImprovementSuggestion(
                    category="pacing",
                    priority="high",
                    description="Retention is low. Review pacing and remove slow sections.",
                    expected_impact="+10-20% retention",
                    based_on=f"Retention: {performance.retention_rate:.1f}%",
                )
            )

        # Engagement suggestions
        if performance.engagement_rate < 1.0:
            suggestions.append(
                ImprovementSuggestion(
                    category="punchline",
                    priority="medium",
                    description=(
                        "Engagement is low. Strengthen punchline and add shareable moments."
                    ),
                    expected_impact="+2-3% engagement",
                    based_on=f"Engagement: {performance.engagement_rate:.1f}%",
                )
            )

        # Retention curve suggestions
        if curve:
            drops = curve.drop_off_points
            for drop in drops[:3]:  # Top 3 drop-off points
                ts = drop.timestamp_seconds
                suggestions.append(
                    ImprovementSuggestion(
                        category="pacing",
                        priority="medium",
                        description=(
                            f"Significant drop at {ts:.0f}s. Review content at this point."
                        ),
                        expected_impact="+5% retention",
                        based_on=f"Drop to {drop.retention_percentage:.1f}%",
                    )
                )

        return suggestions

    def generate_script_feedback(
        self, episode_id: str, curve: RetentionCurve | None
    ) -> ScriptFeedback:
        """Generate script feedback based on performance data."""
        hook_score = 5.0
        punchline_score = 5.0
        pacing_score = 5.0

        if curve:
            hook_score = self.analyze_hook_effectiveness(curve)
            pacing_score = self.analyze_pacing(curve)

        overall = (hook_score + punchline_score + pacing_score) / 3.0

        suggestions: list[str] = []
        if hook_score < 5.0:
            suggestions.append("Hook needs improvement - viewers dropping early")
        if punchline_score < 5.0:
            suggestions.append("Punchline not landing - consider stronger payoff")
        if pacing_score < 5.0:
            suggestions.append("Pacing issues detected - smooth out retention curve")

        return ScriptFeedback(
            episode_id=episode_id,
            hook_effectiveness=hook_score,
            punchline_impact=punchline_score,
            pacing_score=pacing_score,
            overall_score=overall,
            suggestions=suggestions,
        )

    def get_aggregate_stats(self) -> dict[str, float]:
        """Get aggregate performance stats across all episodes."""
        perf_files = list(self._data_dir.glob("*_performance.json"))
        if not perf_files:
            return {}

        total_views = 0
        total_engagement = 0.0
        total_ctr = 0.0
        total_retention = 0.0
        count = 0

        for pf in perf_files:
            data = pf.read_text(encoding="utf-8")
            perf = EpisodePerformance.model_validate_json(data)
            total_views += perf.views
            total_engagement += perf.engagement_rate
            total_ctr += perf.click_through_rate
            total_retention += perf.retention_rate
            count += 1

        if count == 0:
            return {}

        return {
            "total_episodes": count,
            "total_views": total_views,
            "avg_engagement_rate": total_engagement / count,
            "avg_ctr": total_ctr / count,
            "avg_retention": total_retention / count,
        }
