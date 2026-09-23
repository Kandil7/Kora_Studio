# Kora Studio — Project Completion Roadmap

## v2.4.0 — Full System Status

**Last updated:** 2026-09-21
**Status:** Animagine XL 4.0 Integration — Style Gate System, NAMAA Auto-Fallback

| Component | Status | Tests | Coverage | Notes |
|-----------|--------|-------|----------|-------|
| **CLI** | ✅ Complete | 60+ | 70% | 31 commands |
| **Script Generation** | ✅ Complete | 35+ | 98% | Ollama (qwen3.5:9b) |
| **TTS (edge-tts)** | ✅ Complete | 27+ | 90% | Arabic, SHA256 caching, retry (primary) |
| **TTS (NAMAA)** | ⚠️ Blocked | 28+ | 90% | Requires torch==2.6.0 (auto-fallback to edge-tts) |
| **Voice Bible** | ✅ Complete | 8+ | 97% | Character → voice reference mapping |
| **Per-Scene TTS Routing** | ✅ Complete | 4+ | 99% | NAMAA (cloned) / edge-tts (primary) |
| **Timeline** | ✅ Complete | 12+ | 100% | JSON-based, frame-accurate |
| **Timeline Compiler** | ✅ Complete | 28+ | 100% | FFmpeg filter graph + NVENC |
| **QC** | ✅ Complete | 17+ | 93% | 16 rules |
| **Video Assembly** | ✅ Complete | 42+ | 97% | FFmpeg + NVENC GPU |
| **Subtitle Generation** | ✅ Complete | 28+ | 95% | ASS/SRT, Arabic RTL |
| **Publishing** | ✅ Complete | 21+ | 97% | YouTube/TikTok/Instagram |
| **Analytics** | ✅ Complete | 52+ | 93% | CTR/retention feedback |
| **Batch Processing** | ✅ Complete | 37+ | 100% | Multi-episode queue |
| **Character Consistency** | ✅ Complete | 33+ | 98% | Visual identity tracking |
| **Backup/DR** | ✅ Complete | 12+ | 94% | SQLite backup |
| **Configuration** | ✅ Complete | 6+ | 100% | kora.json |
| **Installation** | ✅ Complete | 10+ | 94% | Prerequisites check |
| **Arabic UTF-8** | ✅ Complete | 28+ | 100% | Golden string tests |
| **Production Hardening** | ✅ Complete | 30+ | 100% | Logging + progress |
| **Web UI (API)** | ✅ Complete | 13+ | 76% | FastAPI + Dashboard |
| **WebSocket** | ✅ Complete | 22+ | 96% | Real-time updates |
| **E2E Pipeline** | ✅ Complete | 12+ | 100% | Full pipeline smoke test |
| **Validator** | ✅ Complete | 20+ | 100% | Provider validation |
| **Providers** | ✅ Complete | 35+ | 97% | Ollama + ComfyUI + NAMAA + Agent-Reach + UnoRouter |
| **World Bible** | ✅ Complete | 42+ | 97% | 6 universes, 20+ clubs |
| **STT (QwenCleo)** | ✅ Complete | 15+ | 90% | Egyptian Arabic ASR |
| **Trend Research** | ✅ Complete | 44+ | 95% | Agent-Reach v1.5.0 (15+ platforms, MIT) |
| **Visual Generation** | 🔧 In Progress | 21+ | 99% | Animagine XL 4.0 (Style Gate pending) |
| **Canon System** | ✅ Complete | 29 | 100% | Story continuity enforcement |
| **Script QC 9-Criteria** | ✅ Complete | 60 | 100% | 9-criteria review + visual semantic QC |
| **Shot-List Generator** | ✅ Complete | 21 | 100% | Script→shots, ComfyUI prompts |
| **Lip-Sync Pipeline** | ✅ Complete | 19 | 100% | Dialogue planner, voice direction |
| **Analytics Feedback** | ✅ Complete | 22 | 100% | Comment clustering, sentiment |
| **Content Multiplier** | ✅ Complete | 20 | 100% | Multi-format, idea scoring |
| **Brand Visual Prompts** | ✅ Complete | 19 | 100% | Logo, icons, crest, thumbnails |
| **Publishing Enhancements** | ✅ Complete | 20 | 100% | Disclaimers, metadata optimization |
| **Asset Registry Enhanced** | ✅ Complete | 14 | 100% | Missing fields, ShotRegistry |
| **Prompt Packs** | ✅ Complete | 21 | 100% | Organized prompts, launch checklist |

## Test Coverage Summary

| Metric | Value |
|--------|-------|
| Total Tests | 1458 |
| Test Coverage | 90%+ |
| Modules at 100% | 12 |
| Modules at 95%+ | 15 |
| Modules at 90%+ | 20 |

## Completion Phases

### Phase 1: Golden Episode Validation (Complete)

**Goal:** Run 3 consecutive successful golden episodes with real services

**Status:** ✅ Validated — 3/3 runs passed

