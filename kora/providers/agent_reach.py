"""Agent-Reach provider — multi-platform trend research via CLI wrapper.

Wraps the `agent-reach` CLI tool (https://github.com/Panniantong/Agent-Reach)
to search trends across 15+ platforms — zero API fees, public content only.

Supported platforms:
- YouTube (video metadata, transcripts)
- TikTok (videos, users, hashtags)
- Pinterest (pins, boards, users)
- Quora (questions, answers, users)
- Twitter/X (public tweets)
- Reddit (subreddit posts)
- GitHub (repos, issues, PRs)
- RSS/Atom feeds
- Web pages (via Jina Reader)
- V2EX (Chinese tech forum)
- Lowyat.NET (Malaysia forum)

Agent-Reach is installed as a standalone CLI (pip install agent-reach),
not as a Python dependency, to avoid license contamination and
dependency conflicts with Kora Studio's venv.

Reference: docs/TREND-RESEARCH.md, docs/ADR-014-trend-research-provider.md
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from kora.providers.base import BaseProvider, ProviderHealth


@dataclass
class TrendResult:
    """A single trend search result."""

    platform: str
    title: str
    url: str = ""
    snippet: str = ""
    engagement: str = ""
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class TrendSearchResult:
    """Aggregated trend search results across platforms."""

    query: str
    platforms: list[str]
    results: list[TrendResult] = field(default_factory=list)
    timestamp: str = ""
    duration_ms: float = 0.0

    @property
    def total_results(self) -> int:
        return len(self.results)

    @property
    def platforms_searched(self) -> list[str]:
        return list({r.platform for r in self.results})


class AgentReachProvider(BaseProvider):
    """Agent-Reach multi-platform trend research provider.

    Uses subprocess to call the `agent-reach` CLI, keeping Kora Studio's
    Python environment clean. Requires `agent-reach` to be installed
    globally or in PATH.

    Supported platforms:
    - YouTube (video metadata, transcripts, search)
    - TikTok (videos, users, hashtags — via yt-dlp)
    - Pinterest (pins, boards — via yt-dlp)
    - Quora (questions, answers — via BeautifulSoup)
    - Twitter/X (public tweets, search)
    - Reddit (subreddit posts, comments)
    - GitHub (repos, issues, PRs)
    - RSS/Atom feeds
    - Web pages (via Jina Reader)
    """

    def __init__(
        self,
        agent_reach_path: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._timeout = timeout
        self._agent_reach_path = agent_reach_path or self._find_binary()

    @property
    def name(self) -> str:
        return "Agent-Reach"

    @staticmethod
    def _find_binary() -> str:
        """Locate agent-reach binary in PATH."""
        found = shutil.which("agent-reach")
        if found:
            return found
        # Try common locations
        for candidate in [
            Path.home() / ".local" / "bin" / "agent-reach",
            Path.home() / ".agent-reach-venv" / "Scripts" / "agent-reach.exe",
            Path.home() / ".agent-reach-venv" / "bin" / "agent-reach",
        ]:
            if candidate.exists():
                return str(candidate)
        return "agent-reach"

    def health_check(self) -> ProviderHealth:
        """Check if agent-reach CLI is available."""
        start = time.monotonic()
        try:
            result = subprocess.run(
                [self._agent_reach_path, "--version"],
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            latency = (time.monotonic() - start) * 1000
            if result.returncode == 0:
                version = result.stdout.strip() or "unknown"
                return ProviderHealth(
                    available=True,
                    detail=f"agent-reach {version}",
                    latency_ms=latency,
                )
            return ProviderHealth(
                available=False,
                detail=f"exit code {result.returncode}: {result.stderr[:200]}",
            )
        except FileNotFoundError:
            return ProviderHealth(
                available=False,
                detail="agent-reach not found in PATH",
            )
        except subprocess.TimeoutExpired:
            return ProviderHealth(available=False, detail="Timed out")
        except Exception as e:
            return ProviderHealth(available=False, detail=str(e))

    def is_available(self) -> bool:
        return self.health_check().available

    def search(
        self,
        query: str,
        platforms: list[str] | None = None,
        max_results: int = 10,
    ) -> TrendSearchResult:
        """Search trends across platforms using agent-reach CLI.

        Args:
            query: Search query (Arabic or English).
            platforms: List of platforms to search. None = all available.
            max_results: Max results per platform.

        Returns:
            TrendSearchResult with results from each platform.
        """
        if platforms is None:
            platforms = ["youtube", "tiktok", "pinterest", "quora"]

        all_results: list[TrendResult] = []
        start = time.monotonic()

        for platform in platforms:
            platform_results = self._search_platform(platform, query, max_results)
            all_results.extend(platform_results)

        duration = (time.monotonic() - start) * 1000

        return TrendSearchResult(
            query=query,
            platforms=platforms,
            results=all_results,
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            duration_ms=duration,
        )

    def _search_platform(
        self,
        platform: str,
        query: str,
        max_results: int,
    ) -> list[TrendResult]:
        """Search a single platform via agent-reach CLI."""
        try:
            cmd = [
                self._agent_reach_path,
                platform,
                "search",
                query,
                "--json",
                "--limit",
                str(max_results),
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            if result.returncode != 0:
                return [
                    TrendResult(
                        platform=platform,
                        title=f"Error: {result.stderr[:100]}",
                        snippet=result.stderr[:200],
                    )
                ]
            return self._parse_results(platform, result.stdout)
        except subprocess.TimeoutExpired:
            return [
                TrendResult(
                    platform=platform,
                    title="Timeout",
                    snippet=f"Search timed out after {self._timeout}s",
                )
            ]
        except Exception as e:
            return [
                TrendResult(
                    platform=platform,
                    title="Error",
                    snippet=str(e)[:200],
                )
            ]

    def _parse_results(self, platform: str, raw_output: str) -> list[TrendResult]:
        """Parse JSON output from agent-reach into TrendResult list."""
        try:
            data = json.loads(raw_output)
        except json.JSONDecodeError:
            # If not JSON, treat as text
            return [
                TrendResult(
                    platform=platform,
                    title=raw_output[:100],
                    snippet=raw_output[:300],
                )
            ]

        results = []
        # Handle both list and dict formats
        items = data if isinstance(data, list) else data.get("results", [data])
        for item in items[:10]:
            if isinstance(item, dict):
                results.append(
                    TrendResult(
                        platform=platform,
                        title=item.get("title", item.get("text", ""))[:200],
                        url=item.get("url", item.get("link", "")),
                        snippet=item.get("snippet", item.get("description", ""))[:300],
                        engagement=item.get("engagement", ""),
                        metadata={
                            k: str(v)
                            for k, v in item.items()
                            if k
                            not in (
                                "title",
                                "text",
                                "url",
                                "link",
                                "snippet",
                                "description",
                                "engagement",
                            )
                        },
                    )
                )
        return results

    def get_youtube_transcript(self, video_url: str) -> str:
        """Get transcript/subtitles for a YouTube video.

        Args:
            video_url: YouTube video URL.

        Returns:
            Transcript text or error message.
        """
        try:
            cmd = [self._agent_reach_path, "youtube", "transcript", video_url]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout * 2,
            )
            if result.returncode == 0:
                return result.stdout
            return f"Error: {result.stderr[:200]}"
        except Exception as e:
            return f"Error: {e}"

    def get_reddit_posts(self, subreddit: str, query: str, limit: int = 10) -> list[TrendResult]:
        """Get posts from a specific subreddit."""
        try:
            cmd = [
                self._agent_reach_path,
                "reddit",
                "search",
                query,
                "--subreddit",
                subreddit,
                "--limit",
                str(limit),
                "--json",
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            if result.returncode == 0:
                return self._parse_results("reddit", result.stdout)
            return [
                TrendResult(
                    platform="reddit",
                    title=f"Error searching r/{subreddit}",
                    snippet=result.stderr[:200],
                )
            ]
        except Exception as e:
            return [TrendResult(platform="reddit", title="Error", snippet=str(e)[:200])]

    def get_tiktok_videos(self, query: str, limit: int = 10) -> list[TrendResult]:
        """Search TikTok videos by query (via yt-dlp, no login required).

        Args:
            query: Search query (e.g., "Egyptian football comedy").
            limit: Max results.

        Returns:
            List of TikTok video results.
        """
        try:
            cmd = [
                self._agent_reach_path,
                "tiktok",
                "search",
                query,
                "--limit",
                str(limit),
                "--json",
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            if result.returncode == 0:
                return self._parse_results("tiktok", result.stdout)
            return [
                TrendResult(
                    platform="tiktok",
                    title=f"Error searching TikTok",
                    snippet=result.stderr[:200],
                )
            ]
        except Exception as e:
            return [TrendResult(platform="tiktok", title="Error", snippet=str(e)[:200])]

    def get_pinterest_pins(self, query: str, limit: int = 10) -> list[TrendResult]:
        """Search Pinterest pins by query (via yt-dlp, no login required).

        Args:
            query: Search query (e.g., "Egyptian comedy characters").
            limit: Max results.

        Returns:
            List of Pinterest pin results.
        """
        try:
            cmd = [
                self._agent_reach_path,
                "pinterest",
                "search",
                query,
                "--limit",
                str(limit),
                "--json",
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            if result.returncode == 0:
                return self._parse_results("pinterest", result.stdout)
            return [
                TrendResult(
                    platform="pinterest",
                    title=f"Error searching Pinterest",
                    snippet=result.stderr[:200],
                )
            ]
        except Exception as e:
            return [TrendResult(platform="pinterest", title="Error", snippet=str(e)[:200])]

    def get_quora_answers(self, query: str, limit: int = 10) -> list[TrendResult]:
        """Search Quora questions and answers (via BeautifulSoup, no login required).

        Args:
            query: Search query (e.g., "Egyptian football culture").
            limit: Max results.

        Returns:
            List of Quora question/answer results.
        """
        try:
            cmd = [
                self._agent_reach_path,
                "quora",
                "search",
                query,
                "--limit",
                str(limit),
                "--json",
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            if result.returncode == 0:
                return self._parse_results("quora", result.stdout)
            return [
                TrendResult(
                    platform="quora",
                    title=f"Error searching Quora",
                    snippet=result.stderr[:200],
                )
            ]
        except Exception as e:
            return [TrendResult(platform="quora", title="Error", snippet=str(e)[:200])]

    def doctor(self) -> str:
        """Run agent-reach doctor to check channel status."""
        try:
            cmd = [self._agent_reach_path, "doctor"]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            return result.stdout or result.stderr
        except Exception as e:
            return f"Error running doctor: {e}"
