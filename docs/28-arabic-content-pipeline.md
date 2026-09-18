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

## STT
QwenCleo-ASR (1.7B params) is verification evidence. WER 19.85% overall, 20.75% code-switching. Compare approved script vs transcript, especially critical words and punchlines. Critical semantic mismatch blocks publication. Supports word-level timestamps via forced alignment for subtitle timing. Egyptian-aware normalization enabled by default.

## Subtitle QA
Check Arabic shaping, RTL order, line wrapping, punctuation, numerals, clipping, safe margins and mobile readability. Use an Arabic-capable font and ASS/libass rendering where appropriate.

## Comedy preservation
Setup → escalation → punchline and character-specific phrasing must survive automated transformations. Any punchline-changing rewrite requires approval.
