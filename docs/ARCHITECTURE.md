# ARCHITECTURE.md — عالم الكورة Production Pipeline

> **Last updated:** 2026-09-19
> **Scope:** Video production architecture for ALAM EL KORA using Wan 2.2 on RTX 5000

---

## Overview

The ALAM EL KORA production pipeline transforms Arabic comedy scripts into animated motion-comic episodes using a shot-aware architecture. The system generates character keyframes, animates them with Wan 2.2 I2V, adds lip-sync for dialogue, and compiles everything into publish-ready videos.

```mermaid
graph TD
    A[Brief] --> B[Script Engine]
    B --> C[Comedy Review]
    C --> D[Shot Decomposition]
    D --> E[Character Keyframes]
    D --> F[Scene Stills]
    E --> G[Wan 2.2 I2V]
    F --> H[Still + Camera Motion]
    G --> I[Timeline Assembly]
    H --> I
    D --> J[TTS Synthesis]
    J --> K[Lip-sync I2V]
    K --> I
    I --> L[FFmpeg Render]
    L --> M[QC]
    M --> N[Publish]
```

---

## Core Components

### 1. Script Engine (`kora/engines/script.py`)

**Purpose:** Generate episode scripts from briefs, decompose into shots.

**Key Models:**
- `EpisodeScript`: Contains scenes, characters, metadata
- `SceneScript`: Dialogue, description, duration, shots
- `Shot`: ShotType, VisualMethod, camera, expression, asset_refs

**Shot Types:**
```python
class ShotType(str, Enum):
    ESTABLISHING = "establishing"
    WIDE = "wide"
    MEDIUM = "medium"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"
    OVER_SHOULDER = "over_shoulder"
    INSERT = "insert"
```

**Visual Methods:**
```python
class VisualMethod(str, Enum):
    STILL_PLUS_CAMERA = "still_plus_camera"  # 80% of shots
    WAN_I2V = "wan_i2v"  # 20% hero shots
    LIP_SYNC = "lip_sync"  # Dialogue shots
    OVERLAY = "overlay"  # Graphics/text
```

### 2. Character Engine (`kora/engines/character.py`)

**Purpose:** Manage character consistency across episodes.

**Key Fields:**
- `prompt_prefix`: Complete character prompt for direct use
- `negative_prompt`: Generated from style + forbidden elements
- `expression_library`: Dict of expressions with pose/expression/focal_point
- `approved_seeds`: List of seeds that produce good results
- `style`: Visual style (e.g., "cartoon", "anime", "realistic")

**Character YAML Structure:**
```yaml
id: hamza
name: حمزة
prompt_prefix: "Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, wearing Nile FC jersey number 10, athletic build, determined expression"
negative_prompt: "realistic, photographic, 3d render, anime, cartoon, low quality, blurry"
expression_library:
  happy:
    pose: "slight smile, relaxed shoulders"
    expression: "genuine happiness, eyes slightly squinted"
    focal_point: "face"
  angry:
    pose: "tense jaw, furrowed brows"
    expression: "controlled frustration"
    focal_point: "face"
```

### 3. Wan Video Engine (`kora/engines/wan_video.py`)

**Purpose:** Generate videos using Wan 2.2 via ComfyUI API.

**Modes:**
- `TEXT_TO_VIDEO`: Generate video from text prompt only
- `IMAGE_TO_VIDEO`: Generate video from reference image + motion prompt

**I2V Workflow (9 nodes):**
1. `LoadImage` → Load reference image
2. `CLIPLoader` → Load UMT5-XXL FP8 text encoder
3. `VAELoader` → Load Wan 2.2 VAE
4. `UNETLoader` → Load Wan 2.2 TI2V-5B FP16 model
5. `CLIPTextEncode` → Encode motion prompt
6. `CLIPTextEncode` → Encode negative prompt
7. `Wan22ImageToVideoLatent` → Create latent from image
8. `ModelSamplingSD3` → Set shift=8.0
9. `KSampler` → Generate frames (uni_pc, simple, 20 steps, cfg 5.0)
10. `VAEDecode` → Decode latents to images
11. `CreateVideo` → Convert images to video
12. `SaveVideo` → Save as MP4

**T2V Workflow (8 nodes):**
1. `CLIPLoader` → Load UMT5-XXL FP8 text encoder
2. `VAELoader` → Load Wan 2.2 VAE
3. `UNETLoader` → Load Wan 2.2 TI2V-5B FP16 model
4. `CLIPTextEncode` → Encode prompt
5. `CLIPTextEncode` → Encode negative prompt
6. `EmptyWanLatentVideo` → Create empty latent
7. `ModelSamplingSD3` → Set shift=8.0
8. `KSampler` → Generate frames
9. `VAEDecode` → Decode latents to images
10. `CreateVideo` → Convert images to video
11. `SaveVideo` → Save as MP4

