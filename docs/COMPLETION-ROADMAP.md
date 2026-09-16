# Kora Studio — Project Completion Roadmap

## v1.1.0 — Full System Status

| Component | Status | Tests | Notes |
|-----------|--------|-------|-------|
| **CLI** | ✅ Complete | — | 31 commands |
| **Script Generation** | ✅ Wired | 2 | Ollama (qwen3.5:9b) |
| **TTS** | ✅ Wired | 2 | edge-tts (Arabic) |
| **Timeline** | ✅ Complete | — | JSON-based |
| **Timeline Compiler** | ✅ Complete | 4 | FFmpeg filter graph |
| **QC** | ✅ Complete | 4 | 16 rules |
| **Video Assembly** | ✅ Wired | 3 | FFmpeg |
| **Subtitle Generation** | ✅ Complete | 4 | ASS/SRT, Arabic RTL |
| **Publishing** | ✅ Complete | 4 | YouTube/TikTok/Instagram |
| **Analytics** | ✅ Complete | 4 | CTR/retention feedback |
| **Batch Processing** | ✅ Complete | 4 | Multi-episode queue |
| **Character Consistency** | ✅ Complete | 4 | Visual identity tracking |
| **Backup/DR** | ✅ Complete | — | SQLite backup |
| **Configuration** | ✅ Complete | — | kora.json |
| **Installation** | ✅ Complete | — | Prerequisites check |
| **Arabic UTF-8** | ✅ Complete | 4 | Golden string tests |
| **Production Hardening** | ✅ Complete | 4 | Logging + progress |
| **Web UI (API)** | ✅ Complete | 13 | FastAPI + Dashboard |
| **WebSocket** | ✅ Complete | 22 | Real-time updates |
| **E2E Pipeline** | ✅ Complete | 12 | Full pipeline smoke test |
| **Visual Generation** | ⚠️ Stub | — | ComfyUI not installed |

## Completion Phases

### Phase 1: ComfyUI Setup (Required for Visuals)

**Goal:** Enable image/video generation

**Steps:**
1. Install ComfyUI
2. Download FLUX.1 dev FP8 (~13GB)
3. Configure for RTX 5000 (Turing sm_75)
4. Test visual generation

**Time:** 2-4 hours

**Commands:**
```bash
# Install ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
pip install -r requirements.txt

# Download FLUX.1 dev FP8
# Place in ComfyUI/models/checkpoints/

# Start ComfyUI
python main.py --listen 0.0.0.0 --port 8188 --force-fp16

# Verify
kora validate
kora system test-providers
```

### Phase 2: End-to-End Test (Validation)

**Goal:** Complete golden episode with visuals

**Steps:**
1. Generate character images
2. Generate scene backgrounds
3. Run full pipeline
4. Verify video output

**Time:** 1-2 hours

**Commands:**
```bash
# Generate character image
kora visual generate --prompt "Egyptian man, friendly, kitchen" --character kareem

# Generate scene
kora visual generate --prompt "Arabic kitchen, warm lighting" --character scene01

# Run full pipeline
kora episode assemble brief.md --episode-id golden-test

# Render video
kora episode render golden-test
```

## Success Criteria

| Criteria | Target | Current |
|----------|--------|---------|
| **Pipeline** | End-to-end | ✅ Working |
| **Script** | Arabic comedy | ✅ Working |
| **TTS** | Arabic voice | ✅ Working |
| **Video** | MP4 output | ✅ Working |
| **Visuals** | Character images | ⚠️ Needs ComfyUI |
| **QC** | 16 rules | ✅ Working |
| **Tests** | 487+ | ✅ Passing |
| **CLI** | 31 commands | ✅ Working |
| **API** | REST + WebSocket | ✅ Working |
| **Dashboard** | Browser UI | ✅ Working |

## What's Complete (v1.1.0)

All production-ready components:
- Script generation via Ollama
- TTS via edge-tts (Arabic)
- Timeline compilation (FFmpeg filter graph)
- Quality control (16 rules)
- Video assembly (FFmpeg)
- Subtitle generation (ASS/SRT, Arabic RTL)
- Publishing pipeline (YouTube/TikTok/Instagram)
- Analytics data flywheel
- Batch processing engine
- Character consistency tracking
- Production logging + progress bars
- FastAPI REST API (15 endpoints)
- WebSocket real-time updates
- Browser dashboard (auto-refresh)
- End-to-end pipeline smoke tests

## What's Left

| Item | Priority | Time | Notes |
|------|----------|------|-------|
| ComfyUI install | High | 2-4h | Manual + model download |
| Visual generation test | High | 1-2h | After ComfyUI |
| Full golden episode | Medium | 2-4h | After visual gen |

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
```
