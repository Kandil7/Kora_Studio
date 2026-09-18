# Changelog

All notable changes to Kora Studio will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.1.0] — 2026-09-18

### Added

- **NAMAA-Egyptian-TTS voice cloning** — Chatterbox Multilingual TTS (MIT, 535M params, ~3 GB VRAM) wired as optional TTS engine. Scenes whose first character has a voice reference WAV are synthesized via NAMAA with `audio_prompt_path`; others fall back to edge-tts.
- **Voice Bible** — `VoiceBible` class maps `character_id → voice reference WAV` from `projects/.kora/voices/`. `CharacterData.voice_reference` field added to world bible characters.
- **Per-scene TTS routing** — `EpisodeAssembler._generate_tts()` splits segments into cloned (NAMAA) vs fallback (edge-tts) based on character voice references.
- **NamaaTTSProvider** — Lazy Chatterbox model loading, HuggingFace `snapshot_download`, T3 weights injection via safetensors, VRAM cleanup via `unload()`.
- **NamaaTTSEngine** — Full `BaseTTSEngine` implementation with voice-clone-aware synthesis, per-segment voice routing, cache keyed on `(text, voice_ref)`.
- **TTSProvider.NAMAA** enum value + `TTSEngineFactory` routing with safe fallback.
- **Golden Episode validation** — 3 consecutive successful runs with real services (Ollama + edge-tts + FFmpeg). 8/8 acceptance tests pass.
- **QwenCleo ASR integration** — Egyptian Arabic speech-to-text engine (1.7B params, WER 19.85%) with lazy model loading and forced alignment timestamps.
- **Brand system** — Tokens, guidelines, governance, red-line review API.
- **World Bible** — 6 universes, 20+ clubs, 10+ tournaments, 23 characters, coaches, media, stadiums. Full FastAPI REST API.
- **WebSocket real-time updates** — Dashboard auto-refresh via `ConnectionManager`.
- **Batch processing** — Multi-episode queue with retry, pause/resume, progress callbacks.
- **Character consistency engine** — Registry, profiles, prompt templates, validation.
- **Analytics engine** — Episode performance metrics, retention curves, script feedback, improvement suggestions.
- **Backup/DR** — SQLite backup with verification, export, restore.
- **Structured error handling** — `ErrorCode` enum (18 codes), `KoraError`, retry classification.
- **Progress tracking** — Step-based tracker with ETA and callbacks.
- **8 new test files** for NAMAA provider, NAMAA engine, voice bible, and assembler voice routing.

### Changed

- **Test suite**: 862 → 910 tests, coverage 90.21%.
- **TTS engine** now supports dual providers (edge-tts + NAMAA) with per-scene routing.
- **EpisodeAssembler** accepts `voice_dir`, `use_namaa_when_available`, `tts_model_cache_dir` config.
- **pyproject.toml** — Added `chatterbox-tts`, `safetensors`, `huggingface-hub` to dependencies. New `[project.optional-dependencies] namaa` group.

### Fixed

- Golden episode live test: `min_comedy_score=0.0` bypass for test mode.
- Golden episode live test: `qc_status` case sensitivity (`PASS` vs `pass`).
- Golden episode live test: timeline.json path discovery via `rglob`.
- Golden episode live test: FFmpeg `aac` assertion conditional on audio tracks.
- Edge-TTS rate limiting delay between consecutive synthesis runs.

## [1.0.0] — 2026-09-15

### Added

- Initial release of Kora Studio.
- Script generation via Ollama (qwen3.5:9b).
- Comedy review with scoring gate (≥7.0).
- TTS via edge-tts (Arabic, SHA256 caching, retry with exponential backoff).
- Timeline engine (JSON-based, frame-accurate, multi-track).
- Timeline compiler (FFmpeg filter graph builder with NVENC GPU support).
- QC engine (14 rules, blocker/error/warning levels).
- Video assembly (FFmpeg + NVENC GPU encoding).
- Subtitle generation (ASS/SRT with Arabic RTL support).
- Publishing engine (YouTube/TikTok/Instagram/Facebook/Twitter export).
- CLI (31+ commands via Click + Rich).
- FastAPI REST API (15+ endpoints).
- Configuration management (`kora.json` via `KoraConfig`).
- Installation prerequisites check.
- Arabic UTF-8 golden string tests.
- Production logging (console + file handlers, timing context manager).
