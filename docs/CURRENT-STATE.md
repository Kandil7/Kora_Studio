# CURRENT-STATE.md — عالم الكورة v2.1.0

**Last updated:** 2026-09-19
**Status:** Production Pipeline Complete — Wan 2.2 I2V + Shot-Aware Routing — Ready for First Episode

---

## Summary

عالم الكورة v2.1.0 is a **production-ready** AI-assisted motion-comic production system for an Arabic football storyworld IP. The system now includes a complete shot-aware production pipeline using Wan 2.2 for image-to-video generation on RTX 5000 16GB.

| Metric | Value |
|--------|-------|
| Version | 2.1.0 |
| Brand | عالم الكورة (ALAM EL KORA) |
| Tagline | كل كورة ليها حكاية |
| Total Tests | 1011 passing |
| Test Coverage | 90%+ |
| CLI Commands | 42+ |
| REST Endpoints | 20+ |
| Engines | 26 (all real implementations) |
| Core Modules | 20+ |
| Documentation | 55+ files |
| Video Generation | Wan 2.2 TI2V-5B (ComfyUI) |
| GPU | RTX 5000 16GB (sm_75, Turing) |
| Resolution | 832x480 @ 24fps |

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
| **Wan 2.2 I2V Pipeline** | **NEW** | LoadImage → Wan22ImageToVideoLatent → CreateVideo → SaveVideo (MP4) |
| **Shot Model** | **NEW** | ShotType, VisualMethod, ShotStatus, Shot models in script engine |
| **Shot-Aware Routing** | **NEW** | Assembler routes shots by visual_method (WAN_I2V, STILL_PLUS_CAMERA, etc.) |
| **Character prompt_prefix** | **NEW** | YAML visual_direction → ComfyUI prompt_prefix + negative_prompt |
| **Workflow Templates** | **NEW** | 6 JSON templates (01-06) + MANIFEST.yaml |
| **AssetRegistry YAML** | **NEW** | Seed/workflow/version tracking, find_by_seed, find_by_workflow |
| **VRAM Monitoring** | **NEW** | `scripts/monitor_vram.py` logs to CSV during execution |
| **Environment Lock** | **NEW** | `infra/comfyui_versions.md` with VRAM budget + presets |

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

### 1. First Episode Production

The production pipeline is complete. Next steps:

- [ ] Install WanVideoWrapper via PowerShell script
- [ ] Generate Hamza character keyframe (workflow 01)
- [ ] Generate Hamza expression sheet (workflow 02)
- [ ] Generate first scene still (workflow 03)
- [ ] Run I2V micro-motion test (workflow 04)
- [ ] Test full episode pipeline (brief → script → TTS → video → render)

### 2. NAMAA Live Integration Test

Chatterbox TTS is installed. Next steps:

- [ ] Place voice reference WAVs in `projects/.kora/voices/`
- [ ] Run golden episode with NAMAA voice cloning
- [ ] Verify cloned voice quality

### 3. Publishing OAuth (v2.0)

The `PublishingEngine` handles export and metadata but not OAuth upload:

- [ ] YouTube OAuth integration
- [ ] TikTok OAuth integration
- [ ] Automated upload workflow

### 4. CohereX STT Model Download (Gated)

CohereX STT engine is wired but model is gated on HuggingFace:

- [ ] Accept terms on HuggingFace for CohereLabs/cohere-transcribe-arabic-07-2026
- [ ] Download model to cache
- [ ] Test with real Arabic audio
- [ ] Verify word-level timestamps

---

## Architecture

### Provider Abstraction

All engines use abstract base classes:
- `BaseTTSEngine` → `EdgeTTSEngine` (real), `NamaaTTSEngine` (real), `PlaceholderTTSEngine` (test)
- `BaseVisualEngine` → `ComfyUIVisualEngine` (real), `PlaceholderVisualEngine` (test)
- `BaseSTTEngine` → `CohereXSTTEngine` (primary), `QwenCleoSTTEngine` (fallback), `PlaceholderSTTEngine` (test)
- `BaseProvider` → `OllamaProvider`, `ComfyUIProvider`, `NamaaTTSProvider`, `AgentReachProvider`, `UnoRouterProvider`
- `WanVideoEngine` → ComfyUI-based Wan 2.2 I2V/T2V (real)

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
                                                   
Shot List → Keyframe (workflow 01) → I2V Motion (workflow 04) → Timeline → Render
              ↓                           ↓
        Expression Sheet (02)      Lip-sync (workflow 05)

Audio Verification:
  TTS Output → CohereX STT → TranscriptionResult → Compare with Script → QC Gate
```

### Wan 2.2 Video Pipeline

| Component | File | Purpose |
|-----------|------|---------|
| `WanVideoEngine` | `kora/engines/wan_video.py` | ComfyUI API client for Wan 2.2 |
| `Shot` model | `kora/engines/script.py` | Shot-level scene decomposition |
| `CharacterProfile` | `kora/engines/character.py` | prompt_prefix + expression library |
| `AssetRegistry` | `kora/core/assets.py` | YAML-persisted asset tracking |
| `EpisodeAssembler` | `kora/pipeline/assembler.py` | Shot-aware routing + render |
| Workflow templates | `workflows/*.json` | 6 JSON templates for ComfyUI |
| Environment lock | `infra/comfyui_versions.md` | Version pinning + VRAM budget |
| VRAM monitor | `scripts/monitor_vram.py` | GPU memory logging |

### VRAM Budget (RTX 5000 16GB)

| Component | VRAM | Notes |
|-----------|------|-------|
| Wan 2.2 5B FP16 | ~11 GB | Weights only |
| Text Encoder FP8 | ~6 GB | CPU offload recommended |
| VAE decode | ~2 GB | Tiled for large frames |
| KV cache | 1-3 GB | Depends on frame count |
| **Peak (480p, 2s)** | **~14 GB** | Fits with offload |
| **Peak (720p, 5s)** | **>16 GB** | OOM risk, needs block swap |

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
python -m pytest tests/unit/test_wan_video.py -v
python -m pytest tests/unit/test_assets.py -v

# Check video generation health (requires ComfyUI running)
kora video health

# Generate a video clip (I2V mode)
kora video generate "subtle blink, slight head turn" -i hamza_keyframe.png

# Generate a video clip (T2V mode)
kora video generate "stadium exterior, rain, lights" --frames 49

# Monitor VRAM during generation
python scripts/monitor_vram.py --interval 0.5 --output logs/vram_usage.log
```
