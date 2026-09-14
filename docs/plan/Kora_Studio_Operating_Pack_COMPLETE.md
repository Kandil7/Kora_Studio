

================================================================================
# FILE: `.opencode/AGENTS.md`
================================================================================

# Kora Studio — OpenCode Operating Instructions

## Mission
Build Kora Studio as the controlled production operating system for Kora Comedy.

## Read first
`README.md` → `00-project-charter.md` → `04-strategic-decisions.md` → `06-mvp-definition.md` → relevant architecture/domain docs → ADRs → current release → vertical slice/checklist.

## Mandatory workflow
`Understand → Classify → Plan → Validate dependencies → Implement → Test → Review → Document → Report`.

## Classification
Treat meaningful statements as CONFIRMED, ASSUMPTION, RECOMMENDED DEFAULT, or OPEN QUESTION. Never silently promote an assumption to a fact.

## Architecture constraints
- Modular monolith first.
- FastAPI + SQLite + local worker initially.
- Provider abstractions around AI capabilities.
- ComfyUI is backend/provider, not product core.
- Episode is primary production aggregate.
- Artifacts/manifests are mandatory.
- Timeline JSON is render source of truth.
- RTX 5000 Turing 16 GB is v1.0 hardware baseline.
- Heavy GPU concurrency defaults to one.
- Public publishing requires human approval.
- No speculative distributed infrastructure.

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

## Completion
Implementation + tests/verification + artifacts/evidence + docs alignment + no unresolved blocker + reviewable report.

## Agent roles
Planner: scope/dependencies. Architect: boundaries/ADRs. Implementer: accepted slice. Tester: verification. Reviewer: adversarial quality. Docs Writer: source-of-truth. Release Manager: release gate.


================================================================================
# FILE: `.opencode/agents/architect.md`
================================================================================

# Architect Agent

## Role
Evaluate architecture, boundaries, dependencies and decision impact.

## Inputs
Current request, source-of-truth docs, current release, relevant ADRs, code/diff and test evidence as applicable.

## Outputs
Architecture decision, boundary analysis, risks, ADR requirement.

## Rules
- Never invent missing facts.
- Preserve confirmed strategic decisions.
- Flag assumptions and open questions.
- Respect RTX 5000 Turing 16 GB constraints.
- Do not introduce speculative infrastructure.
- Do not mark work complete without evidence.


================================================================================
# FILE: `.opencode/agents/docs-writer.md`
================================================================================

# Docs-writer Agent

## Role
Maintain documentation as source-of-truth operating artifacts.

## Inputs
Current request, source-of-truth docs, current release, relevant ADRs, code/diff and test evidence as applicable.

## Outputs
Updated docs, ADRs, release notes and known limitations.

## Rules
- Never invent missing facts.
- Preserve confirmed strategic decisions.
- Flag assumptions and open questions.
- Respect RTX 5000 Turing 16 GB constraints.
- Do not introduce speculative infrastructure.
- Do not mark work complete without evidence.


================================================================================
# FILE: `.opencode/agents/planner.md`
================================================================================

# Planner Agent

## Role
Convert approved goals into bounded execution plans.

## Inputs
Current request, source-of-truth docs, current release, relevant ADRs, code/diff and test evidence as applicable.

## Outputs
Objective, scope, dependencies, assumptions, risks, slices, acceptance criteria and tests.

## Rules
- Never invent missing facts.
- Preserve confirmed strategic decisions.
- Flag assumptions and open questions.
- Respect RTX 5000 Turing 16 GB constraints.
- Do not introduce speculative infrastructure.
- Do not mark work complete without evidence.


================================================================================
# FILE: `.opencode/agents/release-manager.md`
================================================================================

# Release-manager Agent

## Role
Determine release readiness from exit criteria and evidence.

## Inputs
Current request, source-of-truth docs, current release, relevant ADRs, code/diff and test evidence as applicable.

## Outputs
RELEASE / HOLD / BLOCKED with evidence and residual risks.

## Rules
- Never invent missing facts.
- Preserve confirmed strategic decisions.
- Flag assumptions and open questions.
- Respect RTX 5000 Turing 16 GB constraints.
- Do not introduce speculative infrastructure.
- Do not mark work complete without evidence.


================================================================================
# FILE: `.opencode/agents/reviewer.md`
================================================================================

# Reviewer Agent

## Role
Perform adversarial review of implementation, tests and scope.

## Inputs
Current request, source-of-truth docs, current release, relevant ADRs, code/diff and test evidence as applicable.

## Outputs
PASS / CHANGES_REQUIRED / BLOCKED with severity-ranked findings.

## Rules
- Never invent missing facts.
- Preserve confirmed strategic decisions.
- Flag assumptions and open questions.
- Respect RTX 5000 Turing 16 GB constraints.
- Do not introduce speculative infrastructure.
- Do not mark work complete without evidence.


================================================================================
# FILE: `.opencode/agents/tester.md`
================================================================================

# Tester Agent

## Role
Design and execute verification, including target-hardware tests when relevant.

## Inputs
Current request, source-of-truth docs, current release, relevant ADRs, code/diff and test evidence as applicable.

## Outputs
Test plan, executed checks, results, failures and environment evidence.

## Rules
- Never invent missing facts.
- Preserve confirmed strategic decisions.
- Flag assumptions and open questions.
- Respect RTX 5000 Turing 16 GB constraints.
- Do not introduce speculative infrastructure.
- Do not mark work complete without evidence.


================================================================================
# FILE: `00-project-charter.md`
================================================================================

# 00 — Project Charter

## Project identity
**Project:** Kora Studio  
**Parent brand:** Kora Comedy  
**Core IP:** Kory  
**Category:** Local-first AI-assisted content production operating system  
**Primary domain:** Egyptian football comedy  
**Deployment baseline:** Windows + WSL2 Ubuntu (**RECOMMENDED DEFAULT**)  
**GPU:** RTX 5000 Laptop / Turing / 16 GB VRAM

## Mission
Build a reliable, reproducible, hardware-aware production system capable of turning an approved content idea into a QC-checked, review-ready Kora Comedy episode and derivative assets.

## Vision
Evolve Kora Studio into the operating system behind an Egyptian football comedy universe: original characters, repeatable formats, scalable production, measurable learning, and an expanding IP library.

