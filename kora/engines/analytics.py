"""Analytics feedback loop — LLM interpretation, comment clustering.

Plan Sections 11.1, 11.2, 11.3: Analytics interpreter, comment analyzer,
performance feedback loop.
"""

from __future__ import annotations

from enum import StrEnum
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
