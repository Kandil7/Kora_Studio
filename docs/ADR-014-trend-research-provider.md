# ADR-014: Trend Research Provider Selection

**Status:** Accepted
**Date:** 2026-09-18
**Decision Makers:** Kora Studio Engineering

---

## Context

Kora Studio v1.1.0 has a complete content pipeline (script → TTS → video → QC → publish) but lacks **trend research** — the ability to automatically discover trending topics to inform episode generation.

Currently, episode topics are chosen manually. To automate content creation, the system needs to:
1. Search social media for trending topics in Egyptian football/comedy
2. Analyze relevance for Kora's content style
3. Generate episode briefs from trending data

---

## Decision

**Use Agent-Reach v1.5.0 (https://github.com/kafkarahman/agent-reach-my) as the trend research provider.**

Install as a standalone CLI tool; wrap via `subprocess` in Kora's provider layer.

---

## Options Considered

### Option 1: Agent-Reach v1.5.0 (Recommended)

| Factor | Assessment |
|--------|------------|
| Platform coverage | **15+ platforms** (YouTube, TikTok, Pinterest, Quora, Twitter, Reddit, GitHub, RSS, Web, V2EX, Bilibili, Lowyat, XHS, Instagram, Facebook) |
| License | MIT ✅ |
| Cost | $0 (scrapes public content, no API fees) |
| Arabic support | Partial — YouTube/TikTok/Quora have Arabic content |
| Setup | `pip install git+https://github.com/kafkarahman/agent-reach-my.git` |
| CLI available | Yes |
| Python API | Yes (via CLI subprocess) |

**Pros:**
- No API fees (saves ~$200/month vs official APIs)
- **15+ platforms** in one tool
- MIT license (no contamination)
- Built-in health check (`agent-reach doctor`)
- TikTok, Pinterest, Quora support (via yt-dlp + BeautifulSoup)

**Cons:**
- Scraping may break if platforms change HTML
- Some platforms (XHS, Instagram, Facebook) require login
- Twitter accuracy ~80% (anti-scraping)
- Requires system dependencies (Node.js, yt-dlp)

### Option 2: Custom Scraping

| Factor | Assessment |
|--------|------------|
| Platform coverage | Custom per platform |
| License | MIT (our code) |
| Cost | $0 |
| Maintenance | High — must update when platforms change |

**Pros:**
- Full control, no external dependency
- Can add Instagram/TikTok later

**Cons:**
- 100+ hours to build for 6 platforms
- Ongoing maintenance burden
- Anti-scraping measures change frequently

**Verdict:** Too much work for marginal gain. Agent-Reach already solves this.

### Option 3: Official APIs (Twitter API, YouTube Data API)

| Factor | Assessment |
|--------|------------|
| Platform coverage | 1 platform per API |
| License | N/A (API terms) |
| Cost | $100-200/month |
| Reliability | High |

**Pros:**
- Official, stable
- Rich data

**Cons:**
- Expensive ($100-200/month)
- Rate-limited
- Requires OAuth setup per platform

**Verdict:** Too expensive for a local-first project. Agent-Reach covers the same ground for $0.

### Option 4: Apify / Browse.ai (Hosted Scrapers)

| Factor | Assessment |
|--------|------------|
| Platform coverage | 100+ scrapers |
| License | Commercial |
| Cost | $49-99/month |

**Verdict:** Paid service, unnecessary when Agent-Reach is free.

---

## Rationale

Agent-Reach v1.5.0 was chosen because:

1. **Cost**: $0 vs $100-200/month for official APIs
2. **Scope**: 15+ platforms in one tool (including TikTok, Pinterest, Quora)
3. **License**: MIT — no contamination of Kora Studio's codebase
4. **Integration**: CLI-based, easy to wrap via subprocess
5. **Health monitoring**: Built-in `doctor` command for diagnostics
6. **No login required**: TikTok, Pinterest, Quora work without authentication

The subprocess approach (not Python import) was chosen to:
- Keep Kora's venv clean (no dependency conflicts)
- Avoid license contamination
- Allow Agent-Reach to run in its own venv
- Match the pattern used for Ollama (HTTP API, not Python import)

---

## Consequences

### Positive

- Trend research capability added with minimal code (2 files, 25+ tests)
- Zero ongoing cost
- No dependency conflicts
- Easy to replace if Agent-Reach becomes unmaintained
- MIT license compatible
- **TikTok, Pinterest, Quora** support for Egyptian comedy content discovery

### Negative

- External CLI dependency (must be installed separately)
- Scraping-based (may break if platforms change)
- Some platforms (XHS, Instagram, Facebook) require login
- Arabic content quality varies by platform

### Neutral

- Agent-Reach runs as subprocess (not in-process)
- 30-50ms overhead per CLI call (negligible)
- Results cached via `TrendAnalysisResult.save_analysis()`

---

## Implementation

### Files Added

| File | Purpose |
|------|---------|
| `kora/providers/agent_reach.py` | CLI wrapper (350+ lines) |
| `kora/engines/trends.py` | Analysis engine (290 lines) |
| `kora/cli.py` (trends group) | 4 CLI commands |
| `tests/unit/test_agent_reach.py` | 25 tests |
| `tests/unit/test_trends.py` | 19 tests |
| `docs/TREND-RESEARCH.md` | Integration guide |
| `docs/ADR-014-trend-research-provider.md` | This file |

### Test Results

```
1007 passed in 240s
+44 new tests since initial integration
```

---

## Follow-Up Actions

1. **Install Agent-Reach** (manual, user must run `pip install git+https://github.com/kafkarahman/agent-reach-my.git`)
2. **Test with Arabic queries** (manual verification)
3. **Add trend → script pipeline** (future: `kora script generate --from-trends`)
4. **Monitor scraping reliability** (weekly `kora trends doctor`)
