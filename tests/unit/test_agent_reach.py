"""Tests for Agent-Reach provider — trend research across platforms.

All subprocess calls are mocked — no real agent-reach installation required.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from kora.providers.agent_reach import (
    AgentReachProvider,
    TrendResult,
    TrendSearchResult,
)


class TestTrendResult:
    """Test TrendResult dataclass."""

    def test_basic_creation(self) -> None:
        r = TrendResult(platform="twitter", title="Test", url="https://x.com/test")
        assert r.platform == "twitter"
        assert r.title == "Test"
        assert r.url == "https://x.com/test"
        assert r.snippet == ""
        assert r.engagement == ""
        assert r.metadata == {}

    def test_with_metadata(self) -> None:
        r = TrendResult(
            platform="reddit",
            title="Post",
            metadata={"score": "123", "comments": "45"},
        )
        assert r.metadata["score"] == "123"
        assert r.metadata["comments"] == "45"


class TestTrendSearchResult:
    """Test TrendSearchResult dataclass."""

    def test_empty_result(self) -> None:
        r = TrendSearchResult(query="test", platforms=["twitter"])
        assert r.total_results == 0
        assert r.platforms_searched == []

    def test_with_results(self) -> None:
        results = [
            TrendResult(platform="twitter", title="A"),
            TrendResult(platform="twitter", title="B"),
            TrendResult(platform="reddit", title="C"),
        ]
        r = TrendSearchResult(query="test", platforms=["twitter", "reddit"], results=results)
        assert r.total_results == 3
        assert set(r.platforms_searched) == {"twitter", "reddit"}


class TestAgentReachProvider:
    """Test AgentReachProvider with mocked subprocess."""

    @patch("shutil.which")
    def test_find_binary_found(self, mock_which: MagicMock) -> None:
        mock_which.return_value = "/usr/bin/agent-reach"
        p = AgentReachProvider()
        assert p._agent_reach_path == "/usr/bin/agent-reach"

    @patch("shutil.which")
    def test_find_binary_not_found(self, mock_which: MagicMock) -> None:
        mock_which.return_value = None
        p = AgentReachProvider()
        assert p._agent_reach_path == "agent-reach"

    def test_name(self) -> None:
        p = AgentReachProvider()
        assert p.name == "Agent-Reach"

    @patch("subprocess.run")
    def test_health_check_success(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="agent-reach 1.5.0", stderr="")
        p = AgentReachProvider()
        h = p.health_check()
        assert h.available is True
        assert "1.5.0" in h.detail

    @patch("subprocess.run")
    def test_health_check_not_found(self, mock_run: MagicMock) -> None:
        mock_run.side_effect = FileNotFoundError("not found")
        p = AgentReachProvider()
        h = p.health_check()
        assert h.available is False
        assert "not found" in h.detail.lower()

    @patch("subprocess.run")
    def test_health_check_timeout(self, mock_run: MagicMock) -> None:
        import subprocess

        mock_run.side_effect = subprocess.TimeoutExpired(cmd="agent-reach", timeout=5)
        p = AgentReachProvider()
        h = p.health_check()
        assert h.available is False
        assert "timed out" in h.detail.lower()

    @patch("subprocess.run")
    def test_is_available(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="1.5.0", stderr="")
        p = AgentReachProvider()
        assert p.is_available() is True

    @patch("subprocess.run")
    def test_search_single_platform(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(
                [
                    {
                        "title": "Trending Topic",
                        "url": "https://x.com/test",
                        "snippet": "Test snippet",
                    }
                ]
            ),
            stderr="",
        )
        p = AgentReachProvider()
        result = p.search("كرة القدم", platforms=["twitter"], max_results=5)
        assert result.total_results == 1
        assert result.results[0].platform == "twitter"
        assert result.results[0].title == "Trending Topic"

    @patch("subprocess.run")
    def test_search_multiple_platforms(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([{"title": "Result 1", "snippet": "Snippet 1"}]),
            stderr="",
        )
        p = AgentReachProvider()
        result = p.search("test", platforms=["twitter", "reddit", "youtube"], max_results=5)
        assert result.total_results == 3
        assert set(result.platforms_searched) == {"twitter", "reddit", "youtube"}

    @patch("subprocess.run")
    def test_search_error_handling(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="Permission denied")
        p = AgentReachProvider()
        result = p.search("test", platforms=["twitter"], max_results=5)
        assert result.total_results == 1
        assert "Error" in result.results[0].title

    @patch("subprocess.run")
    def test_search_timeout(self, mock_run: MagicMock) -> None:
        import subprocess

        mock_run.side_effect = subprocess.TimeoutExpired(cmd="agent-reach", timeout=5)
        p = AgentReachProvider(timeout=1.0)
        result = p.search("test", platforms=["twitter"])
        assert result.total_results == 1
        assert "Timeout" in result.results[0].title

    @patch("subprocess.run")
    def test_parse_results_json_list(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(
                [
                    {"title": "A", "url": "http://a.com", "snippet": "s1"},
                    {"title": "B", "url": "http://b.com", "snippet": "s2"},
                ]
            ),
            stderr="",
        )
        p = AgentReachProvider()
        results = p._parse_results("twitter", mock_run.return_value.stdout)
        assert len(results) == 2
        assert results[0].title == "A"
        assert results[1].title == "B"

    @patch("subprocess.run")
    def test_parse_results_json_dict(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps({"results": [{"title": "X", "snippet": "s"}]}),
            stderr="",
        )
        p = AgentReachProvider()
        results = p._parse_results("reddit", mock_run.return_value.stdout)
        assert len(results) == 1
        assert results[0].title == "X"

    @patch("subprocess.run")
    def test_parse_results_plain_text(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="Just some text output", stderr="")
        p = AgentReachProvider()
        results = p._parse_results("youtube", mock_run.return_value.stdout)
        assert len(results) == 1
        assert results[0].title == "Just some text output"

    @patch("subprocess.run")
    def test_get_youtube_transcript(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="This is a transcript.", stderr="")
        p = AgentReachProvider()
        transcript = p.get_youtube_transcript("https://youtube.com/watch?v=123")
        assert transcript == "This is a transcript."

    @patch("subprocess.run")
    def test_get_reddit_posts(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([{"title": "Post 1", "snippet": "Content"}]),
            stderr="",
        )
        p = AgentReachProvider()
        results = p.get_reddit_posts("soccer", "VAR controversy", limit=5)
        assert len(results) == 1
        assert results[0].platform == "reddit"

    @patch("subprocess.run")
    def test_doctor(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="All channels OK", stderr="")
        p = AgentReachProvider()
        output = p.doctor()
        assert "All channels OK" in output

    @patch("subprocess.run")
    def test_get_tiktok_videos(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([{"title": "TikTok Video 1", "snippet": "Funny football"}]),
            stderr="",
        )
        p = AgentReachProvider()
        results = p.get_tiktok_videos("Egyptian football", limit=5)
        assert len(results) == 1
        assert results[0].platform == "tiktok"

    @patch("subprocess.run")
    def test_get_pinterest_pins(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([{"title": "Pinterest Pin 1", "snippet": "Comedy character"}]),
            stderr="",
        )
        p = AgentReachProvider()
        results = p.get_pinterest_pins("Egyptian comedy", limit=5)
        assert len(results) == 1
        assert results[0].platform == "pinterest"

    @patch("subprocess.run")
    def test_get_quora_answers(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([{"title": "Quora Question", "snippet": "Answer about football"}]),
            stderr="",
        )
        p = AgentReachProvider()
        results = p.get_quora_answers("Egyptian football culture", limit=5)
        assert len(results) == 1
        assert results[0].platform == "quora"

    @patch("subprocess.run")
    def test_search_includes_new_platforms(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([{"title": "Result", "snippet": "Content"}]),
            stderr="",
        )
        p = AgentReachProvider()
        result = p.search("test query")
        # Default platforms now include tiktok, pinterest, quora
        assert "tiktok" in result.platforms
        assert "pinterest" in result.platforms
        assert "quora" in result.platforms
