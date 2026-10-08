"""Analytics feedback loop — LLM interpretation, comment clustering.

Plan Sections 11.1, 11.2, 11.3: Analytics interpreter, comment analyzer,
performance feedback loop.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class MetricType(StrEnum):
    """Types of performance metrics."""

    VIEWS = "views"
    LIKES = "likes"
    COMMENTS = "comments"
    SHARES = "shares"
    WATCH_TIME = "watch_time"
    ENGAGEMENT_RATE = "engagement_rate"
    CLICK_THROUGH = "click_through"
    RETENTION = "retention"


class CommentSentiment(StrEnum):
    """Comment sentiment categories."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    SUGGESTION = "suggestion"
    QUESTION = "question"


class ContentCategory(StrEnum):
    """Content categories for analysis."""

    COMEDY = "comedy"
    EDUCATIONAL = "educational"
    DRAMA = "drama"
    INTERVIEW = "interview"
    BEHIND_THE_SCENES = "behind_the_scenes"


class PerformanceMetric(BaseModel):
    """A single performance metric."""

    metric_type: MetricType
    value: float
    previous_value: float = 0.0
    target_value: float = 0.0
    timestamp: str = ""
    source: str = ""

    @property
    def change_pct(self) -> float:
        if self.previous_value == 0:
            return 0.0
        return (self.value - self.previous_value) / self.previous_value * 100

    @property
    def target_pct(self) -> float:
        if self.target_value == 0:
            return 0.0
        return self.value / self.target_value * 100


class Comment(BaseModel):
    """A single comment for analysis."""

    comment_id: str
    text: str
    platform: str = ""
    likes: int = 0
    replies: int = 0
    timestamp: str = ""
    author: str = ""


class ClusteredComment(BaseModel):
    """A comment assigned to a cluster."""

    comment: Comment
    cluster: str
    sentiment: CommentSentiment
    confidence: float = 0.0
    keywords: list[str] = Field(default_factory=list)


class AnalyticsReport(BaseModel):
    """Aggregated analytics report."""

    episode_id: str
    metrics: list[PerformanceMetric] = Field(default_factory=list)
    comments_analyzed: int = 0
    top_clusters: list[tuple[str, int]] = Field(default_factory=list)
    sentiment_distribution: dict[str, int] = Field(default_factory=dict)
    insights: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)


class CommentCluster(BaseModel):
    """A cluster of related comments."""

    cluster_id: str
    name: str
    keywords: list[str] = Field(default_factory=list)
    comments: list[Comment] = Field(default_factory=list)
    sentiment: CommentSentiment = CommentSentiment.NEUTRAL
    priority: int = 0  # 0=low, 1=medium, 2=high

    @property
    def count(self) -> int:
        return len(self.comments)


class AnalyticsInterpreter:
    """Interprets analytics data and generates insights."""

    def interpret(self, report: AnalyticsReport) -> AnalyticsReport:
        """Interpret analytics and add insights/recommendations."""
        # Analyze metrics
        for metric in report.metrics:
            if metric.metric_type == MetricType.ENGAGEMENT_RATE and metric.value < 0.05:
                report.insights.append("Engagement rate below 5% — content may need stronger hook")
                report.recommendations.append("Test different opening hooks for higher retention")

            if metric.metric_type == MetricType.WATCH_TIME and metric.change_pct < -20:
                report.insights.append(f"Watch time dropped {abs(metric.change_pct):.0f}%")
                report.recommendations.append("Review pacing — episodes may be too long")

            if metric.metric_type == MetricType.COMMENTS and metric.value > 100:
                report.insights.append(
                    f"High comment volume ({metric.value:.0f}) — strong engagement"
                )
                report.recommendations.append(
                    "Consider responding to top comments for community building"
                )

        # Generate action items
        if report.top_clusters:
            top_cluster = report.top_clusters[0]
            report.action_items.append(
                f"Address top feedback cluster: {top_cluster[0]} ({top_cluster[1]} mentions)"
            )

        return report


