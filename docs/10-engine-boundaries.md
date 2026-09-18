# 10 — Engine Boundaries

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).
> Updated 2026-09-18: NAMAA TTS engine added, QwenCleo STT added.

| Engine | Responsibility | Inputs | Outputs | Nature |
|---|---|---|---|---|
| Research | context synthesis | topic | research | probabilistic |
| Ideation | create/rank ideas | research/memory | idea | mixed |
| Script | structured writing | idea/brief | script | probabilistic |
| Comedy | evaluate/rewrite humor | script | report | mixed |
| TTS (edge-tts) | voice synthesis (default) | dialogue | audio | probabilistic |
| TTS (NAMAA) | voice cloning (optional) | dialogue + voice_ref WAV | audio | probabilistic |
| STT (QwenCleo) | Egyptian Arabic ASR | audio | transcript | probabilistic |
| Visual | still generation | scene/assets | images | probabilistic |
| Video | short motion | scene/image | clips | probabilistic |
| LipSync | synchronize | clip/audio | video | probabilistic |
| Subtitle | timed Arabic captions | transcript | ASS | deterministic after STT |
| Editing | composition | timeline/assets | render | deterministic |
| Thumbnail | variants | episode/hook | images | mixed |
| QC | validation | artifacts | qc.json | mixed |
| Publishing | upload/gate | approved render | publish record | external/deterministic |
| Analytics | metrics | platform data | records | deterministic |

## TTS Engine Selection

The assembler routes TTS per-scene based on character voice references:

```
Scene → character_id → VoiceBible
  ├── voice_reference exists → NamaaTTSEngine (Chatterbox, voice cloning)
  └── no voice_reference    → EdgeTTSEngine (Microsoft Neural, default)
```

- **EdgeTTSEngine**: Free, no GPU required, MSA-leaning Egyptian Arabic. Default for all scenes.
- **NamaaTTSEngine**: MIT license, ~3 GB VRAM, voice cloning via reference WAV. Used when character has a voice reference in `projects/.kora/voices/`.

## Contract

Every engine must define input schema, output schema, provider identity, model/workflow version, metrics, failure classes and retry policy.

## Boundary rule
Engines communicate through contracts/artifacts/services, not private cross-engine internals.
