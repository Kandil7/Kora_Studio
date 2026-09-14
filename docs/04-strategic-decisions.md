# 04 — Strategic Decisions

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

| ID | Decision | Status |
|---|---|---|
| SD-001 | Kora Comedy is umbrella brand | CONFIRMED |
| SD-002 | Kory is primary IP/moat | CONFIRMED |
| SD-003 | AI is production infrastructure | CONFIRMED |
| SD-004 | Local-first | CONFIRMED |
| SD-005 | Describe economics as low-variable-API-cost, not zero-cost | CONFIRMED |
| SD-006 | One primary engine per capability in MVP | CONFIRMED |
| SD-007 | Heavy GPU concurrency one by default | CONFIRMED/RECOMMENDED |
| SD-008 | Kora Studio is orchestrator | CONFIRMED |
| SD-009 | ComfyUI is provider/backend | CONFIRMED |
| SD-010 | Episode is primary production unit | CONFIRMED |
| SD-011 | Timeline JSON is render source of truth | CONFIRMED |
| SD-012 | Artifact registry mandatory | CONFIRMED |
| SD-013 | QC mandatory | CONFIRMED |
| SD-014 | Human approval before public publishing | CONFIRMED |
| SD-015 | SQLite first | CONFIRMED |
| SD-016 | Local job system first | CONFIRMED |
| SD-017 | FastAPI first | CONFIRMED |
| SD-018 | Character consistency over raw generation quality | CONFIRMED |
| SD-019 | Website/merch deferred | CONFIRMED |
| SD-020 | Analytics feeds ideation | CONFIRMED |

## Explicit anti-decisions
Do not introduce Kubernetes, distributed queues, multi-GPU assumptions, many simultaneous video engines, autonomous public publishing, hard-coded model names, giant Python environments, or giant non-idempotent installers without a new accepted decision.

## Change rule
A confirmed decision can change only with rationale, impact analysis, and an ADR when architectural.
