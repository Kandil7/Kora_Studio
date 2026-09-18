# STT Integration — QwenCleo-ASR

**Added:** v1.1.0
**Engine:** `QwenCleoSTTEngine` in `kora/engines/tts.py`
**Model:** `mohammedaly22/QwenCleo-ASR` (1.7B params, Apache-2.0)
**Status:** Production-ready

---

## Overview

QwenCleo-ASR is the speech-to-text engine for Kora Studio, replacing the earlier Whisper placeholder. It is purpose-built for Egyptian Arabic and Arabic/English code-switching — the exact dialect mix used in Kora's comedy scripts.

### Why QwenCleo-ASR

| Model | WER (overall) | WER (code-switching) | Egyptian Arabic | License |
|-------|--------------|---------------------|----------------|---------|
| **QwenCleo-ASR** | **19.85%** | **20.75%** | **Purpose-built** | Apache-2.0 |
| Metro-ASR Small | 28.15% | 28.71% | Arabic general | Apache-2.0 |
| Whisper Medium | 63.94% | 50.54% | Poor dialect handling | MIT |
| whisper-large-v3-turbo | — | — | MSA-leaning | MIT |

QwenCleo-ASR achieves the lowest WER on Egyptian Arabic benchmarks and handles code-switching (Arabic ↔ English) naturally — critical for Kora's comedy scripts that mix dialects.

### Key Features

- **Egyptian-aware normalization** — handles dialect-specific text normalization
- **Code-switching** — seamless Arabic ↔ English transcription
- **Word-level timestamps** — forced alignment for subtitle timing
- **Lazy model loading** — GPU memory only allocated on first `transcribe()` call
- **Falls back gracefully** — timestamp extraction failures fall back to basic transcription

---

## Installation

```bash
# Install the STT dependency
pip install qwencleo-asr

# Or via Kora's optional dependency
pip install -e ".[stt]"
```

### Requirements

- **GPU:** NVIDIA CUDA GPU with ≥4 GB VRAM (RTX 5000 16GB recommended)
- **CUDA:** 11.8+ (tested with CUDA 13.0)
- **PyTorch:** 2.0+ (tested with 2.11.0+cu128)
- **Disk:** ~3.5 GB for model weights (downloaded on first use)

---

## Usage

### Basic Transcription

```python
from pathlib import Path
from kora.engines.tts import QwenCleoSTTEngine

engine = QwenCleoSTTEngine(device="cuda:0")
result = engine.transcribe(Path("audio.wav"))

print(result.text)       # Transcribed text
print(result.language)   # Detected language ("Arabic", "English")
```

### With Timestamps

```python
result = engine.transcribe_with_timestamps(Path("audio.wav"))

for segment in result.segments:
    print(f"{segment['start']:.2f}s - {segment['end']:.2f}s: {segment['text']}")
```

### Language Hints

```python
# Arabic (default)
result = engine.transcribe(audio, language="ar")

# English
result = engine.transcribe(audio, language="en")

# MSA (maps to Arabic internally)
result = engine.transcribe(audio, language="msa")

# Auto-detect (pass None)
result = engine.transcribe(audio, language=None)
```

---

## Configuration

### Constructor Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `model_id` | `"mohammedaly22/QwenCleo-ASR"` | HuggingFace model identifier |
| `device` | `"cuda:0"` | PyTorch device (GPU) |
| `dtype` | `"bfloat16"` | Model precision (bfloat16 recommended for Turing+) |
| `max_new_tokens` | `256` | Maximum tokens to generate per transcription |

### RTX 5000 Profile

```python
engine = QwenCleoSTTEngine(
    model_id="mohammedaly22/QwenCleo-ASR",
    device="cuda:0",
    dtype="bfloat16",      # Turing sm_75 supports bf16
    max_new_tokens=512,    # Increase for longer segments
)
```

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Model weights | ~3.4 GB |
| KV cache | ~0.5 GB |
| Audio embeddings | ~0.1 GB |
| Runtime overhead | ~0.5 GB |
| **Total** | **~4.5 GB** |

Fits comfortably on RTX 5000 (16 GB). Leaves ~11.5 GB for other engines.

---

## Architecture

### Class Hierarchy

```
BaseSTTEngine (ABC)
├── QwenCleoSTTEngine    ← production (Egyptian Arabic)
└── PlaceholderSTTEngine ← test double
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

### Data Flow

```
Audio File → QwenCleoSTTEngine._ensure_model()
  ↓ (lazy load)
QwenCleoASR(model_id, device, dtype)
  ↓
asr.transcribe(audio, language, normalize)
  ↓
STTResult(text, language, duration, confidence)
  ↓ (if timestamps requested)
Qwen3ASRModel.transcribe(return_time_stamps=True)
  ↓
