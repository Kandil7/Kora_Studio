# 10 — Engine Boundaries

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

| Engine | Responsibility | Inputs | Outputs | Nature |
|---|---|---|---|---|
| Research | context synthesis | topic | research | probabilistic |
| Ideation | create/rank ideas | research/memory | idea | mixed |
| Script | structured writing | idea/brief | script | probabilistic |
| Comedy | evaluate/rewrite humor | script | report | mixed |
| TTS | voice synthesis | dialogue | audio | probabilistic |
| STT | transcription/verification | audio | transcript | probabilistic (QwenCleo-ASR 1.7B) |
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