class CommentAnalyzer:
    """Analyzes comments with clustering and sentiment."""

    CLUSTER_KEYWORDS = {
        "visual_quality": ["animation", "visual", "graphics", "art", "style", "looks"],
        "story": ["story", "plot", "narrative", "writing", "script", "storytelling"],
        "comedy": ["funny", "hilarious", "laugh", "joke", "comedy", "humor"],
        "characters": ["character", "hamza", "ragab", "abu_salah", "hossam", "cast"],
        "audio": ["audio", "music", "sound", "voice", "tts", "narration"],
        "platform": ["youtube", "tiktok", "episode", "series", "part"],
        "suggestions": ["suggest", "idea", "should", "want", "need", "please"],
        "technical": ["fps", "quality", "resolution", "lag", "bug", "issue"],
    }

    def analyze_comments(self, comments: list[Comment]) -> list[ClusteredComment]:
        """Analyze and cluster comments."""
        clustered = []
        for comment in comments:
            cluster = self._assign_cluster(comment.text)
            sentiment = self._analyze_sentiment(comment.text)
            keywords = self._extract_keywords(comment.text)
            confidence = self._calc_confidence(comment.text, cluster)

            clustered.append(
                ClusteredComment(
                    comment=comment,
                    cluster=cluster,
                    sentiment=sentiment,
                    confidence=confidence,
                    keywords=keywords,
                )
            )
        return clustered

    def get_clusters(self, clustered: list[ClusteredComment]) -> list[CommentCluster]:
        """Group clustered comments into clusters."""
        cluster_map: dict[str, CommentCluster] = {}
        for cc in clustered:
            if cc.cluster not in cluster_map:
                cluster_map[cc.cluster] = CommentCluster(
                    cluster_id=cc.cluster,
                    name=cc.cluster.replace("_", " ").title(),
                )
            cluster_map[cc.cluster].comments.append(cc.comment)

        clusters = list(cluster_map.values())
        clusters.sort(key=lambda c: c.count, reverse=True)

        for i, cluster in enumerate(clusters):
            cluster.priority = 2 if cluster.count >= 10 else 1 if cluster.count >= 5 else 0

        return clusters

    def _assign_cluster(self, text: str) -> str:
        text_lower = text.lower()
        best_cluster = "general"
        best_score = 0

        for cluster_name, keywords in self.CLUSTER_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > best_score:
                best_score = score
                best_cluster = cluster_name

        return best_cluster

    def _analyze_sentiment(self, text: str) -> CommentSentiment:
        text_lower = text.lower()
        positive_words = ["love", "great", "amazing", "funny", "best", "awesome", "excellent"]
        negative_words = ["bad", "hate", "worst", "boring", "terrible", "awful", "ugly"]
        suggestion_words = ["should", "suggest", "idea", "want", "need", "please"]
        question_words = ["?", "how", "why", "when", "what", "where"]

        pos = sum(1 for w in positive_words if w in text_lower)
        neg = sum(1 for w in negative_words if w in text_lower)
        sug = sum(1 for w in suggestion_words if w in text_lower)
        que = sum(1 for w in question_words if w in text_lower)

        scores = {
            CommentSentiment.POSITIVE: pos,
            CommentSentiment.NEGATIVE: neg,
            CommentSentiment.SUGGESTION: sug,
            CommentSentiment.QUESTION: que,
        }

        best = max(scores, key=scores.get)
        if scores[best] == 0:
            return CommentSentiment.NEUTRAL
        return best

    def _extract_keywords(self, text: str) -> list[str]:
        words = text.lower().split()
        stopwords = {
            "the",
            "a",
            "an",
            "is",
            "are",
            "was",
            "were",
            "i",
            "you",
            "he",
            "she",
            "it",
            "we",
            "they",
        }
        return [w for w in words if w not in stopwords and len(w) > 2][:5]

    def _calc_confidence(self, text: str, cluster: str) -> float:
        if cluster == "general":
            return 0.3
        keywords = self.CLUSTER_KEYWORDS.get(cluster, [])
        matches = sum(1 for kw in keywords if kw in text.lower())
        return min(1.0, matches / max(len(keywords), 1) * 2)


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
