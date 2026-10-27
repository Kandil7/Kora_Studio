# Model Registry — Every Model for Kora Studio

**Last updated:** 2026-09-18
**Hardware:** Dell Precision 7740, RTX 5000 16GB, 32GB RAM, 1TB NVMe

---

## Overview

Kora Studio uses **7 model families** across 6 tasks. This document lists every model, its purpose, size, where to get it, and VRAM requirements.

| # | Task | Model | Size | VRAM | Status |
|---|------|-------|------|------|--------|
| 1 | LLM (Script Gen) | Qwen 3.5 9B | ~5.4 GB | ~6 GB | ✅ Running |
| 2 | TTS (Voice) | edge-tts | Cloud API | 0 GB | ✅ Running |
| 2b | TTS (Voice Clone) | NAMAA-Egyptian-TTS | ~2.1 GB | ~3 GB | ✅ Wired |
| 3 | STT (Transcription) | CohereX (Primary) | ~3.3 GB | ~4.0 GB | ✅ Wired (model gated) |
| 3b | STT (Fallback) | QwenCleo-ASR | ~4.1 GB | ~4.7 GB | ✅ Ready |
| 4 | Visual (Images) | FLUX.1 dev FP8 | ~13 GB | ~13 GB | ⚠️ Needs Install |
| 5 | Video (Motion) | Wan 2.2 Ti2V 5B FP16 | ~10 GB | ~10 GB | ⚠️ Needs Install |

**Total download: ~37.9 GB** (all models combined)
**Total VRAM at peak (sequential): ~13 GB** (never all loaded simultaneously)

---

## 1. LLM — Script Generation & Comedy Review

### Model: Qwen 3.5 9B (via Ollama)

| Field | Value |
|-------|-------|
| **Purpose** | Generate Arabic comedy scripts, review comedy quality, generate metadata |
| **Model ID** | `qwen3.5:9b` (Ollama) |
| **Parameters** | 9 billion |
| **Quantization** | Q4_K_M (Ollama default) |
| **File Size** | ~5.4 GB |
| **Format** | GGUF (Ollama manages) |
| **License** | Apache-2.0 (Qwen) |
| **VRAM** | ~6 GB (weights + KV cache) |
| **Source** | https://ollama.com/library/qwen3.5 |

### How to Download

```bash
# Pull via Ollama (downloads automatically)
ollama pull qwen3.5:9b

# Verify
ollama list
ollama run qwen3.5:9b "Say hello in Arabic"
```

### Where It's Used

| Component | Usage |
|-----------|-------|
| `OllamaScriptEngine` | Generate script from brief (dialogue, stage directions, metadata) |
| `ComedyReviewEngine` | Score comedy quality (≥7.0 gate), suggest rewrites |
| `OllamaProvider` | Generic LLM inference for any text task |

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Model weights (Q4) | ~5.4 GB |
| KV cache (context 8K) | ~0.5 GB |
| CUDA overhead | ~0.1 GB |
| **Total** | **~6 GB** |

---

## 2. TTS — Text-to-Speech (Voice Synthesis)

### Model A: edge-tts (Primary — Cloud API)

| Field | Value |
|-------|-------|
| **Purpose** | Convert dialogue text to Egyptian Arabic audio |
| **Provider** | Microsoft Azure Neural TTS (free, no API key) |
| **Voices** | `ar-EG-SalmaNeural` (female), `ar-EG-ShakirNeural` (male) |
| **File Size** | 0 GB (cloud API) |
| **Format** | MP3 streaming |
| **License** | Free (Microsoft terms) |
| **VRAM** | 0 GB (runs on Microsoft servers) |
| **Source** | `pip install edge-tts` |

### How to Install

```bash
pip install edge-tts
```

### Where It's Used

| Component | Usage |
|-----------|-------|
| `EdgeTTSEngine.synthesize()` | Single dialogue line → audio file |
| `EdgeTTSEngine.synthesize_batch()` | Multiple lines → audio files with durations |
| Pipeline assembler | Default TTS provider for all episodes |

### Features

