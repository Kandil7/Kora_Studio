# 15 — Testing / Verification / QC

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Layers
- Unit: deterministic logic, schemas, state machine, scheduler, manifests, timeline.
- Integration: Ollama, ComfyUI, TTS, QwenCleo-ASR, FFmpeg, SQLite, worker.
- System: complete short episode.
- Manual: humor, Kory consistency, visual quality, rights risk, brand fit, publish readiness.

## Golden Episode
A small stable production fixture used for regression and model/workflow comparison.

## Mandatory QC
### File
Existence, readability, checksum/container where applicable.
### Video
Duration, FPS, resolution, black frames, corruption.
### Audio
Presence, duration, silence, clipping, voice/music balance.
### Subtitles
Presence, valid timing, Arabic shaping/rendering, major transcript mismatch.
### Script/audio
QwenCleo-ASR transcript compared with approved script.
### Brand
Character consistency, subtitle/visual identity, rights flags, metadata policy.

## Severity
`BLOCKER | ERROR | WARNING | INFO`

Blockers prevent publish readiness.

## Rule
Installation success is not production validation. Model/workflow production status requires target-hardware evidence.
