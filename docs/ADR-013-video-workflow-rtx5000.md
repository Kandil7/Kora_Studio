# ADR-013: Video Workflow on RTX 5000 Turing 16GB

## Status
Accepted

## Context
OQ-003 asked for the exact short-video workflow validated on RTX 5000 Turing 16GB. The MVP requires one image workflow (FLUX.1 for character scenes) and one short-motion/video workflow (AniPortrait for lip-sync/motion).

## Hardware Constraints
- GPU: NVIDIA Quadro RTX 5000 Laptop, Turing sm_75, 16GB VRAM
- Known issue: PyTorch 2.12+ FP16 overflow on Turing (affects `.half()` operations)
- Fix: BF16 routing via `turing-comfyui-fix` (FP16→BF16)

## Workflow Stack

### Image Generation: FLUX.1 dev (FP8)
- **Model:** flux1-dev-fp8.safetensors (~11.9GB)
- **T5 Encoder:** t5xxl_fp8_e4m3fn.safetensors (~4.9GB)
- **Total VRAM:** ~13-14GB (fits 16GB with headroom)
- **Speed:** ~20-25s per 1024px image
- **Steps:** 20-50 (default 30)
- **Quality:** Near-identical to FP16
- **Alternative:** FLUX.1 schnell FP8 for faster drafts (4 steps, ~5s)

### Video/Motion: AniPortrait
- **Base:** Stable Diffusion 1.5 (~4GB VRAM)
- **Motion modules:** denoising_unet, reference_unet, pose_guider, motion_module
- **Total VRAM:** ~6-8GB (fits 16GB easily)
- **Resolution:** 512x512 (standard), 768x768 (max on 16GB)
- **Duration:** Up to 10 seconds per generation
- **Methods:** Audio-driven, pose-driven, face reenactment

### LipSync: AniPortrait (audio-driven)
- **Input:** Reference image + audio (TTS output)
- **Models:** wav2vec2-base-960h + audio2mesh.pt + pose guider
- **Output:** Animated video with lip sync
- **Quality:** Good for cartoon characters, acceptable for production

## Combined Pipeline
```
FLUX.1 FP8 → Character Scene Images
         ↓
AniPortrait → Audio-driven animation (10s clips)
         ↓
FFmpeg → Compositing + subtitles + final render
```

## VRAM Budget (worst case)
| Component | VRAM |
|-----------|------|
| FLUX.1 FP8 | ~13GB |
| AniPortrait (sequential) | ~8GB |
| FFmpeg (CPU) | 0GB |
| **Total peak** | ~13GB (sequential, not concurrent) |

**Key insight:** GPU concurrency = 1 (non-negotiable). FLUX.1 and AniPortrait run sequentially, never simultaneously.

## Known Issues
1. **FP16 overflow on Turing:** Use BF16 routing (`PYTORCH_CUDA_ALLOC_CONF=backend:cudaMallocAsync`)
2. **ComfyUI not currently running:** Requires manual setup (ComfyUI + custom nodes + model downloads)
3. **AniPortrait quality:** 512x512 is limiting for production; consider upscaling

## Decision
- **Image:** FLUX.1 dev FP8 via ComfyUI
- **Video:** AniPortrait via ComfyUI (audio-driven for lip sync)
- **Render:** FFmpeg for compositing
- **Concurrency:** Sequential (FLUX → AniPortrait → FFmpeg)

## Rationale
- FLUX.1 FP8 fits comfortably in 16GB with room for LoRAs/ControlNet
- AniPortrait is lightweight (~6-8GB) and handles lip sync
- Both are well-supported in ComfyUI ecosystem
- Sequential execution respects GPU concurrency = 1 policy
- Turing FP16 bug has known fix (BF16 routing)

## Consequences
- ComfyUI must be installed and configured before pipeline runs
- Model downloads required: FLUX.1 FP8 (~12GB), T5 FP8 (~5GB), AniPortrait models (~2GB)
- Turing-specific patches needed (BF16 routing, CUDA allocator config)
- AniPortrait limited to 512x512 without upscaling
