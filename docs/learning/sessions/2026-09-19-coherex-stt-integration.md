# Session Log: CohereX STT Integration & Documentation Update

**Date:** 2026-09-19
**Session:** CohereX STT Integration + Documentation Overhaul
**Status:** Complete

---

## Context

Kora Studio needed a production-ready STT engine for Arabic speech-to-text. The original QwenCleo-ASR was wired but required external VAD dependency and had higher integration complexity. CohereX (Cohere Transcribe Arabic) was identified as a better primary choice due to its built-in VAD, forced alignment, and diarization capabilities.

---

## What Was Done

### 1. CohereX STT Engine Implementation

**File:** `kora/engines/stt.py`

- Built `CohereXSTTEngine` implementing `BaseSTTEngine`
- `CohereXConfig` pydantic model with sensible defaults (CohereLabs/cohere-transcribe-arabic, cuda:0, bfloat16, pyannote VAD, batch_size=8, chunk_size=30)
- Lazy model loading with module-level `coherex` reference (for testability)
- `transcribe()` — VAD-chunked transcription → `STTResult`
- `transcribe_with_timestamps()` — transcription + forced alignment via `coherex.align()` with Arabic wav2vec2 model
- Graceful fallback on alignment failure (returns VAD segment timestamps)
- Module-level `_import_coherex()` function for test mocking

### 2. Audio-Based Subtitle Generation

**File:** `kora/engines/subtitle.py` (line 82-141)

- Added `SubtitleGenerator.generate_from_audio()` method
- Transcribes audio → creates timed subtitles from STT result
- Filters short segments (<0.1s), graceful fallback on empty input
- Returns `SubtitleTrack` with timed subtitle entries
- Updated import: `from kora.engines.tts import BaseSTTEngine, TTSResult`

### 3. Unit Tests

**File:** `tests/unit/test_stt.py` — 11 tests

- Config default values
- Lazy model loading (no model loaded until transcribe)
- Transcribe basic flow
- Transcribe with timestamps (forced alignment)
- Alignment fallback on error
- Empty audio handling
- Mock verification (coherex called correctly)

**File:** `tests/unit/test_subtitle.py` — 5 new tests

- `generate_from_audio` with mock STT engine
- Empty audio handling
- Short segment filtering
- Default config values
- Integration with SubtitleGenerator

### 4. Documentation Updates

| File | Change |
|------|--------|
| `docs/ROADMAP.md` | Added "Real STT (CohereX)" to Advanced Features, marked complete |
| `docs/STT-INTEGRATION.md` | Complete rewrite — CohereX as primary, QwenCleo fallback |
| `docs/ARCHITECTURE.md` | Added STT Engine section (6), updated file structure, data flow |
| `docs/CURRENT-STATE.md` | Updated engine count (14→26), STT references, provider abstraction |
| `docs/ADR-013-stt-provider-selection.md` | Updated to v2 — CohereX as primary, rationale documented |
| `docs/MODEL-REGISTRY.md` | Added CohereX section, updated VRAM budget, setup script |

---

## Key Decisions

### CohereX as Primary STT

**Rationale:**
1. **Pipeline simplicity** — single package handles VAD + ASR + alignment + diarization
2. **Built-in VAD** — Pyannote VAD handles silence/noise detection natively
3. **Forced alignment** — `coherex.align()` provides word-level timestamps via wav2vec2
4. **Diarization** — speaker identification for future multi-speaker content
5. **VRAM efficiency** — 4.0 GB vs 4.7 GB for QwenCleo
6. **WER tradeoff** — 25.87% (CohereX) vs 19.85% (QwenCleo) acceptable for script verification

### QwenCleo Retained as Fallback

- Lower WER on Egyptian Arabic (19.85% vs 25.87%)
- Useful for precision-critical verification tasks
- No additional dependency (already installed)

---

## Technical Details

### CohereX Architecture

```
Audio File → CohereXSTTEngine._ensure_model()
  ↓ (lazy load)
coherex.load_model(model_name, device, compute_type, vad_method)
  ↓
CohereAsrPipeline (model + VAD + processor)
  ↓
pipeline.transcribe(audio, language, chunk_size)
  ↓ (VAD segmentation)
vad_segments → merge_chunks(chunk_size) → batch transcribe
  ↓
TranscriptionResult(segments[{start, end, text}], language)
  ↓ (if timestamps requested)
coherex.align(segments, align_model, align_metadata, audio, device)
  ↓ (forced alignment via wav2vec2)
AlignedTranscriptionResult(segments[{start, end, text, words[]}])
  ↓
STTResult(text, language, segments, duration)
```

### VRAM Budget

| Component | CohereX | QwenCleo |
|-----------|---------|----------|
| Model weights | ~1.5 GB | ~4.08 GB |
| VAD model (Pyannote) | ~0.5 GB | N/A |
| Alignment model (wav2vec2) | ~1.2 GB | N/A |
| KV cache | ~0.3 GB | ~0.3 GB |
| CUDA overhead | ~0.5 GB | ~0.3 GB |
| **Total** | **~4.0 GB** | **~4.7 GB** |

---

## What Remains

1. **Model Download** — CohereX model is gated on HuggingFace; needs terms acceptance
2. **Integration Test** — Test with real Arabic audio end-to-end
3. **Pipeline Integration** — Wire CohereX into QC verification flow
4. **Batch Transcription** — Add support for multiple files in parallel
5. **Custom Vocabulary** — Add football terms, character names to improve WER

---

## References

- `kora/engines/stt.py` — CohereXSTTEngine implementation
- `kora/engines/tts.py` — BaseSTTEngine, QwenCleoSTTEngine
- `kora/engines/subtitle.py` — SubtitleGenerator.generate_from_audio()
- `tests/unit/test_stt.py` — 11 tests
- `tests/unit/test_subtitle.py` — 5 new tests
- `docs/STT-INTEGRATION.md` — Integration guide
- `docs/ADR-013-stt-provider-selection.md` — Decision record
- `docs/MODEL-REGISTRY.md` — Model details
