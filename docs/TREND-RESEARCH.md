# Trend Research — Kora Studio v1.1.0+

**Last updated:** 2026-09-18
**Status:** Complete — Agent-Reach integration, 40 unit tests

---

## Overview

Kora Studio integrates [Agent-Reach](https://github.com/Panniantong/Agent-Reach) for automated trend research across 6 platforms: Twitter/X, Reddit, YouTube, GitHub, Bilibili, XiaoHongShu.

Trend research is the **first stage** of the content pipeline — it informs script generation with real, current data.

## Architecture

```
Query → Agent-Reach CLI → TrendSearchResult → TrendsEngine → EpisodeBrief → Script Generation
                                ↓
                        6 platforms:
                        - Twitter/X (public tweets)
                        - Reddit (posts + comments)
                        - YouTube (video metadata + transcripts)
                        - GitHub (repos + issues)
                        - Bilibili (Chinese video)
                        - XiaoHongShu (Chinese social)
```

### Provider: `kora/providers/agent_reach.py`

- Wraps `agent-reach` CLI via `subprocess`
- No Python dependency installed in Kora venv
- MIT license (no AGPL contamination)
- Supports: search, YouTube transcripts, Reddit posts, doctor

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
kora trends search "VAR controversy" -p twitter -p youtube

# Analyze trends + generate episode briefs
kora trends analyze "كرة القدم" -o projects/.kora/trends

# Generate a brief from a specific topic
kora trends brief " محمد صلاح يخسر كأس العالم" -a "The fans went crazy"

# Check Agent-Reach status
kora trends doctor
```

## Installation

### 1. Install Agent-Reach

```bash
# Option A: pipx (recommended)
pipx install https://github.com/Panniantong/agent-reach/archive/main.zip

# Option B: venv
python -m venv ~/.agent-reach-venv
source ~/.agent-reach-venv/bin/activate
pip install https://github.com/Panniantong/agent-reach/archive/main.zip
agent-reach install --env=auto
```

### 2. Verify Installation

```bash
agent-reach --version
agent-reach doctor
```

### 3. Kora Integration

No additional steps — Kora's `AgentReachProvider` auto-detects `agent-reach` in PATH.

## Usage

### Search Trends

```python
from kora.providers.agent_reach import AgentReachProvider

provider = AgentReachProvider()
result = provider.search("كرة القدم", platforms=["twitter", "youtube"])
for r in result.results:
    print(f"[{r.platform}] {r.title}")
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
| No Instagram/TikTok native search | Can't search directly | Use YouTube/Twitter as proxy |
| Arabic content varies | Some platforms have less Arabic | Use multiple platforms |

## Files

| File | Description |
|------|-------------|
| `kora/providers/agent_reach.py` | Agent-Reach CLI wrapper (provider) |
| `kora/engines/trends.py` | Trend analysis engine |
| `kora/cli.py` (trends group) | CLI commands: search, analyze, brief, doctor |
| `tests/unit/test_agent_reach.py` | 21 unit tests (mocked subprocess) |
| `tests/unit/test_trends.py` | 19 unit tests (mocked provider) |
| `docs/TREND-RESEARCH.md` | This file |
| `docs/ADR-014-trend-research-provider.md` | Decision record |
