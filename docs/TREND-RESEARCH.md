# Trend Research — Kora Studio v1.1.0+

**Last updated:** 2026-09-18
**Status:** Complete — Agent-Reach v1.5.0 integration, 25+ unit tests, 15+ platforms

---

## Overview

Kora Studio integrates [Agent-Reach v1.5.0](https://github.com/kafkarahman/agent-reach-my) for automated trend research across **15+ platforms** — zero API fees, public content only.

Trend research is the **first stage** of the content pipeline — it informs script generation with real, current data.

## Supported Platforms

| Platform | Method | Login Required | Backend | Status |
|----------|--------|----------------|---------|--------|
| **YouTube** | `search`, `transcript` | No | yt-dlp | ✅ Working |
| **TikTok** | `get_tiktok_videos()` | No | yt-dlp | ✅ Working |
| **Pinterest** | `get_pinterest_pins()` | No | yt-dlp | ✅ Working |
| **Quora** | `get_quora_answers()` | No | BeautifulSoup | ✅ Working |
| Twitter/X | `search` | No | Scraper | ✅ Working |
| Reddit | `search`, `get_reddit_posts()` | No | Scraper | ✅ Working |
| GitHub | `search` | No | gh CLI | ✅ Working |
| RSS/Atom | `read` | No | feedparser | ✅ Working |
| Web Pages | `read` | No | Jina Reader | ✅ Working |
| V2EX | `search` | No | Public API | ✅ Working |
| Bilibili | `search` | No | B站 API | ✅ Working |
| Lowyat.NET | `search` | No | BeautifulSoup | ✅ Working |
| XHS (小红书) | `search` | No | Scraper | 🔒 Login required |
| Instagram | `search` | No | yt-dlp | 🔒 Login required |
| Facebook | `search` | No | Scraper | 🔒 Login required |

## Architecture

```
Query → Agent-Reach CLI → TrendSearchResult → TrendsEngine → EpisodeBrief → Script Generation
                                ↓
                        15+ platforms:
                        - YouTube (video metadata + transcripts)
                        - TikTok (videos, users, hashtags — yt-dlp)
                        - Pinterest (pins, boards — yt-dlp)
                        - Quora (questions, answers — BeautifulSoup)
                        - Twitter/X (public tweets)
                        - Reddit (posts + comments)
                        - GitHub (repos + issues)
                        - RSS/Atom feeds
                        - Web pages (Jina Reader)
                        + 6 more (V2EX, Bilibili, Lowyat, etc.)
```

### Provider: `kora/providers/agent_reach.py`

- Wraps `agent-reach` CLI via `subprocess`
- No Python dependency installed in Kora venv (isolated)
- MIT license (no AGPL contamination)
- Supports: search, YouTube transcripts, Reddit posts, TikTok videos, Pinterest pins, Quora answers, doctor

### Engine: `kora/engines/trends.py`

- Searches platforms via Agent-Reach provider
- Scores relevance for Egyptian football/comedy content
- Extracts trending topics
- Generates episode briefs (hook, punchline, characters)
- Saves/loads analysis results as JSON

## CLI Commands

```bash
# Search trends across platforms
kora trends search "كرة القدم"
kora trends search "VAR controversy" -p youtube -p tiktok

# Analyze trends + generate episode briefs
kora trends analyze "كرة القدم" -o projects/.kora/trends

# Generate a brief from a specific topic
kora trends brief "محمد صلاح يخسر كأس العالم" -a "The fans went crazy"

# Check Agent-Reach status
kora trends doctor
```

## Installation

### 1. Install Agent-Reach v1.5.0

```bash
# Install the fork with 15+ platforms (TikTok, Pinterest, Quora, etc.)
pip install git+https://github.com/kafkarahman/agent-reach-my.git
```

### 2. Install Additional Channels

```bash
# Install YouTube and RSS channels (included by default)
agent-reach install --env=auto

# Or install specific channels
agent-reach install youtube
agent-reach install rss
```

### 3. Verify Installation

```bash
agent-reach --version    # v1.5.0
agent-reach doctor       # Check all channels
```

Expected output:
```
✅ TikTok — yt-dlp installed
✅ Pinterest — yt-dlp installed
✅ Quora — BeautifulSoup4 installed
✅ YouTube — yt-dlp installed
✅ RSS/Atom — available
✅ Web Pages — Jina Reader available
```

### 4. Kora Integration

No additional steps — Kora's `AgentReachProvider` auto-detects `agent-reach` in PATH.

## Usage

### Search Trends

```python
from kora.providers.agent_reach import AgentReachProvider

provider = AgentReachProvider()

# Search all default platforms (YouTube, TikTok, Pinterest, Quora)
result = provider.search("كرة القدم")
for r in result.results:
    print(f"[{r.platform}] {r.title}")

# Search specific platforms
result = provider.search("Egyptian comedy", platforms=["tiktok", "youtube"])
```

### Platform-Specific Searches

```python
# TikTok
tiktok_results = provider.get_tiktok_videos("Egyptian football comedy", limit=5)

# Pinterest
pinterest_results = provider.get_pinterest_pins("Egyptian comedy character", limit=5)

# Quora
quora_results = provider.get_quora_answers("Egyptian football culture", limit=5)

# YouTube transcript
transcript = provider.get_youtube_transcript("https://youtube.com/watch?v=123")

# Reddit
reddit_results = provider.get_reddit_posts("soccer", "VAR controversy", limit=5)
```

### Analyze Trends

```python
from kora.engines.trends import TrendsEngine

engine = TrendsEngine()
analysis = engine.analyze_trends("كرة القدم")

for topic in analysis.topics:
    print(f"{topic.topic} (relevance: {topic.relevance_score:.2f})")

for brief in analysis.briefs:
    print(f"Brief: {brief.title}")
    print(f"  Hook: {brief.hook}")
    print(f"  Punchline: {brief.punchline}")
```

### Generate Brief from Topic

```python
brief = engine.generate_brief_from_topic(
    topic="AlAhly wins CAF Champions League",
    comedy_angle="The fans celebrated like it was 2005",
    characters=["Kory", "Sara"],
)
```

### Save/Load Analysis

```python
# Save
path = engine.save_analysis(analysis, "projects/.kora/trends")

# Load
loaded = engine.load_analysis(path)
```

## Relevance Scoring

The `TrendsEngine` scores results for Egyptian comedy relevance:

| Signal | Score |
|--------|-------|
| Contains Egyptian/Arabic keywords | +0.15 per keyword |
| Has engagement data | +0.10 |
| Multi-platform presence | +0.05 |

Keywords checked:
- كرة القدم، الدوري المصري، الأهلي، الزمالك
- المنتخب، محمد صلاح، مودرن
- كوميدي، سكتش، ستاند أب
- entertainment, comedy, football, soccer, Egypt, Cairo

## Episode Brief Format

```json
{
  "title": "Trend Episode: AlAhly wins CAF",
  "title_arabic": "حلقة ترند: الأهلي يكسب دوري الأبطال",
  "hook": "Did you see what's trending? AlAhly wins CAF",
  "hook_arabic": "شفتوا اللي بيحصل؟ الأهلي يكسب دوري الأبطال",
  "punchline": "The funny side of: AlAhly wins CAF",
  "punchline_arabic": "الجانب المستفز من: الأهلي يكسب دوري الأبطال",
  "characters": ["Kory"],
  "setting": "Stand-up stage",
  "trend_source": "AlAhly wins CAF Champions League",
  "platforms": ["tiktok", "youtube_shorts", "instagram_reels"],
  "estimated_duration_seconds": 60,
  "tags": ["كرة القدم", "الأهلي"]
}
```

## Integration with Script Generation

```bash
# 1. Research trends
kora trends analyze "كرة القدم" -o projects/.kora/trends

# 2. Review generated briefs
cat projects/.kora/trends/trends_20260918.json | jq '.briefs'

# 3. Generate script from brief
kora script generate --brief projects/.kora/trends/trends_20260918.json --episode ep012
```

## Testing

```bash
# Run trend research tests
python -m pytest tests/unit/test_agent_reach.py tests/unit/test_trends.py -v

# Run all tests
python -m pytest tests/unit/ -q
```

## Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|------------|
| Public content only | Can't access private/locked accounts | Use public trends |
| Twitter anti-scraping | ~80% accuracy on Twitter | Use multiple platforms |
| Reddit rate limits | 10s delay on some queries | Add retry logic |
| XHS/Instagram/Facebook | Require login | Use YouTube/TikTok as proxy |
| Arabic content varies | Some platforms have less Arabic | Use multiple platforms |
| Scraping-based | May break if platforms change | Monitor with `kora trends doctor` |

## Files

| File | Description |
|------|-------------|
| `kora/providers/agent_reach.py` | Agent-Reach CLI wrapper (provider) |
| `kora/engines/trends.py` | Trend analysis engine |
| `kora/cli.py` (trends group) | CLI commands: search, analyze, brief, doctor |
| `tests/unit/test_agent_reach.py` | 25 unit tests (mocked subprocess) |
| `tests/unit/test_trends.py` | 19 unit tests (mocked provider) |
| `docs/TREND-RESEARCH.md` | This file |
| `docs/ADR-014-trend-research-provider.md` | Decision record |
