# ComfyUI Integration Guide for Kora Studio

## Overview

Kora Studio integrates with ComfyUI for visual generation (images, video frames, lipsync).
This guide covers setup, configuration, and usage.

## Current Status (2026-09-18)

| Component | Status | Notes |
|-----------|--------|-------|
| ComfyUI installed | ✅ v0.36.0 | `D:\AI\ComfyUI` |
| PyTorch CUDA | ✅ 2.11.0+cu128 | System Python, venv inherits via `system-site-packages` |
| GPU detection | ✅ cuda:0 | Quadro RTX 5000, 16GB |
| ComfyUI requirements | ✅ Installed | 29 packages in venv |
| FLUX.1 dev FP8 | ⏳ Not downloaded | ~12GB, needs manual browser download |
| T5 text encoder | ⏳ Not downloaded | ~5GB, needs manual browser download |
| AniPortrait | ⏳ Not downloaded | ~6-8GB, future work |

## Prerequisites

1. **ComfyUI installed and running**
   - Location: `D:\AI\ComfyUI`
   - Default URL: `http://localhost:8188`
   - Must have API access enabled

2. **Required models** (download to `D:\AI\ComfyUI\models\`):
   - **FLUX.1 dev FP8** (~12GB) — for image generation
     - Path: `D:\AI\ComfyUI\models\checkpoints\flux1-dev-fp8.safetensors`
     - Source: https://huggingface.co/black-forest-labs/FLUX.1-dev (gated, requires auth)
     - Alternative: https://huggingface.co/AiAF/flux1-dev-fp8.safetensors (non-gated)
   - **T5 text encoder** (~5GB) — required by FLUX
     - Path: `D:\AI\ComfyUI\models\text_encoders\t5xxl_fp8_e4m3fn.safetensors`
     - Source: https://huggingface.co/comfyanonymous/flux_text_encoders

3. **Hardware requirements**:
   - GPU: NVIDIA with 16GB+ VRAM (RTX 5000 ✅)
   - Sequential execution (GPU concurrency = 1)
   - BF16 routing for Turing architecture (sm_75)

## Installation

### What's Already Done

```
D:\AI\ComfyUI\                          # ComfyUI v0.36.0
├── models/
│   ├── checkpoints/                    # ⏳ Empty (needs FLUX model)
│   ├── text_encoders/                  # ⏳ Empty (needs T5 model)
│   ├── configs/                        # 11 config files
│   └── ... (26 model directories)
├── extra_model_paths.yaml              # ✅ Configured for Kora
├── main.py                             # Entry point
└── requirements.txt                    # ✅ Installed in venv
```

### PyTorch CUDA Setup

The Kora Studio venv uses `system-site-packages` to inherit the system Python's CUDA PyTorch:

```
System Python:  PyTorch 2.11.0+cu128 (CUDA ✅)
Kora venv:      Inherits system PyTorch via pyvenv.cfg
```

If you recreate the venv, ensure `include-system-site-packages = true` in `.venv/pyvenv.cfg`.

## Configuration

### Kora Studio Config

```bash
# Set ComfyUI URL
kora config --set comfyui_url=http://localhost:8188

# Verify connection
kora validate
```

### ComfyUI Startup (RTX 5000)

```bash
# Start ComfyUI with GPU support
python D:\AI\ComfyUI\main.py --listen 0.0.0.0 --port 8188 --force-fp16

# Or with low VRAM mode
python D:\AI\ComfyUI\main.py --listen 0.0.0.0 --port 8188 --force-fp16 --lowvram
```

### Model Download (Manual)

Since the models are large (~17GB total), download via browser:

**Step 1: FLUX.1 dev FP8 (~12GB)**
```
1. Visit: https://huggingface.co/black-forest-labs/FLUX.1-dev
2. Accept model terms (requires HuggingFace account)
3. Download: flux1-dev-fp8.safetensors
4. Place in: D:\AI\ComfyUI\models\checkpoints\
```

**Step 2: T5 Text Encoder (~5GB)**
```
1. Visit: https://huggingface.co/comfyanonymous/flux_text_encoders
2. Download: t5xxl_fp8_e4m3fn.safetensors
3. Place in: D:\AI\ComfyUI\models\text_encoders\
```

**Alternative (non-gated FLUX):**
```
1. Visit: https://huggingface.co/AiAF/flux1-dev-fp8.safetensors
2. Download the .safetensors file
3. Rename to: flux1-dev-fp8.safetensors
4. Place in: D:\AI\ComfyUI\models\checkpoints\
```

## Usage

### Generate Image

```bash
# Generate character image
kora visual generate \
  --prompt "Egyptian man in kitchen, friendly expression" \
  --character kareem \
  --output projects/.kora/outputs/ep001/visuals/
```

### Via API

```python
import httpx

# Generate image via ComfyUI API
response = httpx.post(
    "http://localhost:8188/prompt",
    json={
        "prompt": {
            "1": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": {"ckpt_name": "flux1-dev-fp8.safetensors"},
            },
            "2": {
                "class_type": "CLIPTextEncode",
                "inputs": {"text": "Egyptian man, friendly expression"},
            },
        }
    },
)
```

## VRAM Budget

| Component | VRAM | Status |
|-----------|------|--------|
| FLUX.1 FP8 | ~13GB | ⏳ Needs model download |
| Ollama (qwen3.5:9b) | ~5.5GB | ✅ Available |
| NAMAA (Chatterbox) | ~3GB | ✅ Available |
| **Max concurrent** | **1 model** | GPU concurrency = 1 |

## Troubleshooting

### "CUDA not available"

```bash
# Verify PyTorch CUDA
python -c "import torch; print(torch.cuda.is_available())"

# Should print: True
# If False, check pyvenv.cfg has include-system-site-packages = true
```

### "No checkpoint found"

Download FLUX.1 dev FP8 (see Model Download section above).

### "Connection refused"

```bash
# Start ComfyUI
python D:\AI\ComfyUI\main.py --listen 0.0.0.0 --port 8188

# Verify it's running
curl http://localhost:8188/system_stats
```

### "Out of memory"

1. Reduce image resolution (512x512 instead of 1024x1024)
2. Use `--lowvram` flag
3. Ensure only one model is loaded at a time

### Turing GPU Issues (RTX 5000)

```bash
# Force FP16 mode (recommended for sm_75)
python main.py --force-fp16

# Or set environment variable
set PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
```

## Architecture

```
Kora Studio CLI
    │
    ▼
ComfyUIVisualEngine (kora/engines/visual.py)
    │
    ▼
ComfyUIProvider (kora/providers/comfyui.py)
    │
    ▼
ComfyUI REST API (localhost:8188)
    │
    ▼
Flux FP8 Workflow
├── CheckpointLoaderSimple (flux1-dev-fp8.safetensors)
├── FluxGuidance (prompt conditioning)
├── BasicGuider + BasicScheduler
├── SamplerCustomAdvanced (20-30 steps)
├── VAEDecode
└── SaveImage
```

## References

- ComfyUI: https://github.com/comfyanonymous/ComfyUI
- FLUX.1: https://huggingface.co/black-forest-labs/FLUX.1-dev
- ADR-013: `docs/ADR-013-video-workflow-rtx5000.md`
- Kora Visual Engine: `kora/engines/visual.py`