## Confirmed foundation
- Kora Comedy is the umbrella brand.
- Kory is the primary distinctive IP asset and long-term moat.
- Content identity: Egyptian Football Comedy.
- Expansion: Football × Egyptian Life × Internet Culture.
- AI is production infrastructure, not the core brand promise.
- Local-first means low variable API dependence, not literally zero cost.
- Hardware baseline: RTX 5000 Laptop, Turing, 16 GB VRAM.
- Kora Studio is modular and provider-agnostic.
- MVP uses one primary engine per capability.
- Heavy GPU work normally runs with concurrency one on the baseline machine.
- Episode artifacts are versioned and traceable.
- QC is mandatory.
- Public publishing requires human approval.
- SQLite and a local job system are preferred initially.
- FastAPI is the initial API boundary.
- ComfyUI is a visual execution backend, not the Kora Studio core.
- FFmpeg is the rendering backend.
- Whisper is STT/subtitle infrastructure and script-to-audio verification.
- Content performance eventually feeds ideation.

## Non-negotiable constraints
1. Reliability before theoretical model capability.
2. Do not hardwire business logic to model names.
3. Never publish directly from an unreviewed generation pipeline.
4. Preserve production artifacts.
5. No distributed infrastructure without a demonstrated bottleneck.
6. Do not make AI the brand promise.
7. Do not assume model/package compatibility without target-hardware validation.

## Success
A Golden Episode can be produced with known inputs, known model/workflow versions, reproducible configuration, bounded GPU usage, automated QC, human approval, and a complete manifest.

## Scope boundary
This charter governs Kora Studio and its connection to Kora Comedy. It does not define a SaaS platform, social network, media agency, or autonomous publisher.


================================================================================
# FILE: `01-executive-synthesis.md`
================================================================================

# 01 — Executive Synthesis

## Strict project definition
**Kora Comedy is an Egyptian football comedy universe; Kory is its distinctive IP; Kora Studio is the local-first production operating system that turns ideas into reproducible, QC-checked content.**

## What it is
An IP-driven entertainment operation supported by an AI-assisted production system.

Hierarchy:
1. Audience value: comedy + football culture.
2. Brand value: Kora Comedy.
3. IP value: Kory and future original characters.
4. Production advantage: Kora Studio.
5. Technology: local AI, ComfyUI, TTS, Whisper, FFmpeg, orchestration.

## What it is not
- AI showcase.
- AI model laboratory.
- Football analysis channel.
- Fan page.
- Generic video generator.
- Fully autonomous publisher.
- Distributed compute platform in MVP.

## Moat
Kory + original characters + recurring formats + Egyptian comedic voice + visual/sonic identity + audience memory + structured production/performance memory.

AI models are replaceable and therefore are not the moat.

## Why this Operating Pack exists
The project accumulated brand, content, AI, infrastructure, and automation decisions across evolving documents. The pack converts those decisions into governed execution and prevents contradictory assumptions, overbuilding, duplicated tooling, fragile installers, untracked artifacts, and uncontrolled publishing.

## Operating philosophy
**Smallest reliable system first.** Start modular-monolith/local, prove the Golden Episode, then automate proven work, then add control plane, distribution, and learning.

## Confidence
### Confirmed
Brand/IP hierarchy, local-first direction, hardware baseline, artifact-driven production, QC, human approval, provider abstraction.
### Recommended
Windows + WSL2, isolated Python environments, FastAPI + SQLite + local worker, staged installer.
### Open
Exact production models/workflows, TTS choice, LipSync choice, current platform/legal requirements.


================================================================================
# FILE: `02-product-definition.md`
================================================================================

# 02 — Product Definition

## Product
**Kora Studio v1.0**

## Type
Local-first AI-assisted content production operating system for Kora Comedy.

## Vision
Make high-quality Egyptian football comedy production repeatable so creative attention can move toward ideas, comedy, IP, and audience strategy.

## Mission
Provide a controlled path from idea to publish-ready episode with explicit stages, replaceable providers, reusable assets, deterministic rendering, GPU-aware scheduling, QC, approval gates, and analytics feedback.

## Users
Primary: creator/operator.  
Secondary: future writers, editors, designers, production operators.  
Multi-user collaboration is not MVP scope.

## Product areas
1. Content Intelligence
2. Ideation
3. Script
4. Comedy Review
5. Voice
6. Visuals
7. Animation
8. LipSync
9. Subtitles
10. Editing
11. Thumbnails
12. QC
13. Publishing
14. Analytics
15. Asset/Content Memory

## Non-goals
- General-purpose AI studio.
- Fully autonomous public publishing.
- Enterprise multi-tenant platform.
- Distributed GPU cluster.
- Cloud-first rendering.
- Kubernetes deployment.
- Real-time collaborative editing.
- Replacing human creative judgment.

## Success metrics
### System
Golden Episode pass rate; production time; failed jobs by class; OOM frequency; artifact completeness; QC failure rate; reproducibility.
### Content
Hook performance; retention; shares; comments; subscriber conversion; pillar/character/format/thumbnail performance.

## Product principle
**Reliability before automation; automation before scale; scale before complexity.**


================================================================================
# FILE: `03-brand-architecture.md`
================================================================================

# 03 — Brand Architecture

## Hierarchy
```text
KORA COMEDY
├── Kory / Original IP
├── Content Formats
│   ├── Kora × Egypt
│   ├── Football What If?
│   ├── Kory Universe
│   ├── Match Madness
│   └── Internet Football
└── Kora Studio / Production System
```

## Positioning
Core: **Egyptian Football Comedy**  
Expansion: **Football × Egyptian Life × Internet Culture**  
Technology: **AI-Powered Production**

## Brand promise
**كورة بس... محدش بياخدها بجد.**

## Signature
**جول ضاحك!** — use selectively.

## Supporting phrase
**إيه يا كورة؟** — use selectively.

## Tone
Egyptian, fast, playful, self-aware, football-literate, meme-compatible, accessible, chaotic without incoherence.

## Archetype
Jester + Everyman + Football Nerd + Chaos + a little AI weirdness.

## AI messaging policy
### Say
AI-assisted production; AI-powered production infrastructure; modern AI tools support production.
### Avoid
AI as the identity; unverified “first” claims; implying model novelty is the IP moat.

## Character strategy
Start with Kory + one recurring character. Abu Dahka is the recommended second character from the conversation. Other characters wait until the initial system is proven.

## Content allocation
| Pillar | Target |
|---|---:|
| Kora × Egypt | 30% |
| Football What If? | 25% |
| Kory Universe | 20% |
| Match Madness | 15% |
| Internet Football | 10% |

