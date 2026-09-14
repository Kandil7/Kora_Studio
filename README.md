# Kora Studio Operating Pack v1.1

**Status:** Execution Baseline | **Date:** 2026-09-14 | **Target:** OpenCode

**Hardware baseline:** NVIDIA Quadro RTX 5000 Laptop GPU — Turing — 16 GB VRAM

## Purpose
An executable operating/control layer for Kora Studio: decisions, architecture, contracts, benchmarks, workflows, QC, release gates and OpenCode behavior.

### Hierarchy
Kora Comedy → Kory (original IP) → Kora Studio (local-first production OS)

AI is production infrastructure, not the brand promise.

## v1.1 remediation
- Split the v1.0 monolith into selectively readable files.
- Replace boilerplate ADRs with decision-specific reasoning.
- Add first-class Arabic/Egyptian pipeline.
- Add ComfyUI lifecycle/workflow governance.
- Add machine-readable contracts.
- Add error taxonomy and benchmark protocol.
- Add backup/disaster recovery and cost tracking.
- Explicitly map releases → milestones → vertical slices.
- Strengthen OpenCode control rules.
- Extract all 20 core documents (00-27) as individual files.
- Extract 6 agent definitions into `.opencode/agents/`.

## Read first
`.opencode/AGENTS.md` → `docs/00-project-charter.md` → `docs/04-strategic-decisions.md` → `docs/06-mvp-definition.md` → relevant architecture/domain docs → ADRs → current release → vertical slice/checklist.

## Confidence labels
CONFIRMED | ASSUMPTION | RECOMMENDED DEFAULT | OPEN QUESTION | EVIDENCE-BACKED | BLOCKED

## Non-negotiables
1. RTX 5000 Turing 16 GB is the hard baseline.
2. Heavy GPU concurrency defaults to 1.
3. Kora Studio owns domain state, contracts, scheduling and artifacts.
4. ComfyUI is an execution backend/provider.
5. Models are registry-managed and replaceable.
6. Timeline JSON is render source-of-truth.
7. Every production episode has a manifest.
8. QC and human approval precede public publishing.
9. No speculative distributed infrastructure.
10. No secrets or model weights in Git.

## First execution path
Operating Pack accepted → `kora doctor` → hardware/runtime fingerprint → benchmark harness → model/workflow registry → Golden Episode → evidence-backed promotion.
