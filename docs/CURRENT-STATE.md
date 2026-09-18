# CURRENT-STATE.md — Kora Studio v1.1.0

**Last updated:** 2026-09-18
**Status:** Code-Complete, Golden Episode Validated (3/3 runs passed), NAMAA Voice Cloning Integrated, Trend Research Integrated, 1007 Tests Passing

---

## Summary

Kora Studio v1.1.0 is a **code-complete** local-first AI-assisted content production system for Egyptian football comedy. All engines, CLI commands, API endpoints, and contracts are implemented and tested. NAMAA-Egyptian-TTS voice cloning is integrated and wired to the Voice Bible. Trend research supports 15+ platforms via Agent-Reach v1.5.0.

| Metric | Value |
|--------|-------|
| Version | 1.1.0 |
| Total Tests | 1007 |
| Test Coverage | 90.21% |
| CLI Commands | 31+ |
| REST Endpoints | 15+ |
| WebSocket | Real-time dashboard updates |
| Engines | 14 (all real implementations) |
| Core Modules | 20+ |
| Documentation | 55+ files |
| Contracts/Schemas | 6 JSON schemas |
| Trend Platforms | 15+ (YouTube, TikTok, Pinterest, Quora, etc.) |

---

## What Is Complete

### Pipeline Components (all working)

| Component | Status | Evidence |
|-----------|--------|----------|
| Script Generation | DONE | `OllamaScriptEngine` → Ollama qwen3.5:9b |
| Comedy Review | DONE | LLM-based scoring with gate (≥7.0) |
| TTS (Arabic) — edge-tts | DONE | `EdgeTTSEngine` with SHA256 caching, retry with exponential backoff, Egyptian voices |
| TTS (Arabic) — NAMAA | DONE | `NamaaTTSEngine` with voice cloning via Chatterbox Multilingual (MIT, 535M params) |
| Voice Bible | DONE | `VoiceBible` maps character_id → voice reference WAV |
| Per-Scene TTS Routing | DONE | Assembler routes NAMAA (cloned) vs edge-tts (default) per scene |
| Timeline Engine | DONE | JSON-based, frame-accurate, multi-track |
| Timeline Compiler | DONE | FFmpeg filter graph builder with NVENC GPU support |
| QC (16 rules) | DONE | `QCEngine` with blocker/error/warning levels |
| Video Assembly | DONE | FFmpeg + NVENC GPU encoding |
| Subtitle Generation | DONE | ASS/SRT with Arabic RTL support |
| Publishing | DONE | Platform validation, metadata, export (5 platforms) |
| Analytics | DONE | Two-layer: SQLite persistence + feedback loop |
| Batch Processing | DONE | Multi-episode queue with retry, pause/resume |
| Character Consistency | DONE | Registry, profiles, prompt templates |
| Backup/DR | DONE | SQLite backup with verification |
| Configuration | DONE | `kora.json` via `KoraConfig` |
| Installation | DONE | `kora install` prerequisites check |
| Arabic UTF-8 | DONE | Golden string tests passing |
| Structured Logging | DONE | Console + file handlers, timing context manager |
| Web UI (FastAPI) | DONE | REST API + dashboard |
| WebSocket | DONE | Real-time dashboard updates |
| World Bible | DONE | 6 universes, 20+ clubs, 10+ tournaments |
| Brand System | DONE | Tokens, guidelines, governance |
| Trend Research | DONE | Agent-Reach v1.5.0 (15+ platforms, MIT, 25+ tests) |
| NAMAA Voice Cloning | DONE | Chatterbox TTS installed, lazy model loading |
| TikTok/Pinterest/Quora | DONE | Agent-Reach v1.5.0 fork support |

### Test Coverage by Module

