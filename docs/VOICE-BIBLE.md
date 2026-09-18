# Voice Bible — Character Voice References

## Overview

The Voice Bible maps character IDs to voice reference audio files for NAMAA voice cloning. When an episode is assembled, each scene's speaking character is resolved to a WAV file that drives the cloned voice.

## Directory Structure

```
projects/.kora/voices/
├── kory.wav          # Kory's voice reference (10-30s Egyptian Arabic)
├── kareem.wav        # Kareem's voice reference
├── sara.wav          # Sara's voice reference
├── abu_salah.wav     # Abu Salah's voice reference
└── ...               # One file per character
```

### File Naming

| Convention | Example | Notes |
|------------|---------|-------|
| `<character_id>.wav` | `kory.wav` | Matches `CharacterData.id` in world bible |
| `<character_id>.mp3` | `kory.mp3 | Also supported |
| `<character_id>.ogg` | `kory.ogg` | Also supported |
| `<character_id>.flac` | `kory.flac` | Also supported |

The character ID must match exactly (case-sensitive).

## How It Works

### 1. VoiceBible Class

`VoiceBible` scans the voice directory and builds a lookup table:

```python
from pathlib import Path
from kora.core.world_bible import VoiceBible

bible = VoiceBible(Path("projects/.kora/voices"))

# Resolve a character's voice reference
ref = bible.resolve_voice_for("kory")
# → Path("projects/.kora/voices/kory.wav") or None

# List all characters with voice references
chars = bible.get_characters_with_voice()
# → {"kory": Path("...kory.wav"), "kareem": Path("...kareem.wav"), ...}
```

### 2. World Bible Integration

When the world bible loads, `CharacterData` objects gain a `voice_reference` field:

```python
from kora.core.world_bible import load_world_bible

bible = load_world_bible(voice_dir=Path("projects/.kora/voices"))
kory = bible.characters.get("kory")
print(kory.voice_reference)  # → Path("projects/.kora/voices/kory.wav") or None
```

### 3. Assembler Routing

The assembler uses the voice bible to route TTS per-scene:

```python
from kora.pipeline.assembler import AssemblyConfig

config = AssemblyConfig(
    voice_dir="projects/.kora/voices",
    use_namaa_when_available=True,
)
```

During `_generate_tts()`:

1. For each scene, get `scene.characters[0]` (the speaking character).
2. Call `voice_bible.resolve_voice_for(character_id)`.
3. If resolved → `NamaaTTSEngine` with `audio_prompt_path=ref`.
4. If not resolved → `EdgeTTSEngine` with default voice.

## Adding Voice References

### Manual Recording (Preferred)

1. Record 10-30 seconds of clean Egyptian Arabic speech.
2. Save as WAV (or MP3/OGG/FLAC) named after the character ID.
3. Place in `projects/.kora/voices/`.

```bash
# Example: record Kory's voice
# Use any recording tool (Audacity, phone recorder, etc.)
# Save as projects/.kora/voices/kory.wav
```

### Voice Reference Quality Guidelines

| Property | Requirement |
|----------|-------------|
| Duration | 10–30 seconds (15s ideal) |
| Format | WAV preferred, MP3/OGG/FLAC accepted |
| Sample rate | Any (resampled to 22050 Hz internally) |
| Content | Clean speech, single speaker |
| Language | Egyptian Arabic |
| Noise | No background music, no noise |
| Emotion | Neutral to slightly expressive |

### Bootstrap from Golden Episodes (Future)

A future feature will auto-extract voice references from golden episode audio:

```bash
# Future command
kora voice extract --episode-id golden-001 --character kory
```

This will segment the TTS output by character and save per-character WAVs.

## Character-to-Voice Mapping

The mapping is derived from two sources:

1. **World Bible** — `CharacterData.id` in `ALAM_EL_KORA/CHARACTERS/*.yaml`
2. **Voice Directory** — Files in `projects/.kora/voices/`

The intersection determines which characters have cloned voices:

```
World Bible Characters:    Voice Directory Files:
├── kory                   ├── kory.wav        ✅ MATCH → voice cloned
├── kareem                 ├── kareem.wav      ✅ MATCH → voice cloned
├── sara                   (no file)           ❌ → edge-tts fallback
├── abu_salah              ├── abu_salah.wav   ✅ MATCH → voice cloned
├── jalal                  (no file)           ❌ → edge-tts fallback
└── ...                    └── ...
```

## Querying the Voice Bible

### From Python

```python
from kora.core.world_bible import VoiceBible
from pathlib import Path

bible = VoiceBible(Path("projects/.kora/voices"))

# Check if a character has a voice
ref = bible.resolve_voice_for("kory")
if ref:
    print(f"Kory has voice reference: {ref}")
else:
    print("Kory will use edge-tts fallback")

# List all characters with voices
for char_id, wav_path in bible.get_characters_with_voice().items():
    print(f"  {char_id}: {wav_path.name}")

# Summary stats
summary = bible.summary()
print(f"Characters with voice: {summary['characters_with_voice']}")
print(f"Total characters: {summary['total_characters']}")
```

### From CLI

```bash
# Show world bible summary (includes voice reference count)
kora world summary

# Show character details
kora world character kory
```

## Testing

Voice bible tests verify:

- `VoiceBible` correctly scans voice directory
- `resolve_voice_for()` returns correct paths
- Characters without WAV files return `None`
- `get_characters_with_voice()` filters correctly
- `load_world_bible(voice_dir=...)` populates `CharacterData.voice_reference`

```bash
python -m pytest tests/unit/test_voice_bible.py -v
```

## Troubleshooting

### "Voice reference not found for character"

Check that the WAV file exists and is named correctly:

```bash
ls projects/.kora/voices/
# Should show: kory.wav, kareem.wav, etc.
```

### "Character ID mismatch"

Character IDs are case-sensitive and must match the world bible:

```bash
kora world characters  # List all character IDs
```

### "Audio format not recognized"

Supported formats: WAV, MP3, OGG, FLAC. Convert if needed:

```bash
ffmpeg -i input.m4a -acodec pcm_s16le -ar 22050 projects/.kora/voices/kory.wav
```