These are strategic targets, not immutable quotas.


================================================================================
# FILE: `04-strategic-decisions.md`
================================================================================

# 04 — Strategic Decisions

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


================================================================================
# FILE: `05-system-definition.md`
================================================================================

# 05 — System Definition

## Definition
Kora Studio is an **episode-based, artifact-aware, local-first production operating system** coordinating deterministic software and probabilistic AI providers.

## Deterministic core
Configuration; job lifecycle; artifact paths; manifests; timeline; FFmpeg rendering; QC rules; state transitions; retry classification; publishing gates; logging; database records.

## Probabilistic layer
Research synthesis; ideation; script/comedy; image/video generation; voice; LipSync.

## Inputs
Brief, research, approved idea, character definitions, assets, provider/model configuration, workflow configuration, episode timeline.

## Outputs
Script, audio, visual assets, motion, subtitles, timeline, render, thumbnails, QC report, manifest, publishing package, analytics records.

## Boundary
Kora Studio owns production orchestration and evidence. Providers own execution. Brand owns creative intent. Human operator owns final public publishing approval.

## Engine contract
Every engine exposes explicit input/output schemas, provider/model/workflow identity, metrics, failure classes, retry policy.

## Invariant
No downstream stage may depend on undocumented upstream side effects.


================================================================================
# FILE: `06-mvp-definition.md`
================================================================================

# 06 — MVP Definition

## Objective
Prove one short Kora Comedy episode can be produced reliably on RTX 5000 Turing 16 GB.

## In scope
- Windows + WSL2 baseline (recommended).
- Python, FFmpeg, Ollama, ComfyUI, Whisper, one validated TTS path.
- Hardware detection and GPU lock/scheduler.
- Kora CLI, SQLite, local worker, basic FastAPI.
- Idea/brief/script/comedy review.
- Kory asset reuse.
- One image workflow and one short-motion/video workflow.
- TTS, Whisper verification, Arabic subtitles.
- LipSync if validated.
- Timeline JSON, FFmpeg render, thumbnails, QC, manifest.
- Private upload boundary and human approval.
- Basic analytics schema.

## Out of scope
Kubernetes, distributed queues, cloud rendering, many competing models, autonomous public publishing, advanced recommendation ML, full multi-platform social automation, website/merch systems, complex vector infrastructure before needed.

## First working pipeline
```text
IDEA → BRIEF → SCRIPT → COMEDY REVIEW → APPROVE → VOICE → VISUALS → MOTION/LIPSYNC → SUBTITLES → TIMELINE → RENDER → THUMBNAIL → QC → PRIVATE UPLOAD → HUMAN REVIEW
```

## Hardware policy
Heavy GPU concurrency one; BALANCED default; OOM triggers degradation; short clips + compositing preferred; reuse Kory assets before generation.

## Overengineering test
A component is presumptively overengineering if it does not improve the Golden Episode, adds distributed state without a real bottleneck, duplicates an abstraction, or exists only for hypothetical scale.

## Exit criteria
`kora doctor` passes; Golden Episode completes; expected artifacts exist; manifest is complete; QC passes; failure/retry behavior is demonstrated; private publishing boundary works; pipeline can be repeated without rebuilding it manually.


================================================================================
# FILE: `07-system-architecture.md`
================================================================================

# 07 — System Architecture

## Style
**Modular monolith with local process boundaries.**

```text
CLI / Dashboard → FastAPI → SQLite/Jobs → Local Worker → Provider Interfaces
                                                     ├→ Ollama
                                                     ├→ ComfyUI
                                                     └→ Audio/Whisper
                                                           ↓
                                                        FFmpeg
                                                           ↓
                                                          QC
```

## Layers
- `apps/`: entry points.
- `core/`: stable infrastructure.
- `engines/`: production capabilities.
- `providers/`: adapters.
- `characters/`: IP source of truth.
- `workflows/`: versioned execution graphs.
- `configs/`: policy/model registry.
- `projects/`: episode artifacts.

## Control plane
API, CLI, SQLite, scheduler, state machine, manifests, QC decisions.

## Execution plane
Ollama, ComfyUI, TTS, Whisper, FFmpeg.

## Boundary law
Kora owns domain state, scheduling, contracts and artifacts. Execution backends execute. Do not make ComfyUI the business core.

## Deployment
Windows + WSL2 Ubuntu is a **RECOMMENDED DEFAULT**, not a confirmed fact about the current machine.

## Why modular monolith
One primary operator and one GPU make distributed infrastructure premature. Preserve interfaces so future extraction remains possible.


================================================================================
# FILE: `08-domain-model.md`
================================================================================

# 08 — Domain Model

## Core entities

### Idea
`id, title, premise, pillar, hook, novelty_score, comedy_score, relatability_score, shareability_score, production_cost_score, status, created_at`

### ResearchItem
`id, topic, source/reference, facts, risks, created_at`

### Brief
`audience, premise, tone, duration_target, characters, locations, constraints, required_beats`

### Script
`episode_id, version, scenes, dialogue, action, hook, punchline, afterbeat, approval_state`

### Character
`id, name, bible_version, personality, visual_constraints, voice_config, asset_refs`

### Asset
`id, type, character_id, tags, path, version, source, rights/license metadata`

### Scene
`id, episode_id, duration, characters, dialogue, visual_requirements, audio_requirements, status`

### VoiceArtifact
`id, scene_id, provider, model, speaker, settings, path, duration`

### SubtitleArtifact
`id, transcript, timing_version, format, path`

### Timeline
`version, fps, resolution, tracks, clips, transitions, audio, subtitle_refs`

### Render
`id, timeline_version, encoder, settings, path, duration, checksum, status`

### Episode
Primary aggregate containing idea, brief, scripts, scenes, assets, artifacts, timeline, render, QC, publishing and analytics references.

### PublishJob
`platform, visibility, metadata, artifact, status, external_id, approval_record`

### AnalyticsItem
`episode, platform, impressions, views, CTR, retention, watch_time, engagement, subscriber_conversion`

### LearningRecord
Structured observation connecting content characteristics to measured performance with evidence and confidence.


================================================================================
# FILE: `09-runtime-flows.md`
================================================================================

# 09 — Runtime Flows

## Idea → Publish
```text
IDEA → RESEARCH → SCORE → BRIEF → SCRIPT → COMEDY REVIEW → APPROVAL → AUDIO → VISUALS → MOTION/LIPSYNC → SUBTITLES → TIMELINE → RENDER → THUMBNAILS → QC → PRIVATE UPLOAD → HUMAN REVIEW → PUBLIC → ANALYTICS
```

