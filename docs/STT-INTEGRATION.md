# STT Integration — CohereX (Primary) + QwenCleo (Fallback)

**Added:** v1.1.0 (QwenCleo), v2.2.0 (CohereX)
**Primary Engine:** `CohereXSTTEngine` in `kora/engines/stt.py`
**Fallback Engine:** `QwenCleoSTTEngine` in `kora/engines/tts.py`
**Status:** CohereX wired, model download gated (requires HF terms acceptance)

---

## Overview

Kora Studio's STT pipeline uses **CohereX** (Cohere Transcribe Arabic) as the primary speech-to-text engine, with **QwenCleo-ASR** as fallback. CohereX outperforms Whisper Large v3 on Arabic and provides VAD-chunked transcription + forced alignment + diarization.

### Why CohereX

| Model | Avg WER (Arabic) | VAD | Forced Alignment | Diarization | License |
|-------|-----------------|-----|-----------------|-------------|---------|
| **CohereX (cohere-transcribe-arabic)** | **25.87** | ✅ Built-in | ✅ Word-level | ✅ Speaker IDs | Apache-2.0 |
| QwenCleo-ASR | 19.85 (Egyptian) | ❌ External | ✅ Word-level | ❌ No | Apache-2.0 |
| Whisper Large v3 | 36.86 | ❌ External | ❌ Segment-only | ❌ No | MIT |

**Decision (ADR-013 updated):** CohereX as primary because:
1. **VAD built-in** — no external VAD dependency, handles silence/noise detection natively
2. **Forced alignment** — word-level timestamps via `coherex.align()` with wav2vec2 models
3. **Diarization** — speaker identification for multi-speaker episodes (future use)
4. **Pipeline simplicity** — single package (`coherex`) handles VAD + ASR + alignment + diarization
5. **WER 25.87** — acceptable for Arabic; QwenCleo (19.85) retained as fallback for Egyptian-specific tasks

### Key Features

- **VAD-chunked transcription** — audio split into speech segments, transcribed in batches
- **Forced alignment** — word-level timestamps via wav2vec2 alignment models
- **Arabic-optimized** — supports `ar` language code with Arabic wav2vec2 alignment model
- **Lazy model loading** — GPU memory only allocated on first `transcribe()` call
- **Graceful fallback** — alignment failures fall back to VAD segment timestamps

---

## Installation

```bash
# Install CohereX (primary STT)
pip install coherex

# QwenCleo (fallback) — already installed
pip install qwencleo-asr
```

### Requirements

| Requirement | CohereX | QwenCleo |
|-------------|---------|----------|
| GPU | NVIDIA CUDA ≥4 GB VRAM | NVIDIA CUDA ≥4 GB VRAM |
| CUDA | 11.8+ (tested 13.0) | 11.8+ (tested 13.0) |
| PyTorch | 2.8+ (tested 2.11.0+cu128) | 2.0+ (tested 2.11.0+cu128) |
| Disk | ~2 GB (VAD + alignment models) | ~4.1 GB (model weights) |
| HF Token | Required for gated model | Not required |

---

## Usage

### CohereX (Primary)

```python
from pathlib import Path
from kora.engines.stt import CohereXSTTEngine, CohereXConfig

# Default config (Arabic, CUDA, bfloat16)
engine = CohereXSTTEngine()

# Custom config
config = CohereXConfig(
    model_name="CohereLabs/cohere-transcribe-arabic-07-2026",
    device="cuda:0",
    compute_type="bfloat16",
    language="ar",
    batch_size=8,
    chunk_size=30,
    vad_method="pyannote",
)
engine = CohereXSTTEngine(config)

# Basic transcription
result = engine.transcribe(Path("audio.wav"), language="ar")
print(result.text)       # Transcribed text
print(result.language)   # "ar"
print(result.duration)   # 3.0 (seconds)

# With timestamps (forced alignment)
result = engine.transcribe_with_timestamps(Path("audio.wav"), language="ar")
for seg in result.segments:
    print(f"{seg['start']:.2f}s - {seg['end']:.2f}s: {seg['text']}")
```

### QwenCleo (Fallback)

```python
from pathlib import Path
from kora.engines.tts import QwenCleoSTTEngine

engine = QwenCleoSTTEngine(device="cuda:0")
result = engine.transcribe(Path("audio.wav"), language="ar")
print(result.text)
```

### Audio-Based Subtitle Generation

```python
from pathlib import Path
from kora.engines.subtitle import SubtitleGenerator
from kora.engines.stt import CohereXSTTEngine

# Transcribe audio → create timed subtitles
stt = CohereXSTTEngine()
gen = SubtitleGenerator()
track = gen.generate_from_audio(
    audio_path=Path("episode_audio.wav"),
    stt_engine=stt,
    episode_id="ep01",
    language="ar",
)

# Save as ASS or SRT
gen.save_ass(track, Path("subtitles.ass"))
gen.save_srt(track, Path("subtitles.srt"))
```

---

## Configuration

### CohereXConfig

