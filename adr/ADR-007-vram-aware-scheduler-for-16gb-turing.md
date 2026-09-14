# ADR-007: VRAM-aware scheduling with heavy GPU concurrency of one

**Status:** Accepted baseline
**Date:** 2026-09-14

## Decision
VRAM-aware scheduling with heavy GPU concurrency of one.

## Context
16 GB Turing is the hard resource ceiling.

## Alternatives considered
Unbounded GPU concurrency was rejected.

## Consequences
Throughput is traded for predictable stability.

## Reversal conditions
A superseding ADR requires evidence, impact analysis and an explicit rollback/change plan.
