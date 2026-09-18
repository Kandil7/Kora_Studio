# ComfyUI Setup for Kora Studio

## Status: Partially Complete

### Completed
- [x] ComfyUI installed at `D:\AI\ComfyUI`
- [x] Python dependencies installed
- [x] HuggingFace token configured
- [x] Flux workflow fixed (KSampler → BasicGuider)
- [x] ComfyUI server starts and responds to health checks
- [x] Kora Studio provider integration verified

### Pending: Model Download

The Flux FP8 model (17GB) needs to be downloaded. Run this command in a terminal:

```bash
# Option 1: Download Flux Dev FP8 (recommended for quality)
hf download Comfy-Org/flux1-dev flux1-dev-fp8.safetensors --local-dir D:\AI\ComfyUI\models\checkpoints

# Option 2: Download Flux Schnell FP8 (faster inference, 4 steps vs 20)
hf download Comfy-Org/flux1-schnell flux1-schnell-fp8.safetensors --local-dir D:\AI\ComfyUI\models\checkpoints
```

**Note:** Downloads are ~17GB and may take several hours on slow connections.

### Starting ComfyUI

```bash
cd D:\AI\ComfyUI
python main.py --listen 0.0.0.0 --port 8188 --disable-auto-launch
```

### Testing

```bash
# Health check
python -c "import httpx; print(httpx.get('http://localhost:8188/system_stats').json())"

# Kora Studio integration
cd D:\AI\Projects\Kora_Studio
python -c "from kora.providers.comfyui import ComfyUIProvider; print(ComfyUIProvider().health_check())"
```

### VRAM Budget

| Component | VRAM |
|---|---|
| Flux FP8 model | ~8 GB |
| KV cache + activations | ~4 GB |
| **Total** | **~12 GB (fits in 16 GB)** |

### Troubleshooting

- **Out of memory:** Unload Ollama models first (`ollama stop`)
- **Slow generation:** First run is slower due to model loading
- **Connection refused:** Ensure ComfyUI is running on port 8188
