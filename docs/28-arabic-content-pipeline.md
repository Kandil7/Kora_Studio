# 28 — Arabic / Egyptian Content Pipeline

Arabic is a core product constraint.

## Language policy
- Primary spoken dialect: Egyptian Arabic.
- MSA is intentional only when specified by the brief/character.
- Metadata records language/dialect.
- Automatic normalization must not erase dialect, punchlines, football terminology or timing.

## Pipeline
raw idea → dialect-aware draft → protected normalization → TTS text → approved audio → STT verification → timed subtitles → RTL-safe rendering

## TTS fixture
Include Egyptian idioms, names/football terms, numbers, punctuation, fast comedic delivery, pauses and a short punchline.

Score pronunciation, naturalness, rhythm, intelligibility, repeatability, latency, resource use and license suitability.

### TTS providers

| Provider | Use case | Voice cloning | GPU required |
|----------|----------|---------------|--------------|
| **edge-tts** | Default, development, characters without voice refs | No | No |
| **NAMAA** | Character-specific voices, production quality | Yes (via reference WAV) | Yes (~3 GB VRAM) |

**Routing:** Per-scene based on character voice references in the Voice Bible. Scenes with `voice_reference` WAVs use NAMAA; others use edge-tts.

**Voice reference requirements:** 10–30 seconds of clean Egyptian Arabic speech, stored as WAV/MP3/OGG/FLAC in `projects/.kora/voices/<character_id>.ext`.

## STT
QwenCleo ASR is verification evidence. Compare approved script vs transcript, especially critical words and punchlines. Critical semantic mismatch blocks publication.

## Subtitle QA
Check Arabic shaping, RTL order, line wrapping, punctuation, numerals, clipping, safe margins and mobile readability. Use an Arabic-capable font and ASS/libass rendering where appropriate.

## Comedy preservation
Setup → escalation → punchline and character-specific phrasing must survive automated transformations. Any punchline-changing rewrite requires approval.
