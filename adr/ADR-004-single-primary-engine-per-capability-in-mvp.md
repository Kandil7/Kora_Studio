# ADR-004: One primary validated engine plus fallback

**Status:** Accepted baseline
**Date:** 2026-09-14

## Decision
One primary validated engine plus fallback.

## Context
Model/tool sprawl increases VRAM pressure, testing cost and operator burden.

## Alternatives considered
Installing every candidate was rejected.

## Consequences
Production has fewer choices but stronger reproducibility.

## Reversal conditions
A superseding ADR requires evidence, impact analysis and an explicit rollback/change plan.
