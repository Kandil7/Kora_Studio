# ADR-012: Egyptian Arabic TTS Provider Selection

## Status
Accepted (updated 2026-09-18 — NAMAA added as voice cloning option)

## Context
OQ-002 asked which TTS option produces acceptable Egyptian Arabic speech for Kory's voice. The TTS pipeline is critical for converting scripts to audio for the golden episode.

## Options Evaluated

### 1. edge-tts (Microsoft Azure Neural TTS)
- **Voices:** ar-EG-SalmaNeural (female), ar-EG-ShakirNeural (male)
- **Cost:** Free, no API key required
- **Quality:** Good for development/testing, neural voice quality
- **Limitations:** MSA-leaning, not pure Egyptian dialect; no voice cloning
- **Setup:** `pip install edge-tts`, works immediately
- **Status:** ✅ Implemented as default TTS provider

### 2. VoiceTut-TTS (mohammedaly22/VoiceTut-TTS)
- **Data:** 380 hours Egyptian podcast speech
- **Voices:** 17 built-in studio voices + zero-shot cloning
- **Quality:** Egyptian-first, code-switching support, natural prosody
- **Cost:** Free, Apache 2.0, runs locally on GPU
- **Limitations:** Requires GPU (RTX 5000 compatible), ~2GB VRAM
- **Setup:** `pip install voicetut-tts` + OmniVoice
- **Status:** Not yet evaluated in code

### 3. NileTTS-XTTS (KickItLikeShika/NileTTS-XTTS)
- **Data:** 38 hours Egyptian Arabic
- **Quality:** 29.9% WER reduction vs base XTTS v2
- **Cost:** Free, Apache 2.0
- **Limitations:** 2 speaker voices, smaller dataset
- **Setup:** XTTS v2 fine-tune, requires Coqui TTS
- **Status:** Not yet evaluated in code

### 4. Chatterbox Egyptian Arabic (pre-NAMAA)
- **Quality:** Deep dialect learning, natural prosody
- **Cost:** Free, Apache 2.0
- **Limitations:** Single speaker, GPU required
- **Setup:** Chatterbox multilingual base
- **Status:** Superseded by NAMAA (option 5)

### 5. NAMAA-Egyptian-TTS (NAMAA-Space/NAMAA-Egyptian-TTS) ✅ NEW
- **Model:** Chatterbox Multilingual TTS, 535M params
- **License:** MIT
- **Data:** Egyptian Arabic fine-tune of Chatterbox Multilingual
- **Voice cloning:** Yes, via 10–30 sec reference audio (`audio_prompt_path`)
- **VRAM:** ~3 GB at inference
- **Quality:** Egyptian dialect-first, natural prosody, voice cloning
- **Limitations:** "ق" (qaf) sometimes mispronounced; numbers occasionally wrong
- **Setup:** `pip install chatterbox-tts safetensors huggingface-hub`
- **Status:** ✅ Implemented as optional TTS engine

## Decision

**Default: edge-tts** for development, testing, and characters without voice references.

**Voice cloning: NAMAA-Egyptian-TTS** for characters with voice reference WAVs in the Voice Bible.

**Fallback: edge-tts** when NAMAA is unavailable (chatterbox not installed, no GPU, or no voice reference).

### Routing Logic

```
Scene → character_id → VoiceBible.resolve_voice_for(id)
  ├── voice_reference exists → NamaaTTSEngine (Chatterbox, voice cloning)
  └── no voice_reference    → EdgeTTSEngine (Microsoft Neural, default voice)
```

## Rationale

- edge-tts unblocks development immediately with zero setup
- NAMAA provides voice cloning for character-specific voices (Kory, Kareem, etc.)
- The Voice Bible (`VoiceBible` class) maps character IDs to reference WAVs
- Per-scene routing means a single episode can mix cloned and default voices
- Both are free and open-source (edge-tts: free API, NAMAA: MIT)
- RTX 5000 16GB can run NAMAA (~3 GB) + Ollama (~5.5 GB) sequentially = ~8.5 GB

## Consequences

- `EdgeTTSEngine` wired as default provider in `TTSConfig`
- `NamaaTTSEngine` wired as optional engine, activated per-scene when character has voice reference
- `VoiceBible` class added to `kora/core/world_bible.py` for character→voice mapping
- `CharacterData.voice_reference` field added to world bible character schema
- Voice references stored in `projects/.kora/voices/<character_id>.wav`
- `TTSEngineFactory` routes provider→engine with safe fallback
- NAMAA requires `pip install kora-studio[namaa]` optional extra

## References

- `kora/engines/tts.py` — `NamaaTTSEngine`, `EdgeTTSEngine`, `TTSEngineFactory`
- `kora/providers/namaa.py` — `NamaaTTSProvider` (lazy Chatterbox loader)
- `kora/core/world_bible.py` — `VoiceBible`, `CharacterData.voice_reference`
- `kora/pipeline/assembler.py` — `EpisodeAssembler._generate_tts()` per-scene routing
- `docs/NAMAA-INTEGRATION.md` — Full integration guide
- `docs/VOICE-BIBLE.md` — Voice reference guide
