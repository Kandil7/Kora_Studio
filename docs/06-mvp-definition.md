# 06 — MVP Definition

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Objective
Prove one short Kora Comedy episode can be produced reliably on RTX 5000 Turing 16 GB.

## In scope
- Windows + WSL2 baseline (recommended).
- Python, FFmpeg, Ollama, ComfyUI, Whisper, one validated TTS path.
- Hardware detection and GPU lock/scheduler.
- Kora CLI, SQLite, local worker, basic FastAPI.
- Idea/brief/script/comedy review.
- Kory asset reuse.
- One image workflow and one short-motion/video workflow.
- TTS, Whisper verification, Arabic subtitles.
- LipSync if validated.
- Timeline JSON, FFmpeg render, thumbnails, QC, manifest.
- Private upload boundary and human approval.
- Basic analytics schema.

## Out of scope
Kubernetes, distributed queues, cloud rendering, many competing models, autonomous public publishing, advanced recommendation ML, full multi-platform social automation, website/merch systems, complex vector infrastructure before needed.

## First working pipeline
```text
IDEA → BRIEF → SCRIPT → COMEDY REVIEW → APPROVE → VOICE → VISUALS → MOTION/LIPSYNC → SUBTITLES → TIMELINE → RENDER → THUMBNAIL → QC → PRIVATE UPLOAD → HUMAN REVIEW
```

## Hardware policy
Heavy GPU concurrency one; BALANCED default; OOM triggers degradation; short clips + compositing preferred; reuse Kory assets before generation.

## Overengineering test
A component is presumptively overengineering if it does not improve the Golden Episode, adds distributed state without a real bottleneck, duplicates an abstraction, or exists only for hypothetical scale.

## Exit criteria
`kora doctor` passes; Golden Episode completes; expected artifacts exist; manifest is complete; QC passes; failure/retry behavior is demonstrated; private publishing boundary works; pipeline can be repeated without rebuilding it manually.
