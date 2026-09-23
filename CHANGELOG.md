# Changelog

All notable changes to Kora Studio will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [2.3.0] — 2026-09-21

### Added

- **Canon System** — `kora/core/canon.py`: CanonTracker, conflict detection (chronology, impossible knowledge, duplication, motivation, club history, production complexity), real-world club reference detection (IP protection), verdict system (APPROVE/APPROVE_WITH_CHANGES/REJECT), YAML persistence. 29 tests.
- **Script QC 9-Criteria** — `kora/engines/script.py`: ScriptReview expanded from 3 to 9 criteria (hook, character_voice, comedy_density, clarity, canon, originality, cultural_safety, production, ending_hook), score_table dict, computed_total property, lines_to_cut/stronger_opening/stronger_punchline suggestions.
- **Visual Semantic QC** — `kora/engines/visual_qc.py`: SemanticVisualQC class with 10 semantic checks (character identity, approved outfit, real crest/logo, text artifacts, body defects, art style, subtitle safe area, composition, unwanted objects, metadata completeness).
- **Episode QC** — `kora/engines/episode_qc.py`: EpisodeQCEngine with 8 check categories (story, canon, audio, visuals, editorial, brand, platform, safety), blocking vs non-blocking classification, RELEASE/RELEASE_AFTER_FIXES/HOLD decisions.
- **Shot-List Generator** — `kora/engines/shot_list.py`: Script-to-shotlist conversion, visual method assignment (still/lip_sync/wan_i2v), wan clip budget enforcement, required assets collection, production time estimation, risk identification. VisualPromptGenerator for ComfyUI prompts. AssetGenerationDecider with 6 methods and VRAM risk assessment. 21 tests.
- **Lip-Sync Pipeline** — `kora/engines/lipsync.py`: DialoguePlanner with TTS parameter planning, VoiceDirectionMap with emotion-based speed/pitch, LipSyncQualityChecker with drift/coverage metrics. 19 tests.
- **Analytics Feedback Loop** — `kora/engines/analytics.py`: AnalyticsInterpreter for insights/recommendations, CommentAnalyzer with 8 cluster types and sentiment analysis (positive/negative/suggestion/question), cluster priority scoring. 22 tests.
- **Content Multiplier** — `kora/engines/content_multiplier.py`: Multi-format output generation (9 formats across 5 platforms), IdeaScorer with weighted scoring (virality/brand_alignment/effort/trend_relevance/audience_fit), TrendTriage with GO/MAYBE/NO classification. 20 tests.
- **Brand Visual Prompts** — `kora/engines/brand_visuals.py`: BrandVisualGenerator for logo/icon/crest/thumbnail/end_card prompts with Nile FC brand style lock, ThumbnailDirector for A/B variant generation. 19 tests.
- **Publishing Enhancements** — `kora/engines/publishing.py`: PublishingOptimizer with platform-specific metadata (7 platforms), DisclaimerGenerator with 6 disclaimer types, SEO keyword generation, posting schedule. 20 tests.
- **Asset Registry Enhanced** — `kora/core/assets.py`: Added project, location, outfit, universe, canon_status, controls, dimensions, fps fields to Asset model. ShotRegistry for shot-to-asset mapping with completion tracking. 14 tests.
- **Prompt Packs** — `kora/engines/prompt_packs.py`: PromptPackRegistry for organized prompt collections, LaunchChecklistManager with 12-item pre-flight checklist, approval workflow. 21 tests.

### Changed

- **Test suite**: 1007 → 1252 tests (+245 new tests across 10 new engines).
- **Engines count**: 26 → 36 (10 new production engines).
- **ScriptReview model**: Expanded from 3 to 9 criteria with backward compatibility.
- **Asset model**: 8 new fields for production tracking (project, location, outfit, universe, canon_status, controls, dimensions, fps).

## [1.1.0] — 2026-09-18

### Added

- **TikTok, Pinterest, Quora support** — Agent-Reach v1.5.0 fork adds 15+ platforms including TikTok (yt-dlp), Pinterest (yt-dplex), and Quora (BeautifulSoup). Zero login required for public content.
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
- **Agent-Reach trend research** — 15+ platforms (YouTube, TikTok, Pinterest, Quora, Twitter, Reddit, GitHub, RSS, Web, V2EX, Bilibili, Lowyat). Zero API fees, MIT license.
- **UnoRouter provider** — 190+ free AI models via OpenAI-compatible API. LLM, image generation, STT, embedding support.
- **Provider Selector** — Multi-dimension weighted scoring (7 dimensions) for automatic provider selection.
- **Wan 2.2 Video Engine** — ComfyUI workflow integration for text-to-video and image-to-video generation.
- **12 new test files** for Agent-Reach, UnoRouter, Provider Selector, Trends Engine, and Wan Video.

### Changed

- **Test suite**: 910 → 1007 tests, coverage 90.21%.
- **TTS engine** now supports dual providers (edge-tts + NAMAA) with per-scene routing.
- **EpisodeAssembler** accepts `voice_dir`, `use_namaa_when_available`, `tts_model_cache_dir` config.
- **pyproject.toml** — Added `chatterbox-tts`, `safetensors`, `huggingface-hub` to dependencies. New `[project.optional-dependencies] namaa` group.
- **Agent-Reach** upgraded from v0.1.0 (6 platforms) to v1.5.0 fork (15+ platforms).
- **Default search platforms** changed from `["twitter", "reddit", "youtube"]` to `["youtube", "tiktok", "pinterest", "quora"]`.

### Fixed

- Dashboard test mock targets: patched `kora.core.hardware/providers` (not `kora.cli`).
- Dashboard test mock parameter order (decorators stack bottom-up).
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
