# 05 — System Definition

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).
> Updated 2026-09-18: NAMAA voice cloning, QwenCleo STT.

## Definition
Kora Studio is an **episode-based, artifact-aware, local-first production operating system** coordinating deterministic software and probabilistic AI providers.

## Deterministic core
Configuration; job lifecycle; artifact paths; manifests; timeline; FFmpeg rendering; QC rules; state transitions; retry classification; publishing gates; logging; database records.

## Probabilistic layer
Research synthesis; ideation; script/comedy; image/video generation; voice (edge-tts + NAMAA voice cloning); speech-to-text (QwenCleo ASR); LipSync.

## Inputs
Brief, research, approved idea, character definitions, assets, provider/model configuration, workflow configuration, episode timeline, voice reference WAVs.

## Outputs
Script, audio (edge-tts or NAMAA-cloned), visual assets, motion, subtitles, timeline, render, thumbnails, QC report, manifest, publishing package, analytics records.

## Boundary
Kora Studio owns production orchestration and evidence. Providers own execution. Brand owns creative intent. Human operator owns final public publishing approval.

## Engine contract
Every engine exposes explicit input/output schemas, provider/model/workflow identity, metrics, failure classes, retry policy.

## Invariant
No downstream stage may depend on undocumented upstream side effects.
