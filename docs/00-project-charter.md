# 00 — Project Charter

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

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
- QwenCleo-ASR is STT/subtitle infrastructure and script-to-audio verification.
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
