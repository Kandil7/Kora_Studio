# CURRENT-STATE.md — Kora Studio v1.1.0

**Last updated:** 2026-09-18
**Status:** Code-Complete, Golden Episode Validated (3/3 runs passed)

---

## Summary

Kora Studio v1.1.0 is a **code-complete** local-first AI-assisted content production system for Egyptian football comedy. All engines, CLI commands, API endpoints, and contracts are implemented and tested.

| Metric | Value |
|--------|-------|
| Version | 1.1.0 |
| Total Tests | 910 |
| Test Coverage | 90.83% |
| CLI Commands | 31+ |
| REST Endpoints | 15+ |
| WebSocket | Real-time dashboard updates |
| Engines | 14 (all real implementations) |
| Core Modules | 18+ |
| Documentation | 46 files |
| Contracts/Schemas | 6 JSON schemas |

---

## What Is Complete

### Pipeline Components (all working)

| Component | Status | Evidence |
|-----------|--------|----------|
| Script Generation | DONE | `OllamaScriptEngine` → Ollama qwen3.5:9b |
| Comedy Review | DONE | LLM-based scoring with gate (≥7.0) |
| TTS (Arabic) | DONE | `EdgeTTSEngine` with SHA256 caching, retry with exponential backoff, Egyptian voices |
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
| WebSocket | DONE | Real-time updates |
| World Bible | DONE | 6 universes, 20+ clubs, 10+ tournaments |
| Brand System | DONE | Tokens, guidelines, governance |

### Test Coverage by Module

| Module | Coverage | Status |
|--------|----------|--------|
| `engines/batch.py` | 100% | Complete |
| `engines/compiler.py` | 100% | Complete |
| `engines/tts.py` | 100% | Complete |
| `core/validator.py` | 100% | Complete |
| `core/logging.py` | 100% | Complete |
| `engines/timeline.py` | 100% | Complete |
| `core/state_machine.py` | 100% | Complete |
| `pipeline/assembler.py` | 99% | Near-complete |
| `engines/visual.py` | 99% | Near-complete |
| `providers/ollama.py` | 98% | Near-complete |
| `core/world_bible.py` | 98% | Near-complete |
| `providers/comfyui.py` | 97% | Near-complete |
| `core/providers.py` | 97% | Near-complete |
| `core/backup.py` | 94% | Near-complete |
| `core/installer.py` | 94% | Near-complete |
| `engines/analytics.py` | 93% | Good |
| `engines/qc.py` | 93% | Good |
| `core/assets.py` | 92% | Good |
| `apps/api/main.py` | 76% | Needs API integration tests |
| `cli.py` | 70% | Needs CLI integration tests |

---

## What Remains

### 1. Golden Episode Validation (Complete)

The pipeline code is complete. The formal "Golden Episode" has been validated:

- [x] Run 3 consecutive successful runs with real services
- [x] Verify script quality (Arabic dialogue, comedy score ≥ 7.0)
- [x] Verify TTS produces valid audio files
- [x] Verify timeline JSON is correct
- [x] Verify FFmpeg compiles to valid MP4
- [x] Verify QC passes all 16 rules

**Services required:**
- Ollama running with `qwen3.5:9b` model
- edge-tts installed (`pip install edge-tts`)
- FFmpeg installed and in PATH

**Runner script:** `tests/integration/test_golden_episode_live.py`

### 2. ComfyUI Integration (Optional)

The `ComfyUIVisualEngine` code is complete but requires ComfyUI to be installed:

- [ ] Install ComfyUI
- [ ] Install FLUX.1 FP8 model
- [ ] Run visual generation test

**Documentation:** `docs/COMFYUI-INTEGRATION.md`

### 3. Publishing OAuth (v2.0)

The `PublishingEngine` handles export and metadata but not OAuth upload:

- [ ] YouTube OAuth integration
- [ ] TikTok OAuth integration
- [ ] Automated upload workflow

### 4. Real STT (Complete)

`QwenCleoSTTEngine` integrated — best open-source ASR for Egyptian Arabic:

- [x] QwenCleo-ASR model integration (1.7B params, Apache-2.0)
- [x] WER: 19.85% overall, 20.75% code-switching
- [x] Lazy model loading (GPU memory only on first use)
- [x] Word-level timestamps via forced alignment
- [x] Egyptian-aware normalization enabled by default
- [x] Language mapping: ar→Arabic, en→English, msa→Arabic
- [x] 11 comprehensive unit tests

**Documentation:** `docs/STT-INTEGRATION.md`

---

## Architecture

### Provider Abstraction

All engines use abstract base classes:
- `BaseTTSEngine` → `EdgeTTSEngine` (real), `PlaceholderTTSEngine` (test)
- `BaseSTTEngine` → `QwenCleoSTTEngine` (real), `PlaceholderSTTEngine` (test)
- `BaseVisualEngine` → `ComfyUIVisualEngine` (real), `PlaceholderVisualEngine` (test)
- `BaseProvider` → `OllamaProvider`, `ComfyUIProvider`

### Configuration

Single source of truth: `kora.json` via `KoraConfig.load()`

### State Machine

Episodes follow: `DRAFT → SCRIPTING → SCRIPT_APPROVED → AUDIO_READY → VISUALS_READY → RENDERING → QC → READY_TO_PUBLISH`

### Data Flow

```
Brief → Script Engine → Comedy Review → TTS Engine → Timeline Engine → Compiler → Video → QC → Publish
```

---

## How to Verify

```bash
# Run all tests
python -m pytest tests/unit/ -v

# Run with coverage
python -m pytest --cov=kora tests/unit/ --cov-report=term-missing

# Run golden episode (requires services)
pytest tests/integration/test_golden_episode_live.py -v --run-live

# Run specific module tests
python -m pytest tests/unit/test_assembler.py -v
python -m pytest tests/unit/test_compiler.py -v
```
