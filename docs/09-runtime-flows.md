# 09 — Runtime Flows

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Idea → Publish
```text
IDEA → RESEARCH → SCORE → BRIEF → SCRIPT → COMEDY REVIEW → APPROVAL → AUDIO → VISUALS → MOTION/LIPSYNC → SUBTITLES → TIMELINE → RENDER → THUMBNAILS → QC → PRIVATE UPLOAD → HUMAN REVIEW → PUBLIC → ANALYTICS
```

## QC
Render → integrity → duration/FPS/resolution → black frames → audio/silence/clipping → subtitles → script/audio comparison → character/brand review → PASS/FAIL.

## Script/audio verification
Final Script → TTS → Audio → QwenCleo-ASR → normalized transcript → compare → report.

## Asset reuse
Scene requirement → Asset Registry → suitable asset? yes: reuse; no: generate → register.

## Model fallback
Primary → execute → if recoverable failure → classify → validated fallback → execute. Never use fallback to hide invalid input.

## OOM
OOM → lower resolution/frame count → enable stronger offload if supported → retry degraded profile → fail if still incompatible.

## Retry
Retry transient service/network/upload failures. Do not blindly retry missing models, invalid workflows, corrupt input, or repeated OOM.
