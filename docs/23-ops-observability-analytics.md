# 23 — Operations / Observability / Analytics

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Logs
Timestamp, level, episode_id, job_id, engine, provider, model, workflow, status, duration, VRAM peak when measurable, error code.

## Health checks
Kora API, SQLite, Ollama, ComfyUI, FFmpeg, Whisper, TTS, GPU, storage.

## Job tracking
Queued, started, completed, failed, retry, duration, resource class.

## Cost philosophy
Local-first is not free. Track GPU hours, electricity estimate, storage, network, external API use, model downloads, and human time when useful.

## Content analytics
Platform, format, pillar, hook, character, duration, thumbnail variant, publish time, impressions, views, CTR, retention, watch time, likes, comments, shares, subscriber gain.

## Operational dashboard
GPU, queue, active job, episode state, QC failures, artifact completeness, releases, analytics snapshots.

## Incident categories
`INFRA, GPU, MODEL, WORKFLOW, AUDIO, VIDEO, QC, PUBLISHING, DATA`.
