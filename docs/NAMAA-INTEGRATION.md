# NAMAA-Egyptian-TTS Integration

## Overview

NAMAA-Egyptian-TTS is an optional TTS provider that adds **voice cloning** capability to Kora Studio. It uses the Chatterbox Multilingual TTS model fine-tuned for Egyptian Arabic dialect.

| Property | Value |
|----------|-------|
| Model | Chatterbox Multilingual TTS (535M params) |
| License | MIT |
| VRAM | ~3 GB at inference |
| Voice cloning | Yes, via 10–30 sec reference audio |
| Dialect | Egyptian Arabic (not MSA) |
| HuggingFace | `NAMAA-Space/NAMAA-Egyptian-TTS` |
| Weights file | `t3_mtl23ls_v2.safetensors` (2.1 GB) |

## Architecture

```
SceneScript.characters[0]
         │
         ▼
   VoiceBible(voice_dir)
         │ character_id → WAV path
         ▼
  AssemblyConfig.use_namaa_when_available
         │
         ▼
  EpisodeAssembler._generate_tts
         │
    ┌────┴────┐
    │         │
 voice_ref   no voice_ref
 exists?      exists?
    │         │
    ▼         ▼
NamaaTTSEngine  EdgeTTSEngine
(Chatterbox)    (Microsoft Neural)
    │         │
    └────┬────┘
         ▼
    TTSResult
```

## Installation

### Core (no NAMAA)

```bash
pip install kora-studio
```

### With NAMAA voice cloning

```bash
pip install "kora-studio[namaa]"
```

This installs:
- `chatterbox-tts>=0.1.0` — Chatterbox Multilingual TTS
- `safetensors>=0.4.0` — Safe tensor loading
- `huggingface-hub>=0.24.0` — Model download from HuggingFace

### Manual installation

```bash
pip install chatterbox-tts safetensors huggingface-hub
```

## Model Download

The NAMAA model is downloaded automatically on first use from HuggingFace:

```
NAMAA-Space/NAMAA-Egyptian-TTS
├── t3_mtl23ls_v2.safetensors   (2.1 GB — T3 voice cloning weights)
└── ... (config, tokenizer, etc.)
```

Default cache location: `models/namaa/` (relative to project root).

Override with `tts_model_cache_dir` in `AssemblyConfig` or `KoraConfig`.

## Configuration

### AssemblyConfig

```python
from kora.pipeline.assembler import AssemblyConfig

config = AssemblyConfig(
    episode_id="ep001",
    output_dir="projects/.kora/outputs",
    voice_dir="projects/.kora/voices",           # Voice Bible directory
    use_namaa_when_available=True,                # Enable NAMAA routing
    tts_model_cache_dir="models/namaa",           # HF model cache
    tts_provider="edge-tts",                      # Default provider
)
```

### kora.json

```json
{
  "default_tts_speaker": "ar-EG-ShakirNeural",
  "tts_model_cache_dir": "models/namaa"
}
```

## Per-Scene Voice Routing

The assembler routes TTS per-scene based on character voice references:

1. For each scene, the assembler looks at `scene.characters[0]` (the speaking character).
2. It queries `VoiceBible` for a `voice_reference` WAV path.
3. If a voice reference exists → `NamaaTTSEngine` with `audio_prompt_path=ref.wav`.
4. If no voice reference → `EdgeTTSEngine` with default Egyptian Arabic voice.

This means a single episode can mix:
- **NAMAA voice-cloned audio** for main characters with voice references
- **Edge-TTS neural audio** for background characters without references

## Voice Reference Requirements

| Property | Requirement |
|----------|-------------|
| Format | WAV (preferred), MP3, OGG, FLAC |
| Duration | 10–30 seconds |
| Content | Clean speech, no background music/noise |
| Language | Egyptian Arabic |
| Sample rate | Any (resampled internally) |

## VRAM Budget

On RTX 5000 16GB:

| Component | VRAM |
|-----------|------|
| NAMAA (Chatterbox) | ~3 GB |
| Ollama (qwen3.5:9b) | ~5.5 GB |
| **Sequential total** | **~8.5 GB** |
| Remaining headroom | ~7.5 GB |

NAMAA and Ollama run **sequentially** (never simultaneously) due to `gpu_concurrency=1`.

## Performance

| Metric | Value |
|--------|-------|
| First inference (cold start) | ~5s (model load + warm-up) |
| Subsequent segments | <1s each |
| Model download (first run) | ~2.5 GB, ~5 min on typical connection |

## Known Limitations

| Limitation | Workaround |
|------------|------------|
| "ق" (qaf) sometimes mispronounced | Model limitation; edge-tts fallback may handle better |
| Numbers occasionally wrong | Spell out numbers in script text |
| Requires GPU for inference | Falls back to edge-tts if GPU unavailable |
| First run downloads ~2.5 GB | Pre-download with `NamaaTTSProvider.get_engine()` |
| Single speaker per reference WAV | Use different WAVs for different characters |

## Fallback Behavior

```
NAMAA selected
  ├── chatterbox installed?  → YES → GPU available? → YES → Use NAMAA
  │                                    ↓ NO
  │                              Log warning, fall back to edge-tts
  └── NO → Log warning, fall back to edge-tts
```

The fallback is automatic and transparent. The `TTSEngineFactory` creates a `PlaceholderTTSEngine` if both NAMAA and edge-tts fail.

## API Reference

### NamaaTTSProvider

```python
from kora.providers.namaa import NamaaTTSProvider

provider = NamaaTTSProvider(device="cuda", cache_dir=Path("models/namaa"))
health = provider.health_check()  # ProviderHealth
engine = provider.get_engine()    # Returns chatterbox model
provider.unload()                 # Release VRAM
```

### NamaaTTSEngine

```python
from kora.engines.tts import NamaaTTSEngine, TTSConfig, TTSSegment

config = TTSConfig(provider="namaa")
engine = NamaaTTSEngine(config=config, cache_dir=Path("tts-cache"))

# Single segment with voice reference
segment = TTSSegment(
    id="scene_001",
    text="يا سلام! ده كراميل!",
    voice_reference="projects/.kora/voices/kory.wav",
)
result = engine.synthesize(segment)

# Batch with mixed voice references
segments = [seg1, seg2, seg3]
result = engine.synthesize_batch(segments)
```

### VoiceBible

```python
from kora.core.world_bible import VoiceBible

bible = VoiceBible(Path("projects/.kora/voices"))
ref = bible.resolve_voice_for("kory")  # → Path("projects/.kora/voices/kory.wav")
chars = bible.get_characters_with_voice()  # → {"kory": Path(...), ...}
```

## Troubleshooting

### "chatterbox-tts not installed"

```bash
pip install chatterbox-tts
```

### "CUDA out of memory"

NAMAA uses ~3 GB. Ensure Ollama is not running simultaneously, or reduce Ollama VRAM:

```bash
# Stop Ollama before running NAMAA
ollama stop

# Or set VRAM limit
OLLAMA_MAX_VRAM=4g ollama serve
```

### "Model not found"

The model downloads automatically on first use. To pre-download:

```python
from kora.providers.namaa import NamaaTTSProvider
provider = NamaaTTSProvider()
provider.get_engine()  # Triggers download
```

### "Voice reference not recognized"

Ensure the WAV file is named after the character ID:

```
projects/.kora/voices/kory.wav      # ✅ character_id = "kory"
projects/.kora/voices/kareem.wav    # ✅ character_id = "kareem"
projects/.kora/voices/my_voice.wav  # ❌ doesn't match any character
```
