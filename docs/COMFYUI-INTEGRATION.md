# ComfyUI Integration Guide for Kora Studio

## Overview

Kora Studio integrates with ComfyUI for visual generation (images, video frames, lipsync).
This guide covers setup, configuration, and usage.

## Prerequisites

1. **ComfyUI installed and running**
   - Default URL: `http://localhost:8188`
   - Must have API access enabled

2. **Required models** (download to ComfyUI/models/):
   - **FLUX.1 dev FP8** (~13GB VRAM) — for image generation
     - Path: `ComfyUI/models/checkpoints/flux1-dev-fp8.safetensors`
     - Source: https://huggingface.co/ComfyUI-Org/flux1-dev/tree/main
   
   - **AniPortrait** (~6-8GB VRAM) — for video/lipsync
     - Path: `ComfyUI/models/aniportrait/`
     - Source: https://github.com/Zejun-Yang/AniPortrait

3. **Hardware requirements**:
   - GPU: NVIDIA with 16GB+ VRAM (RTX 5000 works)
   - Sequential execution (not parallel)
   - BF16 routing for Turing architecture (sm_75)

## Installation

### Option 1: Local Install

```bash
# Clone ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI

# Install dependencies
pip install -r requirements.txt

# Download models (see Prerequisites)

# Start ComfyUI
python main.py --listen 0.0.0.0 --port 8188
```

### Option 2: Docker

```bash
# Using Docker with GPU support
docker run --gpus all -p 8188:8188 \
  -v ./models:/workspace/models \
  comfyui:latest
```

## Configuration

### Kora Studio Config

```bash
# Set ComfyUI URL
kora config --set comfyui_url=http://localhost:8188

# Verify connection
kora validate
```

### ComfyUI Settings

For Turing GPUs (RTX 5000), add to ComfyUI startup:

```bash
python main.py --listen 0.0.0.0 --port 8188 --force-fp16
```

## Usage

### Generate Image

```bash
# Generate character image
kora visual generate \
  --prompt "Egyptian man in kitchen, friendly expression" \
  --character kareem \
  --output projects/.kora/outputs/ep001/visuals/

# Generate with specific model
kora visual generate \
  --prompt "..." \
  --model flux1-dev-fp8 \
  --steps 20 \
  --cfg 7.0
```

### Generate Video Frames

```bash
# Generate video sequence
kora visual video \
  --prompt "Character cooking scene" \
  --frames 30 \
  --fps 30 \
  --output projects/.kora/outputs/ep001/frames/
```

### Lipsync Generation

```bash
# Generate lipsync video
kora visual lipsync \
  --image character.png \
  --audio scene_001.mp3 \
  --output projects/.kora/outputs/ep001/lipsync/
```

## Workflow Templates

Kora Studio includes pre-built ComfyUI workflows:

### 1. Character Generation

```json
{
  "nodes": [
    {
      "type": "CheckpointLoaderSimple",
      "inputs": {"ckpt_name": "flux1-dev-fp8.safetensors"}
    },
    {
      "type": "CLIPTextEncode",
      "inputs": {"text": "Egyptian man, friendly, kitchen background"}
    },
    {
      "type": "EmptyLatentImage",
      "inputs": {"width": 1024, "height": 1024}
    },
    {
      "type": "KSampler",
      "inputs": {"steps": 20, "cfg": 7.0, "sampler_name": "euler"}
    },
    {
      "type": "VAEDecode",
      "inputs": {}
    },
    {
      "type": "SaveImage",
      "inputs": {"filename_prefix": "character"}
    }
  ]
}
```

### 2. Scene Generation

```json
{
  "nodes": [
    {
      "type": "CheckpointLoaderSimple",
      "inputs": {"ckpt_name": "flux1-dev-fp8.safetensors"}
    },
    {
      "type": "CLIPTextEncode",
      "inputs": {"text": "Arabic kitchen scene, warm lighting"}
    },
    {
      "type": "EmptyLatentImage",
      "inputs": {"width": 1920, "height": 1080}
    },
    {
      "type": "KSampler",
      "inputs": {"steps": 25, "cfg": 7.5}
    },
    {
      "type": "VAEDecode",
      "inputs": {}
    },
    {
      "type": "SaveImage",
      "inputs": {"filename_prefix": "scene"}
    }
  ]
}
```

## Troubleshooting

### Connection Issues

```bash
# Test ComfyUI connection
kora validate

# Check if ComfyUI is running
curl http://localhost:8188/system_stats
```

### Memory Issues

If you get OOM errors:

1. Reduce image resolution (512x512 instead of 1024x1024)
2. Use FP8 quantized models
3. Enable `--lowvram` flag in ComfyUI

### Turing GPU Issues

For RTX 5000 (sm_75):

```bash
# Force FP16 mode
python main.py --force-fp16

# Or use BF16 routing
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
```

## Model Downloads

| Model | Size | Path | Source |
|-------|------|------|--------|
| FLUX.1 dev FP8 | ~13GB | checkpoints/ | HuggingFace |
| Wan 2.2 Ti2V 5B | ~10GB | wan2.2/ | HuggingFace |
| AniPortrait | ~6-8GB | aniportrait/ | GitHub |
| ControlNet | ~1.4GB | controlnet/ | HuggingFace |

### Wan 2.2 Download

```bash
# Download Wan 2.2 Ti2V 5B (text-to-video + image-to-video)
huggingface-cli download Wan-AI/Wan2.2-TI2V-5B \
  --local-dir D:/AI/Models/HuggingFace/Wan2.2-TI2V-5B

# Or via ComfyUI Manager (recommended)
# Open ComfyUI → Manager → Install Models → Search "Wan 2.2"
```

### FLUX.1 dev FP8 Download

```bash
# Download FLUX.1 dev FP8 (image generation)
huggingface-cli download black-forest-labs/FLUX.1-dev \
  --local-dir D:/AI/Models/HuggingFace/FLUX.1-dev

# Place in ComfyUI/models/checkpoints/
cp D:/AI/Models/HuggingFace/FLUX.1-dev/flux1-dev-fp8.safetensors \
   ComfyUI/models/checkpoints/
```

## Performance Tips

1. **Sequential execution**: Run one visual task at a time
2. **Batch processing**: Use `kora visual batch` for multiple images
3. **Cache results**: Reuse generated images when possible
4. **Monitor VRAM**: Use `nvidia-smi` to check usage
5. **RTX 5000 (16GB)**: Use `--force-fp16` for Turing compatibility
6. **Wan 2.2**: Enable `low_vram_mode` for CPU offloading on 16GB GPUs

## Support

- ComfyUI Docs: https://docs.comfy.org/
- Kora Studio Issues: https://github.com/kora-studio/kora-studio/issues
