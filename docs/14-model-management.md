# 14 — Model Management

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Principle
Models are replaceable implementation details.

## Interfaces
`LLMProvider`, `TTSProvider`, `STTProvider` (QwenCleo-ASR), `VisualProvider`, `VideoProvider`, `LipSyncProvider`.

## Registry fields
`id, provider, source, revision, filename, runtime, requirements, target_architectures, expected_vram_class, benchmark_status, known_issues, license_notes, validated_at`.

## Status
`EXPERIMENTAL | VALIDATED | PRODUCTION | DEPRECATED | BLOCKED`

## Primary/fallback
Each capability may have one primary and one validated fallback.

## Selection order
Capability → Arabic/Egyptian suitability → quality/consistency → VRAM → reliability → speed → license/usage suitability.

## Updates
Register candidate → compatibility test → benchmark → Golden Episode comparison → license review → promote or block → preserve rollback.

## Current open area
Exact production model names/workflows are intentionally not frozen by this pack; they require target-hardware validation and current verification.
