# ADR-013: Egyptian Arabic STT Provider Selection

## Status
Superseded (v2) — CohereX is now the primary STT provider.

**Original decision (v1):** QwenCleo-ASR
**Updated decision (v2):** CohereX (Cohere Transcribe Arabic)

---

## Context

Kora Studio needs speech-to-text for:
1. **Script/audio verification** — confirm TTS output matches approved script
2. **Subtitle timing** — extract word-level timestamps for ASS/SRT generation
3. **QC evidence** — transcript comparison blocks publication on semantic mismatch

The STT engine must handle Egyptian Arabic dialect and Arabic/English code-switching (Kora's comedy scripts mix both).

---

## Options Evaluated

### 1. OpenAI Whisper (whisper-large-v3-turbo)
- **WER:** 63.94% on Arabic benchmarks (avg 36.86)
- **Strengths:** Widely supported, MIT license, multiple sizes
- **Weaknesses:** MSA-leaning, poor dialect handling, no code-switching support, no VAD
- **VRAM:** ~3 GB (large-v3-turbo)
- **Verdict:** Unacceptable WER for production use

### 2. Metro-ASR Small
- **WER:** 28.15% overall, 28.71% code-switching
- **Strengths:** Lightweight, Apache-2.0
- **Weaknesses:** Higher WER than QwenCleo, less mature
- **VRAM:** ~2 GB
- **Verdict:** Good fallback, but outperformed by QwenCleo

### 3. QwenCleo-ASR (mohammedaly22/QwenCleo-ASR)
- **WER:** 19.85% overall, 20.75% code-switching (Egyptian Arabic specific)
- **Strengths:** Purpose-built for Egyptian Arabic, handles code-switching, word-level timestamps
- **Weaknesses:** Larger model (1.7B params), requires ~4.5 GB VRAM, no built-in VAD
- **VRAM:** ~4.7 GB
- **License:** Apache-2.0
- **Verdict:** Best accuracy for Egyptian Arabic, but requires external VAD dependency

### 4. CohereX (CohereLabs/cohere-transcribe-arabic-07-2026) ← SELECTED
- **WER:** 25.87% avg across Arabic benchmarks (better than Whisper's 36.86)
- **Strengths:**
  - Built-in VAD (Pyannote/Silero) — no external VAD dependency
  - Forced alignment via wav2vec2 models — word-level timestamps
  - Diarization — speaker identification for multi-speaker content
  - Single package handles VAD + ASR + alignment + diarization
  - Optimized for Arabic with chunked batch transcription
- **Weaknesses:** Higher WER than QwenCleo on Egyptian-specific benchmarks (25.87 vs 19.85)
- **VRAM:** ~4.0 GB (VAD + alignment + model)
- **License:** Apache-2.0
- **Pipeline simplicity:** Eliminates external VAD dependency, reduces integration complexity

---

## Decision

**Primary: CohereX (Cohere Transcribe Arabic)** for all STT needs.

**Fallback: QwenCleo-ASR** for Egyptian-specific tasks where lower WER is critical.

---

## Rationale

1. **Pipeline simplicity:** CohereX bundles VAD + ASR + forced alignment + diarization in one package. QwenCleo requires external VAD (Silero/Pyannote) and manual alignment wiring.
2. **Built-in VAD:** Pyannote VAD handles silence/noise detection natively, improving transcription accuracy on real-world audio.
3. **Forced alignment:** `coherex.align()` provides word-level timestamps via wav2vec2 models (Arabic: `jonatasgrosman/wav2vec2-large-xlsr-53-arabic`), critical for subtitle timing.
4. **Diarization:** Speaker identification enables future multi-speaker episode support (commentator + characters).
5. **VRAM efficiency:** 4.0 GB vs 4.7 GB for QwenCleo, despite more features.
6. **WER tradeoff:** 25.87% (CohereX) vs 19.85% (QwenCleo) — acceptable for script verification and subtitle generation where context aids correction. QwenCleo retained as fallback for precision-critical tasks.
7. **Hardware fit:** RTX 5000 16GB handles 4.0 GB VRAM comfortably (leaves 12 GB for other engines).

---

## Consequences

### Implementation
- `CohereXSTTEngine` in `kora/engines/stt.py` — primary STT provider
- `QwenCleoSTTEngine` in `kora/engines/tts.py` — fallback for Egyptian-specific tasks
- `SubtitleGenerator.generate_from_audio()` in `kora/engines/subtitle.py` — audio-based subtitle generation
- `PlaceholderSTTEngine` remains for unit tests (no GPU needed)

### Dependencies
- `pip install coherex` required (CohereX package)
- HuggingFace token + terms acceptance for gated model (`CohereLabs/cohere-transcribe-arabic-07-2026`)
- Pyannote VAD model downloads automatically on first use (~0.5 GB)
- Wav2vec2 alignment model downloads automatically (~1.2 GB)

### VRAM Budget
- 4.0 GB allocated for STT in pipeline planning
- Sequential loading recommended (STT → unload → next engine)

### Testing
- 11 unit tests in `tests/unit/test_stt.py` — CohereXSTTEngine
- 5 unit tests in `tests/unit/test_subtitle.py` — generate_from_audio
- All tests use `PlaceholderSTTEngine` (no GPU required)

### QC Baseline
- Transcript comparison uses CohereX output (25.87% WER baseline)
- Context-aided correction improves effective accuracy for script verification

---

## References

- ADR-013-stt-provider-selection.md (original v1 decision)
- docs/STT-INTEGRATION.md (integration guide)
- docs/MODEL-REGISTRY.md (model details)
- kora/engines/stt.py (CohereXSTTEngine implementation)