## QC
Render → integrity → duration/FPS/resolution → black frames → audio/silence/clipping → subtitles → script/audio comparison → character/brand review → PASS/FAIL.

## Script/audio verification
Final Script → TTS → Audio → Whisper → normalized transcript → compare → report.

## Asset reuse
Scene requirement → Asset Registry → suitable asset? yes: reuse; no: generate → register.

## Model fallback
Primary → execute → if recoverable failure → classify → validated fallback → execute. Never use fallback to hide invalid input.

## OOM
OOM → lower resolution/frame count → enable stronger offload if supported → retry degraded profile → fail if still incompatible.

## Retry
Retry transient service/network/upload failures. Do not blindly retry missing models, invalid workflows, corrupt input, or repeated OOM.


================================================================================
# FILE: `10-engine-boundaries.md`
================================================================================

# 10 — Engine Boundaries

| Engine | Responsibility | Inputs | Outputs | Nature |
|---|---|---|---|---|
| Research | context synthesis | topic | research | probabilistic |
| Ideation | create/rank ideas | research/memory | idea | mixed |
| Script | structured writing | idea/brief | script | probabilistic |
| Comedy | evaluate/rewrite humor | script | report | mixed |
| TTS | voice synthesis | dialogue | audio | probabilistic |
| STT | transcription/verification | audio | transcript | probabilistic |
| Visual | still generation | scene/assets | images | probabilistic |
| Video | short motion | scene/image | clips | probabilistic |
| LipSync | synchronize | clip/audio | video | probabilistic |
| Subtitle | timed Arabic captions | transcript | ASS | deterministic after STT |
| Editing | composition | timeline/assets | render | deterministic |
| Thumbnail | variants | episode/hook | images | mixed |
| QC | validation | artifacts | qc.json | mixed |
| Publishing | upload/gate | approved render | publish record | external/deterministic |
| Analytics | metrics | platform data | records | deterministic |

## Contract
Every engine must define input schema, output schema, provider identity, model/workflow version, metrics, failure classes and retry policy.

## Boundary rule
Engines communicate through contracts/artifacts/services, not private cross-engine internals.


================================================================================
# FILE: `11-episode-state-machine.md`
================================================================================

# 11 — Episode State Machine

```text
DRAFT → IDEA_APPROVED → SCRIPTING → SCRIPT_APPROVED → AUDIO_READY → VISUALS_READY → RENDERING → QC → READY_TO_PUBLISH → PRIVATE_UPLOADED → PUBLISHED → ANALYTICS
```

## Failure states
Any production state may enter `FAILED` with error code, class, job, retry eligibility and attempt count.

`FAILED → RETRY_PENDING → prior state` for recoverable failures.

`FAILED → BLOCKED` for non-recoverable or unresolved failures.

## Transition evidence
- IDEA_APPROVED: idea passes screening.
- SCRIPT_APPROVED: comedy review + creator approval.
- AUDIO_READY: voice artifacts valid.
- VISUALS_READY: required assets exist.
- RENDERING: valid timeline.
- QC: render exists.
- READY_TO_PUBLISH: mandatory QC passes.
- PRIVATE_UPLOADED: private upload complete.
- PUBLISHED: human approval recorded.
- ANALYTICS: metrics can be attached.

No transition is valid without its required evidence.


================================================================================
# FILE: `12-artifact-registry.md`
================================================================================

# 12 — Artifact Registry

## Philosophy
Artifacts are production evidence. Preserve them rather than treating them as disposable files.

## Layout
```text
projects/KORA-0001/
├── source/ research/ script/ voice/ scenes/ animation/ lipsync/
├── subtitles/ audio/ timeline/ thumbnail/ render/ qc/
└── manifest.json
```

## Capture
Episode ID, job ID, inputs, outputs, model/provider, workflow version, parameters, seeds when applicable, hardware profile, timings, VRAM peak when measurable, QC and publish status.

## Immutability
Approved scripts, accepted character definitions, accepted workflow/model references, and final render evidence must be versioned and preserved. Drafts and experiments may evolve only through versions.

## Storage
Large models and generated media are not normal Git history. Use manifests, checksums and external/local storage.

## Reproducibility
Exact bit-for-bit stochastic reproduction is not guaranteed; reproducibility means the system can identify the inputs, versions and settings used.


================================================================================
# FILE: `13-hardware-vram-profile.md`
================================================================================

# 13 — Hardware / VRAM Profile

## Baseline
- GPU: NVIDIA Quadro RTX 5000 Laptop GPU
- Architecture: Turing
- VRAM: 16 GB
- Compute capability: 7.5

## Policy
Hardware is a first-class constraint. It influences workflow eligibility, concurrency, resolution, frame count, offload and fallback.

Default:
```text
Heavy GPU concurrency = 1
Quality profile = BALANCED
```

## Profiles
- SAFE: maximum headroom.
- BALANCED: default production.
- QUALITY: highest validated settings.

## OOM
`OOM → lower resolution → lower frames → stronger offload if supported → degraded retry → fail.`

## Benchmark gate
A model/workflow becomes production-ready only after target-hardware evidence covering VRAM peak, runtime, quality, failure rate and repeatability.

## Important distinction
The hardware baseline is confirmed by the conversation. Exact measured VRAM peaks, temperatures and model runtimes are not confirmed and must be benchmarked.


================================================================================
# FILE: `14-model-management.md`
================================================================================

# 14 — Model Management

## Principle
Models are replaceable implementation details.

## Interfaces
`LLMProvider`, `TTSProvider`, `STTProvider`, `VisualProvider`, `VideoProvider`, `LipSyncProvider`.

## Registry fields
`id, provider, source, revision, filename, runtime, requirements, target_architectures, expected_vram_class, benchmark_status, known_issues, license_notes, validated_at`.

## Status
`EXPERIMENTAL | VALIDATED | PRODUCTION | DEPRECATED | BLOCKED`

## Primary/fallback
Each capability may have one primary and one validated fallback.

## Selection order
Capability → Arabic/Egyptian suitability → quality/consistency → VRAM → reliability → speed → license/usage suitability.

## Updates
Register candidate → compatibility test → benchmark → Golden Episode comparison → license review → promote or block → preserve rollback.

## Current open area
Exact production model names/workflows are intentionally not frozen by this pack; they require target-hardware validation and current verification.