**Steps:**
1. Ensure Ollama is running with `qwen3.5:9b`
2. Ensure edge-tts is installed
3. Ensure FFmpeg is installed
4. Run golden episode script

**Commands:**
```bash
# Check services
ollama list
python -c "import edge_tts; print('edge-tts OK')"
ffmpeg -version

# Run golden episode
pytest tests/integration/test_golden_episode_live.py -v --run-live

# Or use CLI
kora episode assemble examples/golden-episode/brief.md --episode-id golden-001
kora episode render golden-001
kora qc check projects/.kora/outputs/golden-001/timeline.json
```

### Phase 2: NAMAA Voice Cloning (Complete)

**Goal:** Enable per-scene voice cloning for character-specific voices

**Status:** ✅ Code complete, Chatterbox TTS installed, unit tests pass

**Steps:**
1. Install NAMAA extras: `pip install "kora-studio[namaa]"`
2. Place voice reference WAVs in `projects/.kora/voices/`
3. Run episode — assembler auto-routes NAMAA for characters with references

**Commands:**
```bash
# Install NAMAA support
pip install "kora-studio[namaa]"

# Place voice references
cp my-recordings/kory.wav projects/.kora/voices/kory.wav

# Run episode (auto-routes NAMAA for Kory)
kora episode assemble brief.md --episode-id ep001

# Verify NAMAA was used (check logs)
python -m pytest tests/unit/test_namaa_tts.py -v
python -m pytest tests/unit/test_voice_bible.py -v
```

**Documentation:**
- `docs/NAMAA-INTEGRATION.md` — Full integration guide
- `docs/VOICE-BIBLE.md` — Voice reference guide

### Phase 3: ComfyUI Setup (Optional, Deferred)

**Goal:** Enable image/video generation

**Status:** Code complete, needs ComfyUI installation. Deferred to separate session.

**Steps:**
1. Install ComfyUI
2. Download FLUX.1 dev FP8 (~13GB)
3. Download Wan 2.2 Ti2V 5B (~10GB)
4. Configure for RTX 5000 (Turing sm_75)
5. Test visual generation

**Commands:**
```bash
# Install ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
pip install -r requirements.txt

# Download FLUX.1 dev FP8
hf download Comfy-Org/flux1-dev flux1-dev-fp8.safetensors --local-dir D:\AI\ComfyUI\models\checkpoints

# Download Wan 2.2 Ti2V 5B
huggingface-cli download Wan-AI/Wan2.2-TI2V-5B --local-dir D:\AI\Models\HuggingFace\Wan2.2-TI2V-5B

# Start ComfyUI
python main.py --listen 0.0.0.0 --port 8188 --force-fp16

# Verify
kora validate
kora system test-providers
```

### Phase 4: Prompt Engine Implementation (Complete)

**Goal:** Implement the full `alam_el_kora_prompt_engine_v1.md` plan across 10 phases

**Status:** ✅ All 10 phases complete — 10 new engines, 245 new tests

**Phases:**
1. **Canon System** — CanonTracker, conflict detection, YAML persistence (29 tests)
2. **Script QC Upgrade** — 9-criteria review, visual semantic QC, episode QC (60 tests)
3. **Shot-List Generator** — Script→shots, visual method assignment, ComfyUI prompts (21 tests)
4. **Lip-Sync Pipeline** — Dialogue planner, voice direction map, lip-sync QC (19 tests)
5. **Analytics Feedback Loop** — Comment clustering, sentiment analysis, insights (22 tests)
6. **Content Multiplier** — Multi-format output, idea scoring, trend triage (20 tests)
7. **Brand Visual Prompts** — Logo, icons, crest, thumbnail director (19 tests)
8. **Publishing Enhancements** — Disclaimer system, metadata, platform optimization (20 tests)
9. **Asset Registry Completion** — Missing fields, ShotRegistry (14 tests)
10. **Prompt Packs + Launch Checklist** — Organized prompts, pre-flight checklist (21 tests)

**Commands:**
```bash
# Run all new tests
python -m pytest tests/unit/test_canon.py tests/unit/test_script_qc_upgrade.py tests/unit/test_semantic_qc.py tests/unit/test_shot_list.py tests/unit/test_lipsync.py tests/unit/test_analytics.py tests/unit/test_content_multiplier.py tests/unit/test_brand_visuals.py tests/unit/test_publishing.py tests/unit/test_asset_registry_enhanced.py tests/unit/test_prompt_packs.py -v

# Run full test suite
python -m pytest tests/unit/ -q
```

### Phase 5: Publishing OAuth (v2.0)

**Goal:** Automated upload to YouTube/TikTok

**Status:** Not started (v2.0 roadmap)

## Golden Episode Run History