### 4. Asset Registry (`kora/core/assets.py`)

**Purpose:** Track all generated assets with metadata.

**Storage:** `projects/.kora/assets/registry.yaml`

**Asset Fields:**
```python
class Asset(BaseModel):
    id: str
    type: AssetType  # IMAGE, VIDEO, AUDIO, etc.
    path: str
    status: AssetStatus  # ACTIVE, ARCHIVED, DELETED
    version: int = 1
    seed: int | None = None
    prompt: str | None = None
    prompt_version: str | None = None
    workflow: str | None = None
    workflow_version: str | None = None
    character_id_ref: str | None = None
    expression: str | None = None
    shot_id: str | None = None
    qc_status: str | None = None
```

**Query Methods:**
- `find_by_seed(seed)`: Find all assets generated with a specific seed
- `find_by_workflow(workflow)`: Find all assets from a specific workflow
- `find_approved()`: Find all QC-approved assets
- `update_qc(asset_id, status)`: Update QC status

### 5. Episode Assembler (`kora/pipeline/assembler.py`)

**Purpose:** Orchestrate the full pipeline from script to rendered video.

**Shot-Aware Routing:**
```python
def _generate_videos(self, script: EpisodeScript) -> list[VideoGenResult]:
    for scene in script.scenes:
        if scene.shots:
            for shot in scene.shots:
                if shot.visual_method == VisualMethod.WAN_I2V:
                    # Generate I2V clip from keyframe
                    ...
                elif shot.visual_method == VisualMethod.STILL_PLUS_CAMERA:
                    # Generate still image (no video)
                    ...
                elif shot.visual_method == VisualMethod.LIP_SYNC:
                    # Generate lip-sync clip (needs audio first)
                    ...
        else:
            # Fallback: generate T2V for entire scene (legacy mode)
            ...
```

### 6. STT Engine (`kora/engines/stt.py`)

**Purpose:** Speech-to-text for audio transcription, subtitle timing, and QC verification.

**Primary:** `CohereXSTTEngine` — Cohere Transcribe Arabic via `coherex` package
**Fallback:** `QwenCleoSTTEngine` — Egyptian Arabic via `qwencleo-asr` package

**Key Models:**
- `CohereXConfig`: Model name, device, compute type, VAD method, batch size
- `CohereXSTTEngine`: Lazy-loaded `CohereAsrPipeline` with VAD + forced alignment
- `STTResult`: Text, segments (word-level timestamps), language, duration

**Data Flow:**
```
Audio → CohereXSTTEngine.transcribe()
  → coherex.load_model() → CohereAsrPipeline
  → pipeline.transcribe(audio, language, chunk_size)
  → VAD segmentation → batch transcription
  → STTResult(text, language, duration)

Audio → CohereXSTTEngine.transcribe_with_timestamps()
  → pipeline.transcribe() → VAD segments
  → coherex.align() → wav2vec2 forced alignment
  → STTResult(segments[{start, end, text, words[]}])
```

**Integration:**
- `SubtitleGenerator.generate_from_audio()` — transcribes audio → timed subtitles
- QC pipeline — verifies audio matches script text
- Post-render verification — validates TTS output

**Motion Prompt Building:**
```python
def _build_motion_prompt(self, shot: Shot) -> str:
    parts = []

    # Camera motion
    if shot.camera and shot.camera != "static":
        parts.append(f"{shot.camera} camera movement")

    # Expression-based motion
    if shot.expression:
        for char, expr in shot.expression.items():
            if expr == "angry":
                parts.append("subtle frustrated hand gesture")
            elif expr == "shocked":
                parts.append("slight head pull back, eyes widen")
            # ... more expressions

    # Stability constraints
    parts.extend(
        [
            "stable character identity",
            "stable outfit and appearance",
            "static background",
            "subtle blinking",
            "no scene changes",
            "no new people",
            "no camera cuts",
            "no text",
        ]
    )

    return ", ".join(parts)
```

---

## Workflow Templates

### Location: `workflows/`

| Template | Purpose | Resolution | Duration |
|----------|---------|------------|----------|
| `01_character_keyframe.json` | Character master portrait | 832x480 | N/A (image) |
| `02_expression_sheet.json` | Expression library | 832x480 | N/A (image) |
| `03_scene_still.json` | Scene backgrounds | 832x480 | N/A (image) |
| `04_wan_i2v_micro_motion.json` | Animate keyframes | 832x480 | 2s (49 frames) |
| `05_wan_lipsync_single_speaker.json` | Audio-driven lip-sync | 832x480 | 3s (73 frames) |
| `06_vertical_short_reframe.json` | Vertical crop for Shorts | 1080x1920 | N/A (FFmpeg) |