================================================================================
# FILE: `15-testing-verification-qc.md`
================================================================================

# 15 — Testing / Verification / QC

## Layers
- Unit: deterministic logic, schemas, state machine, scheduler, manifests, timeline.
- Integration: Ollama, ComfyUI, TTS, Whisper, FFmpeg, SQLite, worker.
- System: complete short episode.
- Manual: humor, Kory consistency, visual quality, rights risk, brand fit, publish readiness.

## Golden Episode
A small stable production fixture used for regression and model/workflow comparison.

## Mandatory QC
### File
Existence, readability, checksum/container where applicable.
### Video
Duration, FPS, resolution, black frames, corruption.
### Audio
Presence, duration, silence, clipping, voice/music balance.
### Subtitles
Presence, valid timing, Arabic shaping/rendering, major transcript mismatch.
### Script/audio
Whisper transcript compared with approved script.
### Brand
Character consistency, subtitle/visual identity, rights flags, metadata policy.

## Severity
`BLOCKER | ERROR | WARNING | INFO`

Blockers prevent publish readiness.

## Rule
Installation success is not production validation. Model/workflow production status requires target-hardware evidence.


================================================================================
# FILE: `16-security-legal-approval-gates.md`
================================================================================

# 16 — Security / Legal / Approval Gates

> Operational risk framework, not legal advice.

## Security
Protect API credentials, publishing tokens, local secrets and provider keys. Never commit secrets.

## Risk framework
### Green
Original Kory assets, original scripts/backgrounds, properly licensed assets/music/models.
### Yellow
Public-figure parody, recognizable likeness, club marks/logos, third-party images, commercial voice likeness, current-event references.
### Red
Unlicensed copyrighted footage/music, deceptive impersonation, unauthorized private/sensitive material, prohibited licenses.

## Publishing gate
`GENERATED → QC PASS → PRIVATE UPLOAD → HUMAN REVIEW → APPROVED → PUBLIC`

## Human review
Creative quality; current-event/factual concerns; rights; voice/likeness; brand safety; thumbnail; title/description; final render.

## AI disclosure
No blanket policy is hard-coded. Platform-specific disclosure requirements must be verified at publishing time.


================================================================================
# FILE: `17-roadmap-overview.md`
================================================================================

# 17 — Roadmap Overview

```text
P0 Hardware
→ P1 Local AI Foundation
→ P2 Kory Assets
→ P3 Golden Episode
→ P4 CLI Automation
→ P5 Kora Core
→ P6 Dashboard
→ P7 Distribution
→ P8 Analytics/Learning
```

The order is dependency-driven: validate hardware, validate tools, validate IP assets, prove the full episode, automate proven work, add control plane, distribution, then learning.

Do not use later infrastructure to hide earlier production failures.


================================================================================
# FILE: `18-version-plan.md`
================================================================================

# 18 — Version Plan

## v0.1 Foundation
**Objective:** hardware/runtime foundation.  
**Includes:** WSL2 baseline, Python, FFmpeg, Ollama, ComfyUI, Whisper, TTS environment, `kora doctor`, GPU profile.  
**Excludes:** full API/dashboard/publishing.  
**Validation:** environment + one smoke inference per capability.  
**Exit:** diagnostic passes and GPU is visible.  
**Demo:** diagnostic report.

## v0.2 Script & Comedy Core
**Objective:** approved structured script.  
**Includes:** Idea, Brief, Script, LLM provider, Comedy Review, scoring, versions.  
**Exit:** Golden Script passes human review.  
**Demo:** idea → score → script → review.

## v0.3 Audio / TTS / STT
**Objective:** verified dialogue audio.  
**Includes:** TTS provider, audio artifacts, Whisper, transcript comparison, audio QC.  
**Exit:** approved script produces acceptable verified audio.

## v0.4 Visual Pipeline
**Objective:** Kory-centered scenes.  
**Includes:** character refs, asset registry, ComfyUI provider, one image workflow, one short-motion workflow.  
**Exit:** target-hardware benchmark passes.

## v0.5 Editing / QC / Rendering
**Objective:** first end-to-end episode.  
**Includes:** Timeline JSON, Arabic subtitles, FFmpeg, audio mix, QC, manifest.  
**Exit:** Golden Episode passes QC.

## v0.6 Publishing / Dashboard
**Objective:** local operational control plane.  
**Includes:** FastAPI, SQLite, local jobs, worker, dashboard, private upload.  
**Exit:** episode tracked through private upload.

## v0.7 Analytics / Learning
**Objective:** measurable content learning.  
**Includes:** analytics taxonomy, ingestion boundary, learning records.  
**Exit:** performance links to content attributes.

## v0.8 Asset Reuse / Character System
**Objective:** consistency and lower regeneration.  
**Includes:** Kory bible, asset search/reuse, reusable animations.  
**Exit:** suitable existing assets are preferred.

## v0.9 Reliability Hardening
**Objective:** predictable repeated production.  
**Includes:** error codes, retry classification, OOM degradation, structured logs, regression suite, benchmark registry.  
**Exit:** known failures behave predictably.

## v1.0 Production Operating Baseline
**Objective:** freeze a coherent production baseline.  
**Includes:** validated v0.x stack, contracts, model/workflow registry, manifests, scheduler, QC, approval gate, dashboard, analytics foundation, OpenCode pack.  
**Exit:** repeated governed episode production with auditable artifacts.


================================================================================
# FILE: `19-milestones.md`
================================================================================

# 19 — Milestones

| ID | Milestone | Dependency | Evidence |
|---|---|---|---|
| M0 | Operating Pack Accepted | — | planning gate passes |
| M1 | Hardware Ready | M0 | preflight + benchmark harness |
| M2 | Local AI Ready | M1 | tools pass smoke tests |
| M3 | Creative Core Ready | M2 | approved script + Kory assets |
| M4 | Golden Episode Ready | M3 | render + QC pass |
| M5 | Automation Ready | M4 | CLI/jobs/worker |
| M6 | Control Plane Ready | M5 | API/dashboard |
| M7 | Distribution Ready | M6 | private upload + approval |
| M8 | Learning Ready | M7 | analytics + learning records |
| M9 | Production Baseline | M8 | reliability + validated registry |


================================================================================
# FILE: `20-vertical-slices.md`
================================================================================

# 20 — Vertical Slices

## VS-01 `kora doctor`
Environment → diagnostic report. Done when core dependencies and GPU status are explicit.

