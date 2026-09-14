# ADR-001: Modular monolith first

**Status:** Accepted baseline
**Date:** 2026-09-14

## Decision
Modular monolith first.

## Context
One operator and one constrained GPU do not justify distributed operational overhead.

## Alternatives considered
Microservices, queues and Kubernetes were deferred.

## Consequences
Lower complexity; later extraction may be needed if measured scale demands it.

## Reversal conditions
A superseding ADR requires evidence, impact analysis and an explicit rollback/change plan.
