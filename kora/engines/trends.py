"""Trends engine — trend research and analysis for episode generation.

Analyzes trending topics across platforms to generate informed episode briefs.
Uses Agent-Reach provider for multi-platform search.

Reference: docs/TREND-RESEARCH.md, docs/ADR-014-trend-research-provider.md
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from pydantic import BaseModel, Field

from kora.providers.agent_reach import (
    AgentReachProvider,
    TrendResult,
    TrendSearchResult,
)


class TrendTopic(BaseModel):
    """A trending topic identified from research."""

    topic: str
    platforms: list[str] = Field(default_factory=list)
    relevance_score: float = 0.0  # 0.0-1.0
    angle: str = ""  # Suggested comedy angle
    evidence: list[str] = Field(default_factory=list)  # Supporting data points
    keywords: list[str] = Field(default_factory=list)


class EpisodeBrief(BaseModel):
    """Episode brief generated from trend analysis."""

    title: str
    title_arabic: str = ""
    hook: str  # Opening hook (first 3 seconds)
    hook_arabic: str = ""
    punchline: str  # Main comedy payoff
    punchline_arabic: str = ""
    characters: list[str] = Field(default_factory=list)
    setting: str = ""
    trend_source: str = ""  # Which trend inspired this
    platforms: list[str] = Field(default_factory=list)  # Target platforms
    estimated_duration_seconds: int = 60
    tags: list[str] = Field(default_factory=list)


class TrendAnalysisResult(BaseModel):
    """Result of trend analysis."""

    query: str
    topics: list[TrendTopic] = Field(default_factory=list)
    briefs: list[EpisodeBrief] = Field(default_factory=list)
    raw_results: int = 0
    analysis_duration_ms: float = 0.0
    platforms_searched: list[str] = Field(default_factory=list)


class TrendsEngine:
    """Trend research engine — searches platforms and generates episode briefs.

    Data flow: query → search → analyze → rank → generate briefs
    """

    # Egyptian football/comedy keywords for relevance scoring
    EGYPTIAN_KEYWORDS = [
        "كرة القدم",
        "الدوري المصري",
        "الأهلي",
        "الزمالك",
        "المنتخب",
        "محمد صلاح",
        "مودرن",
        "كوميدي",
        "سكتش",
        "ستاند أب",
        "entertainment",
        "comedy",
        "football",
        "soccer",
        "Egypt",
        "Cairo",
    ]

    def __init__(
        self,
        provider: AgentReachProvider | None = None,
        max_results_per_platform: int = 10,
    ) -> None:
        self._provider = provider or AgentReachProvider()
        self._max_results = max_results_per_platform

    def search_trends(
        self,
        query: str,
        platforms: list[str] | None = None,
    ) -> TrendSearchResult:
        """Search for trends across platforms.

        Args:
            query: Search query (Arabic or English).
            platforms: Platforms to search. None = twitter, reddit, youtube.

        Returns:
            TrendSearchResult with raw results.
        """
        return self._provider.search(
            query=query,
            platforms=platforms or ["twitter", "reddit", "youtube"],
            max_results=self._max_results,
        )

    def analyze_trends(
        self,
        query: str,
        platforms: list[str] | None = None,
    ) -> TrendAnalysisResult:
        """Search and analyze trends, ranking by relevance.

        Args:
            query: Search query.
            platforms: Platforms to search.

        Returns:
            TrendAnalysisResult with ranked topics and suggested briefs.
        """
        start = time.monotonic()

        # Search platforms
        search_result = self.search_trends(query, platforms)

        # Analyze results
        topics = self._extract_topics(search_result)
        briefs = self._generate_briefs(topics, query)

        duration = (time.monotonic() - start) * 1000

        return TrendAnalysisResult(
            query=query,
            topics=topics,
            briefs=briefs,
            raw_results=search_result.total_results,
            analysis_duration_ms=duration,
            platforms_searched=search_result.platforms_searched,
        )

    def _extract_topics(self, search_result: TrendSearchResult) -> list[TrendTopic]:
        """Extract trending topics from raw search results."""
        topics: list[TrendTopic] = []

        # Group results by similar content
        seen_titles: set[str] = set()
        for result in search_result.results:
            title_key = result.title[:50].lower().strip()
            if title_key in seen_titles:
                continue
            seen_titles.add(title_key)

            # Calculate relevance score
            relevance = self._score_relevance(result)

            topics.append(
                TrendTopic(
                    topic=result.title,
                    platforms=[result.platform],
                    relevance_score=relevance,
                    evidence=[result.snippet] if result.snippet else [],
                    keywords=self._extract_keywords(result),
                )
            )

        # Sort by relevance
        topics.sort(key=lambda t: t.relevance_score, reverse=True)
        return topics[:10]

    def _score_relevance(self, result: TrendResult) -> float:
        """Score a result's relevance for Egyptian comedy content."""
        score = 0.0
        text = f"{result.title} {result.snippet}".lower()

        # Check for Egyptian/Arabic keywords
        for keyword in self.EGYPTIAN_KEYWORDS:
            if keyword.lower() in text:
                score += 0.15

        # Boost for engagement signals
        if result.engagement:
            score += 0.1

        # Boost for multi-platform presence
        if len(result.metadata) > 2:
            score += 0.05

        return min(score, 1.0)

    def _extract_keywords(self, result: TrendResult) -> list[str]:
        """Extract relevant keywords from a result."""
        keywords = []
        text = f"{result.title} {result.snippet}"
        for keyword in self.EGYPTIAN_KEYWORDS:
            if keyword.lower() in text.lower():
                keywords.append(keyword)
        return keywords

    def _generate_briefs(self, topics: list[TrendTopic], query: str) -> list[EpisodeBrief]:
        """Generate episode briefs from analyzed topics."""
        briefs = []
        for i, topic in enumerate(topics[:3]):  # Top 3 topics
            briefs.append(
                EpisodeBrief(
                    title=f"Trend Episode: {topic.topic[:50]}",
                    title_arabic=f"حلقة ترند: {topic.topic[:50]}",
                    hook=f"Did you see what's trending? {topic.topic[:80]}",
                    hook_arabic=f"شفتوا اللي بيحصل؟ {topic.topic[:80]}",
                    punchline=f"Let me tell you the funny side of: {topic.topic[:80]}",
                    punchline_arabic=f"خليني أقولكم الجانب المستفز من: {topic.topic[:80]}",
                    characters=["Kory"],
                    setting="Stand-up stage",
                    trend_source=topic.topic,
                    platforms=["tiktok", "youtube_shorts", "instagram_reels"],
                    estimated_duration_seconds=60,
                    tags=topic.keywords + [query],
                )
            )
        return briefs

    def generate_brief_from_topic(
        self,
        topic: str,
        comedy_angle: str = "",
        characters: list[str] | None = None,
    ) -> EpisodeBrief:
        """Manually generate an episode brief from a topic.

        Args:
            topic: The trending topic or news item.
            comedy_angle: How to approach it comedically.
            characters: List of character names.

        Returns:
            EpisodeBrief ready for script generation.
        """
        return EpisodeBrief(
            title=f"Comedy: {topic[:50]}",
            title_arabic=f"كوميدي: {topic[:50]}",
            hook=f"Have you heard about {topic[:60]}?",
            hook_arabic=f"سمعتوا عن {topic[:60]}؟",
            punchline=comedy_angle or f"The absurdity of {topic[:60]}",
            punchline_arabic=comedy_angle or f"الغرابة في {topic[:60]}",
            characters=characters or ["Kory"],
            setting="Stand-up stage",
            trend_source=topic,
            platforms=["tiktok", "youtube_shorts", "instagram_reels"],
            estimated_duration_seconds=60,
            tags=[topic[:30]],
        )

    def save_analysis(self, result: TrendAnalysisResult, output_dir: Path | str) -> Path:
        """Save trend analysis results to disk.

        Args:
            result: The analysis result.
            output_dir: Directory to save to.

        Returns:
            Path to saved file.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"trends_{timestamp}.json"
        filepath = output_dir / filename

        data = {
            "query": result.query,
            "topics": [t.model_dump() for t in result.topics],
            "briefs": [b.model_dump() for b in result.briefs],
            "raw_results": result.raw_results,
            "analysis_duration_ms": result.analysis_duration_ms,
            "platforms_searched": result.platforms_searched,
        }

        filepath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return filepath

    def load_analysis(self, filepath: Path | str) -> TrendAnalysisResult:
        """Load a previously saved analysis."""
        filepath = Path(filepath)
        data = json.loads(filepath.read_text())
        return TrendAnalysisResult(**data)