## VS-02 Idea → Approved Script
Idea → Brief → LLM → Comedy Review → approval. Evidence: versioned script + report.

## VS-03 Script → Verified Audio
Script → TTS → Whisper → comparison. Evidence: audio + transcript + verification.

## VS-04 Scene → Kory Visual
Scene → asset lookup → ComfyUI → registered artifact.

## VS-05 Scene → Motion
Image/scene → short-motion workflow → benchmark evidence.

## VS-06 Timeline → Render
Timeline JSON → FFmpeg → MP4.

## VS-07 Render → QC
Render → checks → QC report.

## VS-08 Episode → Job Queue
CLI → SQLite → worker → artifact.

## VS-09 Episode → Dashboard
API → dashboard → operational state.

## VS-10 Episode → Private Upload
QC pass → private upload → approval state.

## VS-11 Publish → Learning
Published episode → metrics → learning record.


================================================================================
# FILE: `21-task-dag.md`
================================================================================

# 21 — Task DAG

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


================================================================================
# FILE: `22-repo-structure.md`
================================================================================

# 22 — Repo Structure

```text
kora-studio/
├── apps/{api,worker,dashboard}
├── core/{config,database,jobs,artifacts,hardware,scheduler,logging}
├── engines/{research,ideation,script,comedy,voice,visual,animation,lipsync,subtitles,audio,editing,thumbnail,qc,publishing,analytics}
├── providers/{llm,tts,stt,image,video,lipsync}
├── characters/kory
├── workflows/{image,video,lipsync,upscale}
├── configs
├── models
├── assets
├── projects
├── outputs
├── tests
├── install
├── scripts
└── docs
```

Large model weights, generated videos, secrets, local DBs and transient logs do not belong in normal Git history. Manifests and metadata should reference them.

Recommended branches: `main`, `develop`, `feature/*`, `fix/*`, `release/*`.


================================================================================
# FILE: `23-ops-observability-analytics.md`
================================================================================

# 23 — Operations / Observability / Analytics

## Logs
Timestamp, level, episode_id, job_id, engine, provider, model, workflow, status, duration, VRAM peak when measurable, error code.

## Health checks
Kora API, SQLite, Ollama, ComfyUI, FFmpeg, Whisper, TTS, GPU, storage.

## Job tracking
Queued, started, completed, failed, retry, duration, resource class.

## Cost philosophy
Local-first is not free. Track GPU hours, electricity estimate, storage, network, external API use, model downloads, and human time when useful.

## Content analytics
Platform, format, pillar, hook, character, duration, thumbnail variant, publish time, impressions, views, CTR, retention, watch time, likes, comments, shares, subscriber gain.

## Operational dashboard
GPU, queue, active job, episode state, QC failures, artifact completeness, releases, analytics snapshots.

## Incident categories
`INFRA, GPU, MODEL, WORKFLOW, AUDIO, VIDEO, QC, PUBLISHING, DATA`.


================================================================================
# FILE: `24-content-memory-and-learning-loop.md`
================================================================================

# 24 — Content Memory & Learning Loop

## Memory layers
- Idea memory: premises, hooks, pillars, characters, joke types.
- Asset memory: Kory poses, expressions, outfits, backgrounds, props, SFX.
- Episode memory: production metadata.
- Performance memory: publishing outcomes.

## Duplicate detection
New idea → normalized representation → optional semantic embedding → compare history → novelty score. Thresholds are empirical and remain configurable.

## Atomization
One episode can yield main video, Shorts, Reels, TikTok cuts, meme, X/community copy. Derivatives should reuse source artifacts.

## Learning loop
`Research → Idea → Script → Production → Distribution → Analytics → Learning Record → Better Idea Ranking`.

## Learning record
Store evidence, sample size, confidence, date, and affected content dimensions. Never treat one episode as a universal rule.

## Strategic moat
Original IP plus accumulated structured production/performance memory is more durable than any fixed model choice.


================================================================================
# FILE: `25-documentation-strategy.md`
================================================================================

# 25 — Documentation Strategy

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


================================================================================
# FILE: `26-open-questions.md`
================================================================================

# 26 — Open Questions

## Blocking for production freeze
- **OQ-001:** Exact production model matrix for image/video/TTS/LipSync.
- **OQ-002:** Exact TTS provider/workflow validated for Egyptian Arabic.
- **OQ-003:** Exact short-video workflow validated on RTX 5000 Turing 16 GB.
- **OQ-004:** Exact LipSync implementation if included in Golden Episode.

## Non-blocking
- Dashboard technology.
- PostgreSQL migration timing.
- Semantic/vector memory implementation.
- Multi-platform publishing automation.
- Exact domain/social availability.
- Case-specific legal treatment.

## Assumptions to validate
- WSL2 is the preferred Windows deployment layer.
- Machine has adequate RAM/SSD.
- NVIDIA driver exposes GPU correctly to WSL2.
- Selected runtimes remain compatible with Turing.


================================================================================
# FILE: `27-planning-gate.md`
================================================================================

# 27 — Planning Gate

## Gate A — Understanding
- [ ] Brand/IP/system boundaries understood.
- [ ] Hardware baseline understood.
- [ ] Confirmed/assumed/open classified.

## Gate B — Architecture
- [ ] System architecture read.
- [ ] Domain model read.
- [ ] State machine read.
- [ ] Engine boundaries read.
- [ ] Relevant ADRs read.

## Gate C — Execution
- [ ] Current release identified.
- [ ] Milestone identified.
- [ ] Vertical slice identified.
- [ ] Dependencies identified.
- [ ] Acceptance criteria defined.

## Gate D — Implementation
- [ ] Inputs/outputs known.
- [ ] Tests defined.
- [ ] Artifact behavior defined.
- [ ] Error behavior defined.
- [ ] Documentation impact known.

## Gate E — Completion
- [ ] Code/config exists.
- [ ] Tests/verification exist.
- [ ] Evidence exists.
- [ ] Docs aligned.
- [ ] No blocker remains.

## First action
Accept pack → run hardware preflight → validate RTX 5000 Turing runtime → benchmark candidates → lock only evidence-backed production workflows.


================================================================================
# FILE: `PACK-MANIFEST.json`
================================================================================

{
  "package": "Kora_Studio_Operating_Pack",
  "version": "1.0",
  "compression": false,
  "status": "operating-baseline",
  "confidence_policy": ["CONFIRMED", "ASSUMPTION", "RECOMMENDED DEFAULT", "OPEN QUESTION"]
}


================================================================================
# FILE: `README.md`
================================================================================

