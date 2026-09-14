# ADR-002: Provider interfaces isolate volatile AI runtimes

**Status:** Accepted baseline
**Date:** 2026-09-14

## Decision
Provider interfaces isolate volatile AI runtimes.

## Context
Model APIs and runtimes change faster than Kora domain rules.

## Alternatives considered
Direct SDK calls throughout engines were rejected.

## Consequences
Adapters add structure but make validation and replacement controllable.

## Reversal conditions
A superseding ADR requires evidence, impact analysis and an explicit rollback/change plan.