| Parameter | Default | Description |
|-----------|---------|-------------|
| `model_name` | `"CohereLabs/cohere-transcribe-arabic-07-2026"` | HuggingFace model ID |
| `device` | `"cuda:0"` | PyTorch device |
| `compute_type` | `"bfloat16"` | Precision (`bfloat16`, `float16`, `float32`) |
| `language` | `"ar"` | Default language code |
| `batch_size` | `8` | VAD chunks per generate() call |
| `chunk_size` | `30` | Max seconds per chunk (Cohere limit: 35s) |
| `vad_method` | `"pyannote"` | VAD backend (`pyannote` or `silero`) |
| `download_root` | `None` | Cache directory for model files |
| `use_auth_token` | `None` | HuggingFace token for gated model |
| `max_new_tokens` | `256` | Max tokens per transcription |
| `punctuation` | `True` | Add punctuation to output |

### RTX 5000 Profile

```python
config = CohereXConfig(
    device="cuda:0",
    compute_type="bfloat16",  # Turing sm_75 supports bf16
    batch_size=8,
    chunk_size=30,
    vad_method="pyannote",  # Better accuracy than silero
)
engine = CohereXSTTEngine(config)
```

### VRAM Budget

| Component | CohereX | QwenCleo |
|-----------|---------|----------|
| Model weights | ~1.5 GB | ~4.08 GB |
| VAD model (Pyannote) | ~0.5 GB | N/A |
| Alignment model (wav2vec2) | ~1.2 GB | N/A |
| KV cache | ~0.3 GB | ~0.3 GB |
| CUDA overhead | ~0.5 GB | ~0.3 GB |
| **Total** | **~4.0 GB** | **~4.7 GB** |

Both fit comfortably on RTX 5000 (16 GB). CohereX uses less VRAM despite more features.

---

## Architecture

### Class Hierarchy

```
BaseSTTEngine (ABC)
├── CohereXSTTEngine       ← primary (Cohere Transcribe Arabic)
├── QwenCleoSTTEngine     ← fallback (Egyptian Arabic)
└── PlaceholderSTTEngine  ← test double
```

### Interface

```python
class BaseSTTEngine(ABC):
    @abstractmethod
    def transcribe(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe audio file to text."""

    @abstractmethod
    def transcribe_with_timestamps(self, audio_path: Path, language: str = "ar") -> STTResult:
        """Transcribe with word-level timestamps."""
```

### STTResult Model

```python
class STTResult(BaseModel):
    text: str = ""                    # Transcribed text
    segments: list[dict] = []         # Word-level timestamps (if available)
    language: str = "ar"              # Detected/provided language
    duration: float = 0.0             # Total duration in seconds
    confidence: float = 0.0           # Confidence score (0-1)
```

### CohereX Data Flow

```
Audio File → CohereXSTTEngine._ensure_model()
  ↓ (lazy load)
coherex.load_model(model_name, device, compute_type, vad_method)
  ↓
CohereAsrPipeline (model + VAD + processor)
  ↓
pipeline.transcribe(audio, language, chunk_size)
  ↓ (VAD segmentation)
vad_segments → merge_chunks(chunk_size) → batch transcribe
  ↓
TranscriptionResult(segments[{start, end, text}], language)
  ↓ (if timestamps requested)
coherex.align(segments, align_model, align_metadata, audio, device)
  ↓ (forced alignment via wav2vec2)
AlignedTranscriptionResult(segments[{start, end, text, words[]}])
  ↓
STTResult(text, language, segments, duration)
```

### Module Structure

```
kora/engines/stt.py          ← CohereXSTTEngine (primary)
kora/engines/tts.py          ← QwenCleoSTTEngine (fallback), BaseSTTEngine, STTResult
kora/engines/subtitle.py     ← SubtitleGenerator.generate_from_audio()
tests/unit/test_stt.py       ← 11 tests for CohereXSTTEngine
tests/unit/test_subtitle.py  ← 5 tests for generate_from_audio
```

---

## Lazy Loading

Both engines do **not** load the model on instantiation:

```python
# This does NOT load any model
engine = CohereXSTTEngine()

# Model loads here (first transcribe call)
result = engine.transcribe(audio)

# Subsequent calls reuse the loaded model
result = engine.transcribe(audio2)
```

Benefits:
- No GPU memory used until actually needed
- Safe to create engines in configuration/setup code
- Model stays loaded for the engine's lifetime (no repeated load/unload)

---

## Timestamp Extraction

### CohereX (Forced Alignment)

`transcribe_with_timestamps()` uses CohereX's VAD + forced alignment:

1. VAD segments audio into speech chunks
2. Each chunk transcribed via `pipeline.transcribe()`
3. `coherex.align()` applies wav2vec2 forced alignment
4. Returns word-level `{start, end, text, score}` per word
5. Falls back to VAD segment timestamps on alignment failure

```python
result = engine.transcribe_with_timestamps(audio)
# result.segments = [
#   {"start": 0.0, "end": 0.52, "text": "مرحبا"},
#   {"start": 0.52, "end": 1.10, "text": "بالعالم"},
# ]
# result.duration = 1.10
```

