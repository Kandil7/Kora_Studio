# ADR-012: Egyptian Arabic TTS Provider Selection

## Status
Accepted

## Context
OQ-002 asked which TTS option produces acceptable Egyptian Arabic speech for Kory's voice. The TTS pipeline is critical for converting scripts to audio for the golden episode.

## Options Evaluated

### 1. edge-tts (Microsoft Azure Neural TTS)
- **Voices:** ar-EG-SalmaNeural (female), ar-EG-ShakirNeural (male)
- **Cost:** Free, no API key required
- **Quality:** Good for development/testing, neural voice quality
- **Limitations:** MSA-leaning, not pure Egyptian dialect; no voice cloning
- **Setup:** `pip install edge-tts`, works immediately

### 2. VoiceTut-TTS (mohammedaly22/VoiceTut-TTS)
- **Data:** 380 hours Egyptian podcast speech
- **Voices:** 17 built-in studio voices + zero-shot cloning
- **Quality:** Egyptian-first, code-switching support, natural prosody
- **Cost:** Free, Apache 2.0, runs locally on GPU
- **Limitations:** Requires GPU (RTX 5000 compatible), ~2GB VRAM
- **Setup:** `pip install voicetut-tts` + OmniVoice

### 3. NileTTS-XTTS (KickItLikeShika/NileTTS-XTTS)
- **Data:** 38 hours Egyptian Arabic
- **Quality:** 29.9% WER reduction vs base XTTS v2
- **Cost:** Free, Apache 2.0
- **Limitations:** 2 speaker voices, smaller dataset
- **Setup:** XTTS v2 fine-tune, requires Coqui TTS

### 4. Chatterbox Egyptian Arabic
- **Quality:** Deep dialect learning, natural prosody
- **Cost:** Free, Apache 2.0
- **Limitations:** Single speaker, GPU required
- **Setup:** Chatterbox multilingual base

## Decision

**Primary: edge-tts** for development and testing (immediate, free, no GPU).

**Production: VoiceTut-TTS** for golden episode and production quality (Egyptian-first, 17 voices, code-switching, zero-shot cloning).

**Fallback: NileTTS-XTTS** if VoiceTut-TTS has issues.

## Rationale
- edge-tts unblocks development immediately with zero setup
- VoiceTut-TTS is the strongest production option: Egyptian-first, 380 hours of data, 17 voices, code-switching, and zero-shot cloning for Kory's unique voice
- Both are free and open-source (Apache 2.0)
- RTX 5000 16GB can run VoiceTut-TTS (OmniVoice base is ~2GB)

## Consequences
- edge-tts wired as default provider in TTSConfig
- VoiceTut-TTS wired as production provider after golden episode validation
- Kory bible voice.speaker set to "ar-EG-ShakirNeural" for edge-tts