ForcedAlignResult → segments[{start, end, text}]
```

---

## Lazy Loading

QwenCleoSTTEngine does **not** load the model on instantiation. The model is loaded on the first call to `transcribe()` or `transcribe_with_timestamps()`.

```python
# This does NOT load the model
engine = QwenCleoSTTEngine()

# Model loads here (first transcribe call)
result = engine.transcribe(audio)

# Subsequent calls reuse the loaded model
result = engine.transcribe(audio2)
```

This means:
- No GPU memory used until actually needed
- Safe to create engines in configuration/setup code
- Model stays loaded for the engine's lifetime (no repeated load/unload)

---

## Timestamp Extraction

`transcribe_with_timestamps()` uses the underlying `Qwen3ASRModel` with forced alignment:

1. Calls `model.transcribe(return_time_stamps=True)`
2. Extracts word-level `start`/`end` times from `ForcedAlignResult.words`
3. Returns segments as `[{start, end, text}, ...]`
4. Falls back to basic `transcribe()` if timestamp extraction fails

```python
result = engine.transcribe_with_timestamps(audio)
# result.segments = [
#   {"start": 0.0, "end": 0.52, "text": "مرحبا"},
#   {"start": 0.52, "end": 1.10, "text": "بيك"},
# ]
# result.duration = 1.10  # From last segment's end time
```

---

## Language Mapping

| Input Code | Mapped To | Notes |
|-----------|-----------|-------|
| `"ar"` | `"Arabic"` | Egyptian Arabic (primary) |
| `"en"` | `"English"` | English segments |
| `"msa"` | `"Arabic"` | Modern Standard Arabic |
| `None` | `None` | Auto-detect by model |
| other | passed through | Model handles unknown codes |

---

## Error Handling

### ImportError

If `qwencleo-asr` is not installed:

```python
engine = QwenCleoSTTEngine()
engine.transcribe(audio)
# ImportError: qwencleo-asr is required for QwenCleoSTTEngine.
# Install with: pip install qwencleo-asr
```

### Timestamp Fallback

If forced alignment fails:

```python
result = engine.transcribe_with_timestamps(audio)
# WARNING: Timestamp extraction failed, falling back to basic: <error>
# result.segments = []  # Empty — no timestamps
# result.text still contains the transcription
```

---

## Testing

### Unit Tests

11 tests in `tests/unit/test_tts.py::TestQwenCleoSTTEngine`:

| Test | What it verifies |
|------|-----------------|
| `test_init_defaults` | Default constructor parameters |
| `test_init_custom` | Custom constructor parameters |
| `test_transcribe_calls_model` | Basic transcription flow |
| `test_transcribe_language_mapping` | Language code mapping (ar, en, msa) |
| `test_transcribe_import_error` | ImportError when package missing |
| `test_transcribe_with_timestamps` | Word-level timestamp extraction |
| `test_transcribe_with_timestamps_fallback` | Graceful fallback on timestamp failure |
| `test_transcribe_returns_stt_result` | Returns correct STTResult type |
| `test_lazy_model_loading` | Model not loaded until transcribe() |
| `test_model_loaded_once` | Single instantiation across calls |
| `test_implements_base_stt` | Implements BaseSTTEngine interface |

### Running Tests

```bash
# STT-specific tests
pytest tests/unit/test_tts.py::TestQwenCleoSTTEngine -v

# Full test suite
pytest tests/unit/ -v
```

---

## Integration Points

### Subtitle Generation

STT timestamps feed into subtitle timing:

```
Audio → QwenCleoSTTEngine.transcribe_with_timestamps()
  → segments[{start, end, text}]
  → SubtitleEngine (ASS/SRT generation)
```

### Script Verification (QC)

Transcription compared against approved script:

```
Approved Script → QwenCleoSTTEngine.transcribe()
  → STTResult.text
  → compare with script
  → QC Rule: major mismatch → BLOCKER
```

### Post-Render Verification

After video rendering, audio can be re-transcribed to verify TTS output matches script.

---

## Comparison with Previous Approach

| Aspect | Whisper (Placeholder) | QwenCleo-ASR |
|--------|----------------------|---------------|
| Status | Placeholder only | Production-ready |
| Egyptian WER | ~64% | 19.85% |
| Code-switching | Poor | 20.75% WER |
| Timestamps | None | Word-level forced alignment |
| VRAM | ~3 GB | ~4.5 GB |
| License | MIT | Apache-2.0 |
| Normalization | None | Egyptian-aware |

---

## Future Enhancements

| Item | Priority | Notes |
|------|----------|-------|
| Stream transcription | Medium | Real-time audio input |
| Batch transcription | Low | Multiple files in parallel |
| Custom vocabulary | Low | Football terms, character names |
| Confidence-based QC | Medium | Flag low-confidence segments |
