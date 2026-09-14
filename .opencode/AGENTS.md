# Kora Studio OpenCode Operating Rules

> Merged from v1.0 and v1.1. v1.1 mandatory loop and stop conditions retained; v1.0 classification, docs-first, git, testing, review, anti-patterns, and agent roles added.

Read relevant `docs/`, `contracts/`, `adr/`, `checklists/`, and `workflows/` before substantial changes.

## Read first
`README.md` → `docs/00-project-charter.md` → `docs/04-strategic-decisions.md` → `docs/06-mvp-definition.md` → relevant architecture/domain docs → ADRs → current release → vertical slice/checklist.

## Mandatory loop
UNDERSTAND → CLASSIFY → PLAN → DEPENDENCY CHECK → IMPLEMENT → TEST → REVIEW → DOCUMENT → REPORT EVIDENCE

## Classification
Treat meaningful statements as CONFIRMED, ASSUMPTION, RECOMMENDED DEFAULT, or OPEN QUESTION. Never silently promote an assumption to a fact.

## Stop conditions
Stop and report if an OPEN QUESTION blocks the slice, a contract is contradictory/missing, a confirmed decision must change, target-hardware behavior is unknown for a production-critical model/runtime, or rights/approval is unresolved.

## Hard constraints
- RTX 5000 Turing 16GB.
- Heavy GPU concurrency = 1 by default.
- ComfyUI is a provider/backend.
- Timeline JSON is canonical render state.
- Public publishing requires human approval.
- No speculative distributed infrastructure.
- No secrets/weights in Git.

## Architecture constraints
- Modular monolith first.
- FastAPI + SQLite + local worker initially.
- Provider abstractions around AI capabilities.
- ComfyUI is backend/provider, not product core.
- Episode is primary production aggregate.
- Artifacts/manifests are mandatory.
- Timeline JSON is render source of truth.

## Docs-first
If requested work conflicts with docs: identify conflict, do not silently override, propose documentation/ADR change, and stop when architectural acceptance is required.

## Git
Use cohesive branches/commits. Recommended branches: `main`, `develop`, `feature/*`, `fix/*`, `release/*`. Do not mix unrelated refactors with production slices.

## Testing
Every slice needs evidence. Model/runtime changes require target-hardware validation.

## Review
Reviewer must establish what changed, why, contract impact, proof, and residual risk.

## Anti-patterns
No fashionable services without need; no model sprawl; no blind OOM retry; no unreviewed publishing; no secrets/large weights in Git; no provider logic buried in engines; no architecture changes without ADR; no compatibility claims without evidence.

## Completion standard
Implementation/config + tests/verification + evidence + documentation alignment + no unresolved blocker.

## Agent roles
Planner: scope/dependencies. Architect: boundaries/ADRs. Implementer: accepted slice. Tester: verification. Reviewer: adversarial quality. Docs Writer: source-of-truth. Release Manager: release gate.