### QwenCleo (Forced Alignment)

`transcribe_with_timestamps()` uses the underlying `Qwen3ASRModel`:

1. Calls `model.transcribe(return_time_stamps=True)`
2. Extracts word-level `start`/`end` times from `ForcedAlignResult.words`
3. Falls back to basic `transcribe()` if timestamp extraction fails

---

## Language Mapping

| Input Code | CohereX | QwenCleo | Notes |
|-----------|---------|----------|-------|
| `"ar"` | `"ar"` (passed through) | `"Arabic"` | Egyptian Arabic (primary) |
| `"en"` | `"en"` (passed through) | `"English"` | English segments |
| `"msa"` | `"ar"` | `"Arabic"` | Modern Standard Arabic |
| `None` | Error (requires explicit) | `None` (auto-detect) | CohereX requires language |

**Important:** CohereX does not perform language detection — always pass an explicit language code.

---

## Error Handling

### ImportError (coherex not installed)

```python
engine = CohereXSTTEngine()
engine.transcribe(audio)
# ImportError: coherex is required for CohereXSTTEngine.
# Install with: pip install coherex
```

### ImportError (qwen-asr transformers conflict)

CohereX requires `transformers>=5.4.0`. If `qwen-asr` is installed with `transformers==4.57.6`, there will be a dependency conflict. Resolution:

```bash
pip install transformers>=5.4.0  # Upgrade transformers
# qwen-asr may need reinstall: pip install --force-reinstall qwen-asr
```

### Alignment Fallback

If forced alignment fails (e.g., short audio, no alignable characters):

```python
result = engine.transcribe_with_timestamps(audio)
# WARNING: Forced alignment failed, falling back to VAD segments: <error>
# result.segments = [{start, end, text}]  # VAD-level timestamps (less precise)
# result.text still contains the full transcription
```

### Unsupported Language

```python
result = engine.transcribe(audio, language="fr")
# ValueError: Unsupported language 'fr'. Cohere Transcribe supports: en, fr, de, es, ...
```

---

## Testing

### Unit Tests

| File | Tests | Coverage |
|------|-------|----------|
| `tests/unit/test_stt.py` | 11 | CohereXSTTEngine (config, lazy load, transcribe, timestamps, fallback) |
| `tests/unit/test_subtitle.py` | 5 | generate_from_audio (segments, empty, short filter, config) |
| `tests/unit/test_tts.py` | 11 | QwenCleoSTTEngine (existing) |

### Running Tests

```bash
# CohereX STT tests
pytest tests/unit/test_stt.py -v

# Subtitle audio tests
pytest tests/unit/test_subtitle.py::TestGenerateFromAudio -v

# QwenCleo tests
pytest tests/unit/test_tts.py::TestQwenCleoSTTEngine -v

# All STT-related tests
pytest tests/unit/test_stt.py tests/unit/test_subtitle.py tests/unit/test_tts.py -v
```

---

## Integration Points

### Subtitle Generation

```
Audio → CohereXSTTEngine.transcribe_with_timestamps()
  → STTResult.segments[{start, end, text}]
  → SubtitleGenerator.generate_from_audio()
  → SubtitleTrack
  → ASS/SRT export
  → FFmpeg burn-in
```

### Script Verification (QC)

```
Approved Script → CohereXSTTEngine.transcribe()
  → STTResult.text
  → compare with script
  → QC Rule: major mismatch → BLOCKER
```

### Post-Render Verification

After video rendering, audio can be re-transcribed to verify TTS output matches script.

---

## Comparison: CohereX vs QwenCleo vs Whisper

| Aspect | CohereX | QwenCleo-ASR | Whisper Large v3 |
|--------|---------|---------------|-----------------|
| Status | **Primary** | Fallback | Not used |
| Arabic WER | 25.87 | 19.85 (Egyptian) | 36.86 |
| VAD | Built-in (Pyannote/Silero) | External | External |
| Forced Alignment | ✅ (wav2vec2) | ✅ (internal) | ❌ |
| Diarization | ✅ (pyannote) | ❌ | ❌ |
| VRAM | ~4.0 GB | ~4.7 GB | ~3 GB |
| License | Apache-2.0 | Apache-2.0 | MIT |
| Language Detection | ❌ (requires explicit) | ✅ (auto-detect) | ✅ (auto-detect) |
| Package | `coherex` | `qwencleo-asr` | `openai-whisper` |

---

## Future Enhancements

| Item | Priority | Notes |
|------|----------|-------|
| Stream transcription | Medium | Real-time audio input |
| Batch transcription | Low | Multiple files in parallel |
| Custom vocabulary | Low | Football terms, character names |
| Confidence-based QC | Medium | Flag low-confidence segments |
| Diarization for multi-speaker | Low | Use CohereX's pyannote diarization |
| Egyptian dialect fine-tune | Low | Fine-tune CohereX on Egyptian data |
