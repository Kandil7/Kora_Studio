# Auto Checkpoint (pre-compaction snapshot)

- Time: 2026-09-19T17:30:00.000Z
- Session: CohereX STT Integration + Documentation Update
- Project: D:\AI\Projects\Kora_Studio

## Recent user messages (tail)
- **user**: I need a comprehensive audit of the Kora_Studio project's frame-by-frame content generation pipeline.
- **user**: i want the best quailty of the full video in every side in details to best noraml without any issue for wathchers
- **user**: Research the Kora_Studio project's FFmpeg and video encoding capabilities.
- **user**: ulter think harder to fix the video quality to the max that can be possible

## What Was Done This Session

### CohereX STT Integration
- Installed `coherex` 0.2.0 with transformers 5.17.0
- Built `kora/engines/stt.py` — `CohereXSTTEngine` implementing `BaseSTTEngine`:
  - Lazy model loading with module-level `coherex` reference
  - `CohereXConfig` pydantic model (CohereLabs/cohere-transcribe-arabic, cuda:0, bfloat16, pyannote VAD, batch_size=8)
  - `transcribe()` — VAD-chunked transcription → `STTResult`
  - `transcribe_with_timestamps()` — transcription + forced alignment via `coherex.align()`
- Added `SubtitleGenerator.generate_from_audio()` to `kora/engines/subtitle.py`
- 11 tests in `tests/unit/test_stt.py` + 5 tests in `tests/unit/test_subtitle.py` — all passing

### Documentation Overhaul
- Updated 7 documentation files to reflect CohereX as primary STT:
  - `docs/ROADMAP.md` — Added CohereX STT to Advanced Features
  - `docs/STT-INTEGRATION.md` — Complete rewrite (CohereX primary, QwenCleo fallback)
  - `docs/ARCHITECTURE.md` — Added STT Engine section, updated file structure
  - `docs/CURRENT-STATE.md` — Updated engine count (14→26), STT references
  - `docs/ADR-013-stt-provider-selection.md` — Updated to v2 (CohereX decision)
  - `docs/MODEL-REGISTRY.md` — Added CohereX section, updated VRAM budget
  - `docs/learning/sessions/2026-09-19-coherex-stt-integration.md` — Session log

## Current Project State

| Metric | Value |
|--------|-------|
| Version | 2.2.0 |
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
| STT Engine | CohereX (primary), QwenCleo (fallback) |
| GPU | RTX 5000 16GB (sm_75, Turing) |
| Resolution | 832x480 @ 24fps |

## Engine Inventory

| Category | Engines | Status |
|----------|---------|--------|
| LLM | Ollama (qwen3.5:9b) | ✅ Running |
| TTS | Edge TTS, NAMAA Egyptian | ✅ Ready |
| STT | CohereX (primary), QwenCleo (fallback) | ✅ Wired |
| Image | ComfyUI Visual | ✅ Ready |
| Video | Wan 2.2 I2V/T2V | ✅ Ready |
| Post-Processing | Frame Interpolation, GPU Encoder, Upscaler, QC | ✅ Ready |
| Pipeline | Compiler, Assembler, Compositor, Subtitle | ✅ Ready |

## STT Provider Architecture

```
BaseSTTEngine (ABC)
├── CohereXSTTEngine       ← primary (Cohere Transcribe Arabic, ~4.0 GB VRAM)
├── QwenCleoSTTEngine     ← fallback (Egyptian Arabic, ~4.7 GB VRAM)
└── PlaceholderSTTEngine  ← test double (no GPU)
```

## What Remains

1. **CohereX Model Download** — Gated on HuggingFace, needs terms acceptance
2. **FLUX.1 dev FP8** — Not downloaded (13 GB)
3. **SAM2** — Not downloaded (~2GB) — character masking
4. **DWPose/MMPose** — Not downloaded (~300MB) — pose estimation
5. **First Episode Production** — Ready for pipeline run

## Quick Commands

```bash
# Run all tests
python -m pytest tests/unit/ -q

# Run CohereX STT tests
python -m pytest tests/unit/test_stt.py -v

# Run subtitle audio tests
python -m pytest tests/unit/test_subtitle.py -v

# Full pipeline
kora pipeline run --brief "episode 1 brief.json" --characters assets/characters.json
```