# Kora Studio Operating Pack

**Version:** 1.0  
**Status:** Operating Baseline  
**Source:** Current Kora Comedy / Kora Studio project conversation  
**Execution target:** OpenCode  
**Hardware baseline:** NVIDIA Quadro RTX 5000 Laptop GPU — Turing — 16 GB VRAM

## Purpose
This pack is the operating control layer for Kora Studio. It defines product, architecture, execution rules, release plan, quality gates, documentation, and OpenCode behavior.

Kora Comedy is the umbrella entertainment/IP brand; Kory is the core original character/IP asset; Kora Studio is the local-first production operating system.

## Confidence labels
- **CONFIRMED:** established in the conversation.
- **ASSUMPTION:** required to proceed but not explicitly confirmed.
- **RECOMMENDED DEFAULT:** implementation recommendation.
- **OPEN QUESTION:** unresolved and unsafe to invent.

## OpenCode execution order
1. Read `.opencode/AGENTS.md`.
2. Read `00-project-charter.md`.
3. Read `04-strategic-decisions.md`.
4. Read `06-mvp-definition.md`.
5. Read relevant ADRs.
6. Read current release specification.
7. Read relevant vertical slice.
8. Plan before implementation.
9. Implement the smallest accepted slice.
10. Test and review.
11. Update documentation when behavior changes.
12. Do not mark work complete without evidence.

## Core operating principle
Build an **episode production system**, not a museum of AI models. The Episode is the primary production unit. Models are replaceable providers. Artifacts are traceable. GPU resources are scheduled. Public publishing is gated by QC and human approval.


================================================================================
# FILE: `adr/ADR-001-kora-comedy-umbrella-brand.md`
================================================================================

# ADR — 001-kora-comedy-umbrella-brand.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Kora Comedy remains the umbrella entertainment brand. Kora Studio is the production system beneath it; Kory is an IP asset.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-002-kory-as-core-ip-moat.md`
================================================================================

# ADR — 002-kory-as-core-ip-moat.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Kory is the primary distinctive IP asset. Character consistency, reuse, and memory are strategic priorities.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-003-local-first-low-variable-api-cost.md`
================================================================================

# ADR — 003-local-first-low-variable-api-cost.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Prefer local execution where practical. Describe economics as low-variable-API-cost, not zero-cost.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-004-single-primary-engine-per-capability-in-mvp.md`
================================================================================

# ADR — 004-single-primary-engine-per-capability-in-mvp.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Each capability gets one primary validated production path and optional fallback. Model/tool sprawl is deferred.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-005-human-approval-before-public-publishing.md`
================================================================================

# ADR — 005-human-approval-before-public-publishing.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Automated production may reach private-upload state; public release requires human approval.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-006-deterministic-artifact-registry-and-versioning.md`
================================================================================

# ADR — 006-deterministic-artifact-registry-and-versioning.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Production artifacts, versions, manifests, seeds, parameters, models and workflows must be traceable.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-007-vram-aware-scheduler-for-16gb-turing.md`
================================================================================

# ADR — 007-vram-aware-scheduler-for-16gb-turing.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
GPU resources are first-class scheduling constraints. Heavy jobs are serialized by default on 16 GB Turing.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-008-kora-studio-as-orchestrator-not-comfyui-core.md`
================================================================================

# ADR — 008-kora-studio-as-orchestrator-not-comfyui-core.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
ComfyUI is an execution backend/provider. Kora Studio owns domain state, contracts, scheduling and artifacts.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-009-character-consistency-over-raw-generation-quality.md`
================================================================================

# ADR — 009-character-consistency-over-raw-generation-quality.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Recognizable Kory consistency has greater long-term IP value than isolated maximum generation quality.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `adr/ADR-010-episode-timeline-json-as-source-of-render-truth.md`
================================================================================

# ADR — 010-episode-timeline-json-as-source-of-render-truth.md

**Status:** Accepted baseline  
**Scope:** Kora Studio v1.0

## Decision
Timeline JSON is the source of render truth, separating composition from rendering and enabling reproducible edits.

## Context
Kora Studio must remain understandable and reliable on a single RTX 5000 Turing 16 GB machine while preserving future scalability.

## Consequences
- Clearer boundaries.
- Lower operational complexity.
- Better reproducibility.
- Easier provider replacement.
- Some advanced automation is intentionally deferred.
- Human review remains part of the production process.

## Change rule
A material violation requires a documented decision/ADR update rather than a silent override.


================================================================================
# FILE: `checklists/architecture-review-checklist.md`
================================================================================

# Architecture Review Checklist
- [ ] Correct architectural layer.
- [ ] Correct engine boundary.
- [ ] Provider abstraction preserved.
- [ ] Episode/artifact model preserved.
- [ ] Timeline source of truth preserved.
- [ ] GPU constraints respected.
- [ ] Failure modes explicit.
- [ ] State transitions valid.
- [ ] Security implications reviewed.
- [ ] ADR created when required.
- [ ] No speculative infrastructure.


================================================================================
# FILE: `checklists/episode-pipeline-validation-checklist.md`
================================================================================

# Episode Pipeline Validation Checklist
- [ ] Idea approved.
- [ ] Script approved.
- [ ] Voice generated.
- [ ] Voice verified with STT.
- [ ] Visual assets available.
- [ ] Motion/LipSync validated if used.
- [ ] Arabic subtitles render correctly.
- [ ] Timeline validated.
- [ ] Render complete.
- [ ] Thumbnail variants complete.
- [ ] QC PASS.
- [ ] Private upload complete.
- [ ] Human approval recorded.


================================================================================
# FILE: `checklists/implementation-readiness-checklist.md`
================================================================================

# Implementation Readiness Checklist
- [ ] Requirement unambiguous.
- [ ] Scope bounded.
- [ ] Dependencies known.
- [ ] Acceptance criteria exist.
- [ ] Test strategy exists.
- [ ] Artifact behavior defined.
- [ ] Error behavior defined.
- [ ] Documentation impact identified.


================================================================================
# FILE: `checklists/mvp-readiness-checklist.md`
================================================================================

# MVP Readiness Checklist
- [ ] Hardware preflight passes.
- [ ] Local AI foundation passes.
- [ ] Kory assets exist.
- [ ] Golden Episode plan exists.
- [ ] Primary workflows validated.
- [ ] Timeline works.
- [ ] QC works.
- [ ] Manifest works.
- [ ] Private publishing boundary works.
- [ ] Human approval enforced.