- SHA256 caching: repeated text with same voice reuses cached audio
- Retry with exponential backoff (3 retries, 2s base delay)
- No GPU required, no model download needed
- Works immediately after `pip install edge-tts`

---

### Model B: NAMAA-Egyptian-TTS (Production — Voice Cloning)

| Field | Value |
|-------|-------|
| **Purpose** | Egyptian dialect TTS with voice cloning (Kory's unique voice) |
| **Model ID** | `NAMAA-Space/NAMAA-Egyptian-TTS` |
| **Parameters** | 535 million |
| **Base** | Chatterbox Multilingual TTS |
| **File Size** | ~2.1 GB |
| **Format** | Safetensors |
| **License** | MIT |
| **VRAM** | ~3 GB |
| **Source** | https://huggingface.co/NAMAA-Space/NAMAA-Egyptian-TTS |

### How to Download

```bash
# Install chatterbox-tts
pip install chatterbox-tts

# Model downloads automatically on first use (lazy load)
# Or pre-download:
python -c "
from huggingface_hub import snapshot_download
snapshot_download('NAMAA-Space/NAMAA-Egyptian-TTS', cache_dir='models/namaa')
"
```

### Where It's Used

| Component | Usage |
|-----------|-------|
| `NamaaTTSProvider` | Lazy-load model, provide to pipeline |
| `Pipeline assembler` | Falls back to edge-tts if NAMAA fails |
| Kory voice cloning | 10-30 sec reference audio → clone voice |

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Base model (Chatterbox) | ~1.5 GB |
| T3 Egyptian weights | ~0.6 GB |
| KV cache | ~0.5 GB |
| CUDA overhead | ~0.4 GB |
| **Total** | **~3 GB** |

### Voice Cloning

```python
from kora.providers.namaa import NamaaTTSProvider

provider = NamaaTTSProvider()
model = provider.get_engine()  # Lazy loads on first call

# Clone Kory's voice from reference audio
result = model.generate(
    text="يلا نبدأ الحلقة النهارده",
    audio_prompt_path="assets/kory_voice_sample.wav",  # 10-30 sec reference
)
```

---

## 3. STT — Speech-to-Text (Transcription)

### Model A: CohereX (Primary — Cohere Transcribe Arabic)

| Field | Value |
|-------|-------|
| **Purpose** | Transcribe audio to text, forced alignment, diarization |
| **Model ID** | `CohereLabs/cohere-transcribe-arabic-07-2026` |
| **Package** | `coherex` |
| **Parameters** | Unknown (Cohere proprietary) |
| **File Size** | ~1.5 GB (model) + ~0.5 GB (VAD) + ~1.2 GB (alignment) |
| **Format** | Safetensors (BFloat16) |
| **License** | Apache-2.0 |
| **WER** | 25.87% avg (Arabic benchmarks) |
| **VRAM** | ~4.0 GB |
| **Source** | https://huggingface.co/CohereLabs/cohere-transcribe-arabic-07-2026 |

### How to Download

```bash
# Install CohereX package
pip install coherex

# Model downloads automatically on first transcribe() call
# Requires HuggingFace token + terms acceptance for gated model
# Set token: huggingface-cli login

# Pre-download (optional):
python -c "
from huggingface_hub import snapshot_download
snapshot_download('CohereLabs/cohere-transcribe-arabic-07-2026')
"
```

### Downloaded Files

| File | Size | Purpose |
|------|------|---------|
| Model weights (BFloat16) | ~1.5 GB | ASR model |
| Pyannote VAD | ~0.5 GB | Voice Activity Detection |
| Wav2vec2 alignment | ~1.2 GB | Forced alignment (Arabic) |
| Processor/tokenizer | ~0.1 GB | Audio preprocessing |
| **Total** | **~3.3 GB** | |

### Where It's Used

| Component | Usage |
|-----------|-------|
| `CohereXSTTEngine.transcribe()` | Audio → text transcription |
| `CohereXSTTEngine.transcribe_with_timestamps()` | Audio → text + word timestamps (forced alignment) |
| `SubtitleGenerator.generate_from_audio()` | Audio → timed subtitles |
| QC verification | Compare TTS output vs approved script |
| Post-render verification | Validate audio matches script |

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Model weights (BFloat16) | ~1.5 GB |
| VAD model (Pyannote) | ~0.5 GB |
| Alignment model (wav2vec2) | ~1.2 GB |
| KV cache | ~0.3 GB |
| CUDA overhead | ~0.5 GB |
| **Total** | **~4.0 GB** |

### Cache Location

```
D:\AI\Models\HuggingFace\hub\models--CohereLabs--cohere-transcribe-arabic-07-2026\   (HF_HUB_CACHE)
WSL: /mnt/d/AI/Models/HuggingFace/hub/models--CohereLabs--cohere-transcribe-arabic-07-2026/
```

---

### Model B: QwenCleo-ASR (Fallback — Egyptian Arabic)

| Field | Value |
|-------|-------|
| **Purpose** | Fallback STT for Egyptian Arabic (lower WER on dialect) |
| **Model ID** | `mohammedaly22/QwenCleo-ASR` |
| **Base** | `Qwen/Qwen3-ASR-1.7B` |
| **Parameters** | 2 billion (listed as 1.7B) |
| **File Size** | ~4.08 GB (model.safetensors) |
| **Total Repo** | ~4.1 GB (including tokenizer, config) |
| **Format** | Safetensors (BF16) |
| **License** | Apache-2.0 |
| **WER** | 19.85% overall, 20.75% code-switching |
| **VRAM** | ~4.7 GB |
| **Source** | https://huggingface.co/mohammedaly22/QwenCleo-ASR |

### How to Download

```bash
# Install the package
pip install qwencleo-asr

# Model downloads automatically on first transcribe() call
# Or pre-download:
python -c "
from huggingface_hub import snapshot_download
snapshot_download('mohammedaly22/QwenCleo-ASR', cache_dir='models/qwencleo')
"
```

### Where It's Used

| Component | Usage |
|-----------|-------|
| `QwenCleoSTTEngine.transcribe()` | Audio → text transcription |
| `QwenCleoSTTEngine.transcribe_with_timestamps()` | Audio → text + word timestamps |
| QC verification | Fallback for precision-critical verification |

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Model weights (BF16) | ~4.08 GB |
| KV cache | ~0.3 GB |
| Audio embeddings | ~0.1 GB |
| CUDA overhead | ~0.2 GB |
| **Total** | **~4.7 GB** |

### Cache Location

```
D:\AI\Models\HuggingFace\hub\models--mohammedaly22--QwenCleo-ASR\   (HF_HUB_CACHE)
WSL: /mnt/d/AI/Models/HuggingFace/hub/models--mohammedaly22--QwenCleo-ASR/
```

---

## 4. Visual — Image Generation

### Model: FLUX.1 dev FP8 (via ComfyUI)

| Field | Value |
|-------|-------|
| **Purpose** | Generate character images, scene visuals, thumbnails |
| **Model ID** | `black-forest-labs/FLUX.1-dev` (FP8 quantized) |
| **Parameters** | ~12 billion |
| **File Size** | ~13 GB |
| **Format** | Safetensors (FP8) |
| **License** | FLUX.1 dev license (non-commercial) |
| **VRAM** | ~13 GB |
| **Source** | ComfyUI model manager or HuggingFace |

### How to Download

```bash
# Option 1: ComfyUI Manager
# Open ComfyUI → Manager → Install Models → FLUX.1 dev FP8

# Option 2: Manual download
# Download flux1-dev-fp8.safetensors (~13GB)
# Place in: ComfyUI/models/checkpoints/

# Option 3: HuggingFace
pip install huggingface_hub
python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(
    repo_id='black-forest-labs/FLUX.1-dev',
    filename='flux1-dev-fp8.safetensors',
    local_dir='ComfyUI/models/checkpoints/'
)
"
```

### Where It's Used

| Component | Usage |
|-----------|-------|
| `ComfyUIVisualEngine._build_image_workflow()` | Build ComfyUI API workflow |
| `kora visual generate` CLI | Generate image from prompt |
| `kora workflow run` CLI | Run full ComfyUI workflow |

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Model weights (FP8) | ~13 GB |
| CLIP text encoder | ~0.5 GB (merged in FP8) |
| VAE decoder | ~0.3 GB (merged in FP8) |
| KV cache | ~0.5 GB |
| CUDA overhead | ~0.2 GB |
| **Total** | **~13 GB** |

### ⚠️ Warning

FLUX.1 dev FP8 **requires ~13 GB VRAM**. On RTX 5000 (16 GB), only ~3 GB headroom remains. Cannot run simultaneously with other GPU models.

**Recommended workflow:**
1. Unload Ollama (release ~6 GB)
2. Load FLUX.1 dev (use ~13 GB)
3. Generate images
4. Unload FLUX.1 dev
5. Reload Ollama

### ComfyUI Workflow

```python
from kora.engines.visual import ComfyUIVisualEngine, VisualRequest

engine = ComfyUIVisualEngine()
request = VisualRequest(
    prompt="Kory the comedian, Egyptian, standing on stage, dramatic lighting",
    width=1024,
    height=768,
    steps=20,
    cfg_scale=3.5,
)
result = engine.generate(request)
```

---

## 5. Video — Motion Generation

### Model: Wan 2.2 Ti2V 5B FP16 (via ComfyUI)

| Field | Value |
|-------|-------|
| **Purpose** | Generate short video clips from images + text |
| **Model ID** | `wan2.2-ti2v-5b-fp16.safetensors` |
| **Parameters** | 5 billion |
| **File Size** | ~10 GB |
| **Format** | Safetensors (FP16) |
| **License** | Apache-2.0 (Wan) |
| **VRAM** | ~10 GB |
| **Source** | ComfyUI model manager or HuggingFace |

### How to Download

```bash
# Option 1: ComfyUI Manager
# Open ComfyUI → Manager → Install Models → Wan 2.2 Ti2V 5B

# Option 2: Manual download
# Download wan2.2-ti2v-5b-fp16.safetensors (~10GB)
# Place in: ComfyUI/models/checkpoints/

# Option 3: HuggingFace
python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(
    repo_id='Wan-AI/Wan2.2-T2V-5B',
    filename='wan2.2-ti2v-5b-fp16.safetensors',
    local_dir='ComfyUI/models/checkpoints/'
)
"
```

### Where It's Used

| Component | Usage |
|-----------|-------|
| `ComfyUIVideoEngine._build_workflow()` | Build Wan 2.2 ComfyUI workflow |
| `ComfyUIVideoEngine.generate_video()` | Image + prompt → video clip |
| Scene video generation | Multiple scenes → sequential video clips |

### VRAM Budget

| Component | Estimated |
|-----------|-----------|
| Model weights (FP16) | ~10 GB |
| Text encoder | ~1 GB |
| VAE decoder | ~0.5 GB |
| KV cache | ~0.5 GB |
| CUDA overhead | ~0.2 GB |
| **Total** | **~10 GB** |

### ⚠️ Warning

Wan 2.2 **requires ~10 GB VRAM**. On RTX 5000 (16 GB), only ~6 GB headroom remains. Cannot run simultaneously with FLUX or Ollama.

**Recommended workflow:**
1. Unload all GPU models
2. Load Wan 2.2 (use ~10 GB)
3. Generate video clips
4. Unload Wan 2.2
5. Reload other models as needed

---

## Summary: Download Checklist

### Required (Core Pipeline)

| # | Model | Command | Size | Priority |
|---|-------|---------|------|----------|
| 1 | Qwen 3.5 9B | `ollama pull qwen3.5:9b` | 5.4 GB | ✅ Done |
| 2 | edge-tts | `pip install edge-tts` | 0 GB | ✅ Done |
| 3 | CohereX (Primary STT) | `pip install coherex` | 3.3 GB | ✅ Wired (model gated) |
| 4 | QwenCleo (Fallback STT) | `pip install qwencleo-asr` | 4.1 GB | ✅ Done |

### Optional (Production Quality)

| # | Model | Command | Size | Priority |
|---|-------|---------|------|----------|
| 5 | NAMAA-Egyptian-TTS | `pip install chatterbox-tts` | 2.1 GB | ✅ Wired |
| 6 | FLUX.1 dev FP8 | ComfyUI Manager | 13 GB | ⚠️ Needs Install |
| 7 | Wan 2.2 Ti2V 5B | ComfyUI Manager | 10 GB | ⚠️ Needs Install |

### Total Disk Space

| Category | Size |
|----------|------|
| Core models (LLM + STT) | ~12.8 GB |
| TTS (cloud) | 0 GB |
| Optional (NAMAA + FLUX + Wan) | ~25.1 GB |
| **Total (all models)** | **~37.9 GB** |
| Ollama cache overhead | ~1 GB |
| HuggingFace cache overhead | ~1 GB |
| **Grand Total** | **~39.9 GB** |

---

## VRAM Usage: Sequential vs Simultaneous

### Sequential (Recommended)

| Phase | Model Loaded | VRAM Used | VRAM Free |
|-------|-------------|-----------|-----------|
| Script Gen | Qwen 3.5 9B | 6 GB | 10 GB |
| TTS | edge-tts (cloud) | 0 GB | 16 GB |
| STT Verification | CohereX | 4.0 GB | 12.0 GB |
| Image Gen | FLUX.1 dev FP8 | 13 GB | 3 GB |
| Video Gen | Wan 2.2 Ti2V 5B | 10 GB | 6 GB |

**Peak VRAM (sequential): 13 GB** — fits RTX 5000 16 GB

### Simultaneous (⚠️ Will OOM)

| Model | VRAM |
|-------|------|
| Qwen 3.5 9B | 6 GB |
| CohereX | 4.0 GB |
| **Total** | **10.0 GB** |
| **Remaining** | **6.0 GB** |

Running LLM + STT simultaneously is possible. Adding NAMAA (3 GB) would cause OOM.

**Recommendation:** Run models sequentially, not simultaneously.

---

## Model Selection Order (per Model Management doc)

```
Capability
  → Arabic/Egyptian suitability
  → Quality/consistency
  → VRAM compatibility
  → Reliability
  → Speed
  → License/usage suitability
```

### Current Selections

| Capability | Primary | Fallback | Rationale |
|-----------|---------|----------|-----------|
| LLM | Qwen 3.5 9B | — | Best Arabic 9B model, fits 16GB |
| TTS | edge-tts | NAMAA-Egyptian-TTS | edge-tts = instant; NAMAA = voice cloning |
| STT | CohereX | QwenCleo-ASR | CohereX = pipeline simplicity (VAD+ASR+alignment); QwenCleo = lower WER on Egyptian |
| Visual | FLUX.1 dev FP8 | — | Best open-source image gen |
| Video | Wan 2.2 Ti2V 5B | — | Best open-source video gen |

---

## First-Time Setup Script

```bash
#!/bin/bash
# setup-models.sh — Download all models for Kora Studio

echo "=== 1. LLM (Ollama) ==="
ollama pull qwen3.5:9b

echo "=== 2. TTS (edge-tts) ==="
pip install edge-tts

echo "=== 3. STT Primary (CohereX) ==="
pip install coherex
# Requires: huggingface-cli login (for gated model)

echo "=== 4. STT Fallback (QwenCleo) ==="
pip install qwencleo-asr

echo "=== 5. TTS Voice Clone (NAMAA) ==="
pip install chatterbox-tts

echo "=== 6. Verify ==="
ollama list
python -c "import edge_tts; print('edge-tts OK')"
python -c "import coherex; print('CohereX OK')"
python -c "from qwencleo_asr import QwenCleoASR; print('QwenCleo OK')"
python -c "from chatterbox import mtl_tts; print('Chatterbox OK')"

echo "=== Done ==="
echo "For FLUX and Wan 2.2, install ComfyUI and download via Manager"
```
