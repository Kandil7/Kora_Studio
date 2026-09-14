# 01 — Executive Synthesis

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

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
