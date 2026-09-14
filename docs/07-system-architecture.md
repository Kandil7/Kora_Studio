# 07 — System Architecture

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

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
