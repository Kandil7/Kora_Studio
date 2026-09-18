# ADR-013: Egyptian Arabic STT Provider Selection

## Status
Accepted

## Context
Kora Studio needs speech-to-text for:
1. **Script/audio verification** — confirm TTS output matches approved script
2. **Subtitle timing** — extract word-level timestamps for ASS/SRT generation
3. **QC evidence** — transcript comparison blocks publication on semantic mismatch

The STT engine must handle Egyptian Arabic dialect and Arabic/English code-switching (Kora's comedy scripts mix both).

## Options Evaluated

### 1. OpenAI Whisper (whisper-large-v3-turbo)
- **WER:** 63.94% on Egyptian Arabic benchmarks
- **Strengths:** Widely supported, MIT license, multiple sizes
- **Weaknesses:** MSA-leaning, poor dialect handling, no code-switching support
- **VRAM:** ~3 GB (large-v3-turbo)
- **Verdict:** Unacceptable WER for production use

### 2. Metro-ASR Small
- **WER:** 28.15% overall, 28.71% code-switching
- **Strengths:** Lightweight, Apache-2.0
- **Weaknesses:** Higher WER than QwenCleo, less mature
- **VRAM:** ~2 GB
- **Verdict:** Good fallback, but outperformed by QwenCleo

### 3. QwenCleo-ASR (mohammedaly22/QwenCleo-ASR)
- **WER:** 19.85% overall, 20.75% code-switching
- **Strengths:** Purpose-built for Egyptian Arabic, handles code-switching, word-level timestamps via forced alignment
- **Weaknesses:** Larger model (1.7B params), requires ~4.5 GB VRAM
- **VRAM:** ~4.5 GB
- **License:** Apache-2.0
- **Verdict:** Best accuracy for Egyptian Arabic

## Decision

**Primary: QwenCleo-ASR** for all STT needs.

**Fallback: Metro-ASR Small** if QwenCleo has issues.

## Rationale

1. **Accuracy:** 19.85% WER is 2.4x better than Whisper and 33% better than Metro-ASR
2. **Code-switching:** 20.75% WER on mixed Arabic/English — critical for Kora's comedy scripts
3. **Egyptian-first:** Purpose-built for Egyptian dialect, not a general Arabic model
4. **Timestamps:** Forced alignment provides word-level timing for subtitles
5. **License:** Apache-2.0 (permissive, commercial use OK)
6. **Hardware fit:** RTX 5000 16GB handles 4.5 GB VRAM comfortably (leaves 11.5 GB for other engines)
7. **Lazy loading:** Model only loads on first use, no wasted GPU memory

## Consequences

- `QwenCleoSTTEngine` wired as default STT provider in `kora/engines/tts.py`
- `PlaceholderSTTEngine` remains for unit tests (no GPU needed)
- `pip install qwencleo-asr` required (or `pip install -e ".[stt]"`)
- VRAM budget updated: 4.5 GB allocated for STT in pipeline planning
- Subtitle generation can use word-level timestamps from forced alignment
- QC rule: transcript comparison uses QwenCleo output (19.85% WER baseline)