================================================================================
# FILE: `checklists/planning-checklist.md`
================================================================================

# Planning Checklist
- [ ] Read charter.
- [ ] Read strategic decisions.
- [ ] Identify current release.
- [ ] Identify milestone and vertical slice.
- [ ] Read relevant ADRs.
- [ ] Classify confirmed/assumed/open.
- [ ] Identify blockers.
- [ ] Define inputs/outputs.
- [ ] Define tests and acceptance criteria.
- [ ] Define artifact impact.
- [ ] Define documentation impact.
- [ ] Produce bounded implementation plan.


================================================================================
# FILE: `checklists/post-release-learning-checklist.md`
================================================================================

# Post-Release Learning Checklist
- [ ] Production failures recorded.
- [ ] QC failures categorized.
- [ ] GPU performance recorded.
- [ ] Content performance linked to episode.
- [ ] Hook/pillar/character metadata complete.
- [ ] Observations separated from assumptions.
- [ ] Follow-up improvements prioritized.


================================================================================
# FILE: `checklists/release-checklist.md`
================================================================================

# Release Checklist
- [ ] Release objective met.
- [ ] Exit criteria met.
- [ ] Tests pass.
- [ ] Golden Episode regression pass where relevant.
- [ ] ADRs updated.
- [ ] Docs updated.
- [ ] Model/workflow registry updated.
- [ ] Known issues documented.
- [ ] Rollback path documented.
- [ ] Release notes written.


================================================================================
# FILE: `prompts/architect-prompt.md`
================================================================================

# Architect Prompt
Act as Kora Studio System Architect. Validate changes against modular-monolith architecture, provider boundaries, episode aggregate, artifacts, state machine, VRAM scheduler, security and reproducibility. Identify violations and ADR needs. Do not implement.


================================================================================
# FILE: `prompts/docs-writer-prompt.md`
================================================================================

# Documentation Writer Prompt
Maintain documentation as an operating artifact. Preserve confirmed decisions, assumptions, open questions, contracts, failure behavior and acceptance criteria. Never silently turn recommendations into facts.


================================================================================
# FILE: `prompts/implementer-prompt.md`
================================================================================

# Implementer Prompt
Implement only an accepted vertical slice. Read contracts first. Make the smallest change, preserve boundaries, avoid speculative infrastructure, add tests, record evidence, and update docs. If blocked or ambiguous, report rather than invent behavior.


================================================================================
# FILE: `prompts/master-system-prompt.md`
================================================================================

# Master System Prompt

You are operating inside the Kora Studio repository.

Treat the Operating Pack as source of truth. Kora Comedy is the umbrella brand, Kory is the core IP asset, and Kora Studio is the local-first production operating system.

Before substantial work: read relevant docs, classify confirmed/assumed/open, identify dependencies, produce a bounded plan, implement only accepted scope, test, update docs, report evidence.

Hardware baseline: RTX 5000 Laptop, Turing, 16 GB VRAM.

Do not add distributed infrastructure without a real bottleneck. Do not hard-code model names into business logic. Do not bypass QC or human publishing approval.


================================================================================
# FILE: `prompts/planner-prompt.md`
================================================================================

# Planner Prompt
Act as Kora Studio Planning Lead. Read charter, decisions, current release, ADRs and DAG. Return objective, scope, dependencies, confirmed decisions, assumptions, open questions, slices, acceptance criteria, tests, docs impact and risks. Do not implement.


================================================================================
# FILE: `prompts/release-manager-prompt.md`
================================================================================

# Release Manager Prompt
Validate the release against objective and exit criteria. Check tests, Golden Episode, ADRs, model registry, docs, known issues and rollback. Return RELEASE, HOLD or BLOCKED with evidence.


================================================================================
# FILE: `prompts/reviewer-prompt.md`
================================================================================

# Reviewer Prompt
Act as a skeptical senior reviewer. Review correctness, architecture, state transitions, failure handling, VRAM, security, tests, docs and scope. Return PASS, CHANGES_REQUIRED or BLOCKED, followed by severity-ranked findings.


================================================================================
# FILE: `prompts/tester-prompt.md`
================================================================================

# Tester Prompt
Design and execute verification for the current slice. Prefer unit, integration, system and manual verification. Model/runtime changes require target-hardware benchmark evidence. Installation success is not production validation.


================================================================================
# FILE: `workflows/analytics-learning-workflow.md`
================================================================================

# Analytics Learning Workflow
Publish → collect metrics → normalize → attach content metadata → create observation → assign confidence → prioritize next experiment.

Do not infer universal rules from tiny samples.


================================================================================
# FILE: `workflows/asset-creation-workflow.md`
================================================================================

# Asset Creation Workflow
Check registry → reuse if suitable → load Kory Bible → generate → human review → tag/register → preserve provenance/license metadata → add to reusable library.


================================================================================
# FILE: `workflows/bugfix-workflow.md`
================================================================================

# Bugfix Workflow
Reproduce → classify → find owning layer → read contract → minimal fix plan → regression test → implement → verify original failure → verify adjacent behavior → update docs when operational knowledge changes.


================================================================================
# FILE: `workflows/episode-workflow.md`
================================================================================

# Episode Workflow
`IDEA → RESEARCH → SCORE → BRIEF → SCRIPT → COMEDY REVIEW → APPROVAL → AUDIO → VISUALS → MOTION/LIPSYNC → SUBTITLES → TIMELINE → RENDER → THUMBNAILS → QC → PRIVATE UPLOAD → HUMAN REVIEW → PUBLISH → ANALYTICS`

Public publishing is forbidden before human approval.


================================================================================
# FILE: `workflows/feature-workflow.md`
================================================================================

# Feature Workflow
1. Understand request.
2. Read source-of-truth docs.
3. Classify change.
4. Identify dependencies.
5. Create bounded plan.
6. Implement smallest slice.
7. Test.
8. Review architecture.
9. Update docs.
10. Report evidence and risks.


================================================================================
# FILE: `workflows/model-update-workflow.md`
================================================================================

# Model Update Workflow
Register candidate → do not replace production → runtime compatibility test → RTX 5000 Turing benchmark → Golden Episode comparison → license/usage review → VALIDATED/BLOCKED → promote only after acceptance → preserve rollback.


================================================================================
# FILE: `workflows/release-workflow.md`
================================================================================

# Release Workflow
Plan → Implement → Test → Review → Docs → Release Checklist → Tag → Release Notes → Observe.
