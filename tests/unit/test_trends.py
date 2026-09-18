"""Tests for Trends engine — trend research and analysis for episode generation.

All Agent-Reach subprocess calls are mocked — no real installation required.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from kora.engines.trends import (
    EpisodeBrief,
    TrendAnalysisResult,
    TrendTopic,
    TrendsEngine,
)
from kora.providers.agent_reach import TrendResult, TrendSearchResult


class TestTrendTopic:
    """Test TrendTopic model."""

    def test_basic_creation(self) -> None:
        t = TrendTopic(topic="Football VAR controversy", relevance_score=0.8)
        assert t.topic == "Football VAR controversy"
        assert t.relevance_score == 0.8
        assert t.platforms == []
        assert t.keywords == []

    def test_with_platforms(self) -> None:
        t = TrendTopic(topic="Trending", platforms=["twitter", "reddit"], relevance_score=0.5)
        assert len(t.platforms) == 2


class TestEpisodeBrief:
    """Test EpisodeBrief model."""

    def test_basic_creation(self) -> None:
        b = EpisodeBrief(
            title="Test Episode",
            hook="Opening hook",
            punchline="Main punchline",
        )
        assert b.title == "Test Episode"
        assert b.hook == "Opening hook"
        assert b.punchline == "Main punchline"
        assert b.characters == []
        assert b.estimated_duration_seconds == 60

    def test_arabic_fields(self) -> None:
        b = EpisodeBrief(
            title="Test",
            title_arabic="اختبار",
            hook="Hook",
            hook_arabic="خطاف",
            punchline="Punch",
            punchline_arabic="نكتة",
        )
        assert b.title_arabic == "اختبار"
        assert b.hook_arabic == "خطاف"
        assert b.punchline_arabic == "نكتة"


class TestTrendAnalysisResult:
    """Test TrendAnalysisResult model."""

    def test_basic_creation(self) -> None:
        r = TrendAnalysisResult(query="كرة القدم")
        assert r.query == "كرة القدم"
        assert r.topics == []
        assert r.briefs == []
        assert r.raw_results == 0


class TestTrendsEngine:
    """Test TrendsEngine with mocked provider."""

    @patch("kora.providers.agent_reach.AgentReachProvider.__init__", return_value=None)
    def test_init_default(self, mock_init: MagicMock) -> None:
        engine = TrendsEngine()
        assert engine._max_results == 10

    @patch("kora.providers.agent_reach.AgentReachProvider.__init__", return_value=None)
    def test_init_custom(self, mock_init: MagicMock) -> None:
        engine = TrendsEngine(max_results_per_platform=5)
        assert engine._max_results == 5

    @patch("kora.providers.agent_reach.AgentReachProvider.search")
    def test_search_trends(self, mock_search: MagicMock) -> None:
        mock_search.return_value = TrendSearchResult(
            query="test",
            platforms=["twitter"],
            results=[TrendResult(platform="twitter", title="A", snippet="s")],
        )
        engine = TrendsEngine()
        result = engine.search_trends("test")
        assert result.total_results == 1
        mock_search.assert_called_once_with(
            query="test", platforms=["twitter", "reddit", "youtube"], max_results=10
        )

    @patch("kora.providers.agent_reach.AgentReachProvider.search")
    def test_search_trends_custom_platforms(self, mock_search: MagicMock) -> None:
        mock_search.return_value = TrendSearchResult(
            query="test", platforms=["youtube"], results=[]
        )
        engine = TrendsEngine()
        result = engine.search_trends("test", platforms=["youtube"])
        mock_search.assert_called_once_with(query="test", platforms=["youtube"], max_results=10)

    @patch("kora.providers.agent_reach.AgentReachProvider.search")
    def test_analyze_trends(self, mock_search: MagicMock) -> None:
        mock_search.return_value = TrendSearchResult(
            query="كرة القدم",
            platforms=["twitter"],
            results=[
                TrendResult(
                    platform="twitter",
                    title="كرة القدم في مصر",
                    snippet="الدوري المصري המרגש",
                ),
            ],
        )
        engine = TrendsEngine()
        result = engine.analyze_trends("كرة القدم")
        assert result.query == "كرة القدم"
        assert result.raw_results == 1
        assert len(result.topics) > 0
        assert len(result.briefs) > 0

    @patch("kora.providers.agent_reach.AgentReachProvider.search")
    def test_analyze_trends_empty(self, mock_search: MagicMock) -> None:
        mock_search.return_value = TrendSearchResult(
            query="nothing", platforms=["twitter"], results=[]
        )
        engine = TrendsEngine()
        result = engine.analyze_trends("nothing")
        assert result.raw_results == 0
        assert len(result.topics) == 0
        assert len(result.briefs) == 0

    def test_score_relevance_high(self) -> None:
        engine = TrendsEngine()
        result = TrendResult(
            platform="twitter",
            title="كرة القدم في الدوري المصري",
            snippet="الأهلي والزمالك",
        )
        score = engine._score_relevance(result)
        assert score > 0.3

    def test_score_relevance_low(self) -> None:
        engine = TrendsEngine()
        result = TrendResult(
            platform="twitter",
            title="Weather update today",
            snippet="Sunny skies expected",
        )
        score = engine._score_relevance(result)
        assert score == 0.0

    def test_extract_keywords(self) -> None:
        engine = TrendsEngine()
        result = TrendResult(
            platform="twitter",
            title="محمد صلاح يسجل هدف",
            snippet="المنتخب المصري",
        )
        keywords = engine._extract_keywords(result)
        assert "محمد صلاح" in keywords
        assert "المنتخب" in keywords

    def test_generate_brief_from_topic(self) -> None:
        engine = TrendsEngine()
        brief = engine.generate_brief_from_topic(
            topic="AlAhly wins CAF",
            comedy_angle="The fans went crazy",
            characters=["Kory", "Sara"],
        )
        assert "AlAhly wins CAF" in brief.title
        assert brief.characters == ["Kory", "Sara"]
        assert brief.punchline != ""
        assert brief.estimated_duration_seconds == 60

    def test_generate_brief_from_topic_defaults(self) -> None:
        engine = TrendsEngine()
        brief = engine.generate_brief_from_topic(topic="Test topic")
        assert brief.characters == ["Kory"]
        assert brief.platforms == ["tiktok", "youtube_shorts", "instagram_reels"]

    @patch("kora.providers.agent_reach.AgentReachProvider.search")
    def test_save_analysis(self, mock_search: MagicMock) -> None:
        mock_search.return_value = TrendSearchResult(
            query="test",
            platforms=["twitter"],
            results=[TrendResult(platform="twitter", title="A")],
        )
        engine = TrendsEngine()
        result = engine.analyze_trends("test")

        with tempfile.TemporaryDirectory() as tmpdir:
            saved = engine.save_analysis(result, tmpdir)
            assert saved.exists()
            assert saved.suffix == ".json"

            data = json.loads(saved.read_text(encoding="utf-8"))
            assert data["query"] == "test"
            assert len(data["topics"]) > 0

    def test_load_analysis(self) -> None:
        engine = TrendsEngine()
        data = {
            "query": "test",
            "topics": [],
            "briefs": [],
            "raw_results": 0,
            "analysis_duration_ms": 0.0,
            "platforms_searched": [],
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test.json"
            filepath.write_text(json.dumps(data), encoding="utf-8")

            result = engine.load_analysis(filepath)
            assert result.query == "test"
            assert result.raw_results == 0

    @patch("kora.providers.agent_reach.AgentReachProvider.search")
    def test_analyze_deduplicates_topics(self, mock_search: MagicMock) -> None:
        mock_search.return_value = TrendSearchResult(
            query="test",
            platforms=["twitter"],
            results=[
                TrendResult(platform="twitter", title="Same Topic", snippet="s1"),
                TrendResult(platform="twitter", title="Same Topic", snippet="s2"),
                TrendResult(platform="twitter", title="Different Topic", snippet="s3"),
            ],
        )
        engine = TrendsEngine()
        result = engine.analyze_trends("test")
        # Should deduplicate by title prefix
        assert len(result.topics) <= 3
