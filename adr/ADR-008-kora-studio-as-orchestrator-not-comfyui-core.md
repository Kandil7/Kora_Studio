# ADR-008: ComfyUI is backend, not domain core

**Status:** Accepted baseline
**Date:** 2026-09-14

## Decision
ComfyUI is backend, not domain core.

## Context
Workflow tooling is volatile; episode state must survive backend replacement.

## Alternatives considered
ComfyUI-owned orchestration/database was rejected.

## Consequences
Requires an adapter and registry.

## Reversal conditions
A superseding ADR requires evidence, impact analysis and an explicit rollback/change plan.