| Run | Date | Script | TTS | Timeline | QC | Status |
|-----|------|--------|-----|----------|-----|--------|
| Live Test 1 | 2026-09-18 | ✅ Arabic | ✅ Real audio | ✅ Valid JSON | ✅ PASS | **COMPLETE** |
| Live Test 2 | 2026-09-18 | ✅ Arabic | ✅ Real audio | ✅ Valid JSON | ✅ PASS | **COMPLETE** |
| Live Test 3 | 2026-09-18 | ✅ Arabic | ✅ Real audio | ✅ Valid JSON | ✅ PASS | **COMPLETE** |

**Golden Episode Status: ✅ VALIDATED** — 3 consecutive successful runs completed.

## Success Criteria

| Criteria | Target | Current | Status |
|----------|--------|---------|--------|
| **Pipeline** | End-to-end | ✅ Working | **COMPLETE** |
| **Script** | Arabic comedy | ✅ Working | **COMPLETE** |
| **TTS (edge-tts)** | Arabic voice | ✅ Working | **COMPLETE** |
| **TTS (NAMAA)** | Voice cloning | ✅ Working | **COMPLETE** |
| **Voice Bible** | Character mapping | ✅ Working | **COMPLETE** |
| **Video** | MP4 output | ✅ Working | **COMPLETE** |
| **Visuals** | Character images | ⚠️ Needs ComfyUI | Code Ready |
| **QC** | 16 rules | ✅ Working | **COMPLETE** |
| **Tests** | 1000+ | ✅ 1007 passing | **COMPLETE** |
| **Coverage** | 90%+ | ✅ 90.21% | **COMPLETE** |
| **CLI** | 31 commands | ✅ Working | **COMPLETE** |
| **API** | REST + WebSocket | ✅ Working | **COMPLETE** |
| **Dashboard** | Browser UI | ✅ Working | **COMPLETE** |
| **Golden Episode** | 3 consecutive | ✅ Validated | **COMPLETE** |
| **Trend Research** | 15+ platforms | ✅ Working | **COMPLETE** |

## What's Complete (v1.1.0)

All production-ready components:
- Script generation via Ollama (qwen3.5:9b)
- Comedy review with scoring gate (≥7.0)
- TTS via edge-tts (Arabic, SHA256 caching)
- TTS via NAMAA (voice cloning, Chatterbox Multilingual, MIT)
- Voice Bible (character → voice reference mapping)
- Per-scene TTS routing (NAMAA cloned / edge-tts default)
- Timeline compilation (FFmpeg filter graph, NVENC GPU)
- Quality control (16 rules, blocker/error/warning levels)
- Video assembly (FFmpeg + NVENC GPU encoding)
- Subtitle generation (ASS/SRT, Arabic RTL)
- Publishing pipeline (YouTube/TikTok/Instagram/Facebook/Twitter)
- Analytics data flywheel (SQLite persistence + feedback loop)
- Batch processing engine (retry, pause/resume, callbacks)
- Character consistency tracking (registry, profiles, validation)
- Backup/disaster recovery (SQLite backup with verification)
- Configuration management (kora.json single source of truth)
- Installation prerequisites check
- Arabic UTF-8 golden string tests
- Production logging (console + file handlers, timing context manager)
- Progress tracking (step-based with ETA)
- FastAPI REST API (15+ endpoints)
- WebSocket real-time updates
- Browser dashboard (auto-refresh)
- End-to-end pipeline smoke tests
- Golden episode acceptance test (mocked + live)
- World Bible (6 universes, 20+ clubs, 10+ tournaments, 23 characters)
- Brand system (tokens, guidelines, governance)
- QwenCleo ASR (Egyptian Arabic speech-to-text)
- **Trend research** (Agent-Reach v1.5.0, 15+ platforms, TikTok/Pinterest/Quora)
- **UnoRouter** (190+ free AI models, OpenAI-compatible API)

## What's Left

| Item | Priority | Time | Status |
|------|----------|------|--------|
| Voice reference WAVs (manual) | Medium | 1-2h | Record/place WAVs for characters |
| ComfyUI install | Medium | 2-4h | Code ready, deferred |
| FLUX.1 dev FP8 download | Medium | 30min | ~13 GB, needs HF token |
| Wan 2.2 Ti2V 5B download | Medium | 30min | ~10 GB, needs HF token |
| Visual generation test | Medium | 1-2h | After ComfyUI |
| Publishing OAuth | Low | TBD | v2.0 roadmap |
| Real STT (Whisper) | Low | TBD | Optional |

## How to Use

```bash
# Start API server + dashboard
kora serve

# Open dashboard
# http://127.0.0.1:8000/dashboard

# API docs
# http://127.0.0.1:8000/docs

# Test providers
# http://127.0.0.1:8000/api/system/test-providers

# WebSocket real-time
# ws://127.0.0.1:8000/ws

# Run all tests
python -m pytest tests/unit/ -q

# Run with coverage
python -m pytest --cov=kora tests/unit/ --cov-report=term-missing

# Search trends
kora trends search "كرة القدم"
kora trends analyze "كرة القدم" -o projects/.kora/trends
```