| Module | Coverage | Status |
|--------|----------|--------|
| `engines/batch.py` | 100% | Complete |
| `engines/compiler.py` | 100% | Complete |
| `core/validator.py` | 100% | Complete |
| `core/logging.py` | 100% | Complete |
| `engines/timeline.py` | 100% | Complete |
| `core/state_machine.py` | 100% | Complete |
| `pipeline/assembler.py` | 99% | Near-complete |
| `engines/visual.py` | 99% | Near-complete |
| `providers/ollama.py` | 98% | Near-complete |
| `core/world_bible.py` | 97% | Near-complete |
| `providers/comfyui.py` | 97% | Near-complete |
| `core/providers.py` | 97% | Near-complete |
| `engines/tts.py` | 90% | Good (NAMAA paths require live chatterbox) |
| `core/backup.py` | 94% | Near-complete |
| `core/installer.py` | 94% | Near-complete |
| `engines/analytics.py` | 93% | Good |
| `engines/qc.py` | 93% | Good |
| `core/assets.py` | 92% | Good |
| `providers/namaa.py` | 64% | Provider init/health covered; live inference requires chatterbox |
| `apps/api/main.py` | 76% | Needs API integration tests |
| `cli.py` | 70% | Needs CLI integration tests |

---

## What Remains

### 1. NAMAA Live Integration Test

Chatterbox TTS is installed. Next steps:

- [ ] Place voice reference WAVs in `projects/.kora/voices/`
- [ ] Run golden episode with NAMAA voice cloning
- [ ] Verify cloned voice quality

### 2. ComfyUI Integration (Optional, Deferred)

The `ComfyUIVisualEngine` code is complete but requires ComfyUI to be installed. Deferred to a separate session per user decision.

- [ ] Install ComfyUI
- [ ] Install FLUX.1 FP8 model
- [ ] Install Wan 2.2 Ti2V 5B model
- [ ] Run visual generation test

**Documentation:** `docs/COMFYUI-INTEGRATION.md`

### 3. Publishing OAuth (v2.0)

The `PublishingEngine` handles export and metadata but not OAuth upload:

- [ ] YouTube OAuth integration
- [ ] TikTok OAuth integration
- [ ] Automated upload workflow

### 4. Real STT (Optional)

`PlaceholderSTTEngine` exists but no real Whisper integration:

- [ ] Whisper model integration
- [ ] Post-render audio verification
- [ ] Auto-subtitle generation from audio

---

## Architecture

### Provider Abstraction

All engines use abstract base classes:
- `BaseTTSEngine` → `EdgeTTSEngine` (real), `NamaaTTSEngine` (real), `PlaceholderTTSEngine` (test)
- `BaseVisualEngine` → `ComfyUIVisualEngine` (real), `PlaceholderVisualEngine` (test)
- `BaseSTTEngine` → `PlaceholderSTTEngine` (test only)
- `BaseProvider` → `OllamaProvider`, `ComfyUIProvider`, `NamaaTTSProvider`, `AgentReachProvider`, `UnoRouterProvider`

### Configuration

Single source of truth: `kora.json` via `KoraConfig.load()`

### State Machine

Episodes follow: `DRAFT → SCRIPTING → SCRIPT_APPROVED → AUDIO_READY → VISUALS_READY → RENDERING → QC → READY_TO_PUBLISH`

### Data Flow

```
Brief → Script Engine → Comedy Review → TTS Engine → Timeline Engine → Compiler → Video → QC → Publish
                                    ↓                    ↓
                              Voice Bible          Per-scene routing:
                            (character → WAV)      NAMAA (cloned) / edge-tts (default)
```

---

## How to Verify

```bash
# Run all tests
python -m pytest tests/unit/ -q

# Run with coverage
python -m pytest --cov=kora tests/unit/ --cov-report=term-missing

# Run golden episode (requires services)
pytest tests/integration/test_golden_episode_live.py -v --run-live

# Run specific module tests
python -m pytest tests/unit/test_assembler.py -v
python -m pytest tests/unit/test_namaa_tts.py -v
python -m pytest tests/unit/test_voice_bible.py -v
python -m pytest tests/unit/test_agent_reach.py -v
```
