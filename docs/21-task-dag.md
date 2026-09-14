# 21 — Task DAG

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

```text
M0
 ↓
Hardware
 ├──────────────→ Core CLI skeleton
 ↓
Local AI
 ↓
Creative Engines + Kory
 ↓
Golden Episode
 ↓
Artifact Contracts
 ↓
Jobs + SQLite Worker
 ↓
FastAPI
 ↓
Dashboard
 ↓
Publishing
 ↓
Analytics
 ↓
Learning/Memory
```

## Sequential blockers
Hardware before production model selection; tools before automation; Golden Episode before complex orchestration; QC before publishing automation; analytics before automated learning.

## Parallelizable
After hardware: docs, CLI scaffolding, DB schema design, Kory bible. After Golden Episode: dashboard, API, analytics schema, release automation.

## OpenCode rule
Blocked dependencies must be reported, not bypassed with invented behavior.