### Production Policy (`MANIFEST.yaml`)

```yaml
project: ALAM_EL_KORA
version: "1.0"
production_policy:
  default_visual_method: "approved keyframe + still-camera motion"
  wan_usage: "2-5 second hero, transition, or controlled motion clips only"
  dialogue_usage: "one speaker per audio-driven clip; edit clips externally"
  output_resolution: "Generate at 832x480 where possible; upscale after approval"
  fps: 24
  batch_size: 1
  rtx5000_preset: "RTX5000_SAFE"
```

---

## VRAM Budget (RTX 5000 16GB)

| Component | VRAM | Notes |
|-----------|------|-------|
| Wan 2.2 5B FP16 | ~11 GB | Weights only |
| Text Encoder FP8 | ~6 GB | CPU offload recommended |
| VAE decode | ~2 GB | Tiled for large frames |
| KV cache | 1-3 GB | Depends on frame count |
| **Peak (480p, 2s)** | **~14 GB** | Fits with offload |
| **Peak (720p, 5s)** | **>16 GB** | OOM risk, needs block swap |

### Presets

**RTX5000_SAFE (default):**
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

**RTX5000_HERO (for hero shots):**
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

---

## Environment Lock

**File:** `infra/comfyui_versions.md`

**Rule:** Never update during active production. Update only between episodes.

| Component | Version | Notes |
|-----------|---------|-------|
| ComfyUI commit | `088128b` | WanVideoWrapper example workflows pinned |
| Python | 3.12.10 | Windows native (not WSL for ComfyUI) |
| PyTorch | 2.11.0+cu128 | |
| CUDA runtime | 13.0 | |
| NVIDIA driver | 580.92 | |
| GPU | Quadro RTX 5000 | 16GB VRAM, sm_75, Turing |

---

## CLI Commands

### Video Generation

```bash
# Check health (includes nvidia-smi VRAM check)
kora video health

# Generate video (I2V mode — recommended)
kora video generate "subtle blink, slight head turn" -i hamza_keyframe.png

# Generate video (T2V mode)
kora video generate "stadium exterior, rain, lights" --frames 49

# Batch generate
kora video batch scripts/episode01.json
```

### VRAM Monitoring

```bash
# Monitor VRAM during generation
python scripts/monitor_vram.py --interval 0.5 --output logs/vram_usage.log
```

---

## File Structure

```
Kora_Studio/
├── kora/
│   ├── engines/
│   │   ├── script.py          # Shot model, script generation
│   │   ├── character.py       # Character consistency, prompt_prefix
│   │   ├── wan_video.py       # Wan 2.2 I2V/T2V via ComfyUI
│   │   ├── compiler.py        # FFmpeg filter graph builder
│   │   ├── tts.py             # Edge TTS + NAMAA + QwenCleo STT
│   │   ├── stt.py             # CohereX STT (primary)
│   │   ├── subtitle.py        # ASS/SRT + audio-based generation
│   │   └── ...
│   ├── core/
│   │   ├── assets.py          # YAML-persisted asset registry
│   │   └── ...
│   ├── pipeline/
│   │   └── assembler.py       # Shot-aware routing + render
│   └── cli.py                 # CLI commands
├── workflows/
│   ├── MANIFEST.yaml          # Production policy
│   ├── 01_character_keyframe.json
│   ├── 02_expression_sheet.json
│   ├── 03_scene_still.json
│   ├── 04_wan_i2v_micro_motion.json
│   ├── 05_wan_lipsync_single_speaker.json
│   └── 06_vertical_short_reframe.json
├── infra/
│   └── comfyui_versions.md    # Environment lock
├── scripts/
│   └── monitor_vram.py        # VRAM monitoring
├── tests/
│   └── unit/
│       ├── test_stt.py        # 11 tests (CohereX STT)
│       ├── test_wan_video.py  # 19 tests
│       ├── test_assembler.py  # 22 tests
│       ├── test_assets.py     # 10 tests
│       └── ...
└── docs/
    ├── CURRENT-STATE.md
    ├── ARCHITECTURE.md
    ├── STT-INTEGRATION.md     # STT provider docs
    ├── MODEL-REGISTRY.md      # Model inventory
    ├── PROJECT-CHECKPOINT.auto.md
    └── ...
```

---

## References

- **System Architecture:** `docs/07-system-architecture.md`
- **Domain Model:** `docs/08-domain-model.md`
- **Runtime Flows:** `docs/09-runtime-flows.md`
- **Episode State Machine:** `docs/11-episode-state-machine.md`
- **Hardware Profile:** `docs/13-hardware-vram-profile.md`
- **ComfyUI Integration:** `docs/COMFYUI-INTEGRATION.md`
- **ADR-013 Video Workflow:** `docs/ADR-013-video-workflow-rtx5000.md`
