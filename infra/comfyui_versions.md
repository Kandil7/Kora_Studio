# ComfyUI Production Lock — ALAM EL KORA

> **Rule:** Never update during active production. Update only between episodes.

## Base Environment

| Component | Version | Notes |
|-----------|---------|-------|
| ComfyUI commit | `088128b` | WanVideoWrapper example workflows pinned to this |
| Python | 3.12.10 | Windows native (not WSL for ComfyUI) |
| PyTorch | 2.11.0+cu128 | |
| CUDA runtime | 13.0 | |
| NVIDIA driver | 580.92 | |
| GPU | Quadro RTX 5000 | 16GB VRAM, sm_75, Turing |

## Custom Nodes

| Node | Status | Notes |
|------|--------|-------|
| ComfyUI-Manager | ✅ installed | Required for managing other nodes |
| ComfyUI-WanVideoWrapper | ✅ installed | Commit `088128b` pinned |
| ComfyUI-VideoHelperSuite | ⬜ not installed | Needed for video I/O |
| ComfyUI_IPAdapter_plus | ⬜ not installed | Needed for character consistency |
| ComfyUI-ControlNet-Aux | ⬜ not installed | Needed for pose control |
| ComfyUI-Impact-Pack | ⬜ not installed | Needed for face detailer |

## Model Files

| Model | Path | Size | Status |
|-------|------|------|--------|
| Wan 2.2 TI2V-5B FP16 | `diffusion_models/wan2.2_ti2v_5B_fp8_e4m3fn.safetensors` | 9.31 GB | ✅ |
| UMT5-XXL FP8 | `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` | 6.27 GB | ✅ |
| Wan 2.2 VAE | `vae/wan2.2_vae.safetensors` | 1.31 GB | ✅ |

## VRAM Budget (RTX 5000 16GB)

| Component | VRAM | Notes |
|-----------|------|-------|
| Wan 2.2 5B FP16 | ~11 GB | Weights only |
| Text Encoder FP8 | ~6 GB | CPU offload recommended |
| VAE decode | ~2 GB | Tiled for large frames |
| KV cache | 1-3 GB | Depends on frame count |
| **Peak (480p, 2s)** | **~14 GB** | Fits with offload |
| **Peak (720p, 5s)** | **>16 GB** | OOM risk, needs block swap |

## Production Presets

### RTX5000_SAFE (default)

```yaml
resolution: 832x480
fps: 24
duration: 2s
batch: 1
steps: 20
cfg: 5.0
sampler: uni_pc
scheduler: simple
text_encoder_offload: true
model_offload: true
vae_tiled: true
```

### RTX5000_HERO (for hero shots only)

```yaml
resolution: 1280x720
fps: 24
duration: 3s
batch: 1
steps: 25
cfg: 5.0
text_encoder_offload: true
model_offload: true
block_swap: 16
vae_tiled: true
```

## Update Procedure

1. Complete all pending episode renders
2. Export current ComfyUI commit hash
3. Update one component at a time
4. Test with `04_wan_i2v_micro_motion.json` (known working workflow)
5. Update this file with new versions
6. Resume production

## Changelog

| Date | Change | Tested |
|------|--------|--------|
| 2026-09-18 | Initial lock file created | ✅ Wan 2.2 T2V verified working |
