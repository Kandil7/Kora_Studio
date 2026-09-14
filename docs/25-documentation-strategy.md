# 25 — Documentation Strategy

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

Docs are an operating layer, not post-hoc explanation.

## Before implementation
Read source of truth → classify change → inspect ADRs → define contract → define tests → implement.

## During implementation
Update docs for architecture changes, contract changes, discovered failure modes, production workflow promotion, model validation/deprecation, or assumption changes.

## After implementation
Leave implementation evidence, tests, documentation status and known limitations.

## ADR triggers
Architecture, dependencies, providers, data ownership, reliability/security, or expensive-to-reverse decisions.

## Experimental rule
Experimental behavior does not become production policy without benchmark, review, decision and documentation.

## Conflict rule
Code/document disagreement is a defect until resolved.
