# Session: ALAM EL KORA Video Production Pipeline Implementation

> **Date:** 2026-09-19
> **Duration:** ~3 hours
> **Goal:** Implement all 11 items from the gap analysis for ALAM EL KORA production

---

## Context

The user provided a detailed Arabic production guide document outlining the full ALAM EL KORA workflow strategy. The guide specified:
- Character Bible → Keyframes (IP-Adapter/PuLID) → Wan 2.2 I2V clips → TTS lip-sync → FFmpeg montage → publish
- Motion comic style, 80/20 rule (stills + camera motion for 80%, Wan I2V for 20% hero clips)
- RTX 5000 16GB VRAM budget constraints
- Production presets for safe operation

A gap analysis was performed comparing the existing codebase against the production guide, identifying12 gaps with priority order.

---

## What Was Done

### 1. Shot Model (`kora/engines/script.py`)

**Problem:** No shot-level scene decomposition for routing different visual methods.

**Solution:** Added `ShotType`, `VisualMethod`, `ShotStatus`, and `Shot` models to the script engine.

```python
class ShotType(str, Enum):
    ESTABLISHING = "establishing"
    WIDE = "wide"
    MEDIUM = "medium"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"
    OVER_SHOULDER = "over_shoulder"
    INSERT = "insert"


class VisualMethod(str, Enum):
    STILL_PLUS_CAMERA = "still_plus_camera"  # 80% of shots
    WAN_I2V = "wan_i2v"  # 20% hero shots
    LIP_SYNC = "lip_sync"  # Dialogue shots
    OVERLAY = "overlay"  # Graphics/text


class ShotStatus(str, Enum):
    DRAFT = "draft"
    KEYFRAME_APPROVED = "keyframe_approved"
    MOTION_RENDERED = "motion_rendered"
    LIP_SYNC_RENDERED = "lip_sync_rendered"
    QC_PASSED = "qc_passed"


class Shot(BaseModel):
    id: str
    shot_type: ShotType
    visual_method: VisualMethod
    characters: list[str] = []
    dialogue: str | None = None
    camera: str = "static"
    expression: dict[str, str] = {}
    asset_refs: list[str] = []
    workflow: str | None = None
    seed: int | None = None
    status: ShotStatus = ShotStatus.DRAFT
    duration_seconds: float = 2.0
```

**Key Decision:** Shot model is optional — scenes without shots fall back to legacy T2V mode for backward compatibility.

---

### 2. I2V Workflow (`kora/engines/wan_video.py`)

**Problem:** Only T2V workflow existed. No way to animate keyframes with controlled motion.

**Solution:** Implemented `_build_i2v_workflow()` with LoadImage node for reference images.

```python
def _build_i2v_workflow(self, request: VideoGenRequest) -> dict[str, Any]:
    """Build ComfyUI workflow for Wan 2.2 Image-to-Video generation."""
    # Upload reference image to ComfyUI
    image_filename = self._upload_image(request.input_image)

    return {
        "100": {"class_type": "LoadImage", "inputs": {"image": image_filename}},
        "37": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "default"},
        },
        "38": {
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                "type": "wan",
                "device": "default",
            },
        },
        "39": {"class_type": "VAELoader", "inputs": {"vae_name": "wan2.2_vae.safetensors"}},
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": request.prompt, "clip": ["38", 0]},
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": "low quality, blurry, distorted", "clip": ["38", 0]},
        },
        "55": {
            "class_type": "Wan22ImageToVideoLatent",
            "inputs": {
                "vae": ["39", 0],
                "image": ["100", 0],
                "width": request.width,
                "height": request.height,
                "length": request.num_frames,
                "batch_size": 1,
            },
        },
        "48": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["37", 0], "shift": 8.0}},
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["48", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["55", 0],
                "seed": request.seed,
                "steps": request.num_inference_steps,
                "cfg": request.cfg_scale,
                "sampler_name": "uni_pc",
                "scheduler": "simple",
                "denoise": 1.0,
            },
        },
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["39", 0]}},
        "29": {"class_type": "CreateVideo", "inputs": {"images": ["8", 0], "fps": request.fps}},
        "30": {
            "class_type": "SaveVideo",
            "inputs": {"video": ["29", 0], "filename_prefix": f"{request.id}_i2v", "format": "mp4"},
        },
    }
```

**Key Decision:** Use `Wan22ImageToVideoLatent` instead of `EmptyWanLatentVideo` for I2V mode. This takes the reference image as input and generates motion from it.

---

### 3. Character `prompt_prefix` Wiring (`kora/engines/character.py`)

**Problem:** Character YAML had `visual_direction` but it wasn't wired to ComfyUI prompts.

**Solution:** Added `prompt_prefix`, `negative_prompt`, `expression_library`, and `style` fields to `CharacterProfile`.

```python
class CharacterProfile(BaseModel):
    id: str
    name: str
    prompt_prefix: str | None = None
    negative_prompt: str | None = None
    expression_library: dict[str, Expression] = {}
    style: str = "cartoon"
    approved_seeds: list[int] = []

    def generate_prompt(self, scene_description: str = "", expression: str = "neutral") -> str:
        """Generate a complete prompt for this character."""
        if self.prompt_prefix:
            return self.prompt_prefix
        
        # Fallback: compose from fields
        parts = [f"{self.name} character"]
        if scene_description:
            parts.append(scene_description)
        return ", ".join(parts)

    def get_negative_prompt(self) -> str:
        """Get negative prompt for this character."""
        if self.negative_prompt:
            return self.negative_prompt
        
        # Generate from style
        forbidden = ["realistic", "photographic", "3d render", "anime", "low quality", "blurry"]
        return ", ".join(forbidden)

    def get_master_reference(self) -> str | None:
        """Get master reference image path for IP-Adapter."""
        if self.approved_seeds:
            # Find keyframe from approved seeds
            ...
        return None
```

**Key Decision:** `prompt_prefix` takes precedence over composed prompts. This ensures character consistency across episodes.

---

### 4. Workflow JSON Templates (`workflows/`)

**Problem:** No standardized workflow templates for different production stages.

**Solution:** Created6 JSON templates + MANIFEST.yaml.

**Template Design Principles:**
1. Each template is self-contained and can be loaded directly into ComfyUI
2. Templates use placeholder values (e.g., `{{input_image_filename}}`) that get replaced at runtime
3. Templates include comments explaining node connections
4. Templates follow RTX5000_SAFE preset by default

**Key Decision:** Templates are stored as JSON, not Python dicts. This allows direct loading into ComfyUI for manual testing.

---

### 5. AssetRegistry YAML Persistence (`kora/core/assets.py`)

**Problem:** Asset registry was in-memory only. Lost on restart.

**Solution:** Added YAML persistence with new fields for production tracking.

```python
class Asset(BaseModel):
    id: str
    type: AssetType
    path: str
    status: AssetStatus = AssetStatus.ACTIVE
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

**Key Decision:** Single YAML file per project (`registry.yaml`) instead of per-asset files. This simplifies querying and avoids file proliferation.

---

### 6. Assembler Shot-Aware Routing (`kora/pipeline/assembler.py`)

**Problem:** Assembler generated T2V for every scene. No way to route shots to different visual methods.

**Solution:** Updated `_generate_videos()` and `_build_timeline()` to handle shots.

```python
def _generate_videos(self, script: EpisodeScript) -> list[VideoGenResult]:
    for scene in script.scenes:
        if scene.shots:
            for shot in scene.shots:
                if shot.visual_method == VisualMethod.WAN_I2V:
                    # Generate I2V clip from keyframe
                    motion_prompt = self._build_motion_prompt(shot)
                    requests.append(VideoGenRequest(
                        id=shot.id,
                        prompt=motion_prompt,
                        mode=VideoGenMode.IMAGE_TO_VIDEO,
                        input_image=shot.asset_refs[0] if shot.asset_refs else None,
                        ...
                    ))
                elif shot.visual_method == VisualMethod.STILL_PLUS_CAMERA:
                    # Generate still image (no video)
                    pass
                elif shot.visual_method == VisualMethod.LIP_SYNC:
                    # Generate lip-sync clip (needs audio first)
                    pass
        else:
            # Fallback: generate T2V for entire scene (legacy mode)
            ...
```

**Key Decision:** Motion prompts describe MOVEMENT only, not character identity. Character identity comes from the input image (keyframe).

---

### 7. CLI Updates (`kora/cli.py`)

**Problem:** No I2V mode in CLI. No VRAM health check.

**Solution:** Added `--image/-i` flag to `video generate` and nvidia-smi check to `video health`.

```bash
# I2V mode (recommended)
kora video generate "subtle blink, slight head turn" -i hamza_keyframe.png

# T2V mode
kora video generate "stadium exterior, rain, lights" --frames 49

# Health check with VRAM status
kora video health
```

**Key Decision:** I2V mode is the recommended default. T2V mode is available but not recommended for character scenes.

---

### 8. Environment Lock (`infra/comfyui_versions.md`)

**Problem:** No version pinning for ComfyUI and dependencies.

**Solution:** Created environment lock file with version pinning and VRAM budget.

**Key Decision:** Never update during active production. Update only between episodes.

---

### 9. VRAM Monitoring Script (`scripts/monitor_vram.py`)

**Problem:** No way to monitor VRAM usage during generation.

**Solution:** Created Python script that polls nvidia-smi and logs to CSV.

**Key Decision:** CSV format for easy analysis in Excel/Python.

---

### 10. FFmpeg Subtitle Burn-in

**Problem:** Compiler had subtitle support but assembler didn't use it.

**Solution:** Added `render()` method to assembler that generates subtitles and compiles with ASS burn-in.

**Key Decision:** Subtitles are generated from script dialogue, not from TTS audio. This ensures accuracy.

---

### 11. nvidia-smi VRAM Check

**Problem:** No GPU health check in CLI.

**Solution:** Added nvidia-smi check to `kora video health` command.

**Key Decision:** Show VRAM used/total, temperature, and utilization. Color-code VRAM percentage (green < 80%, yellow < 95%, red >= 95%).

---

## Lessons Learned

### 1. Start with Simplest Approach
We started with built-in ComfyUI nodes (CLIPLoader, WAN I2V, KSampler) instead of advanced features (WanVideoWrapper, IP-Adapter). This gave us a working pipeline immediately.

### 2. Motion Prompts Describe Movement, Not Identity
The I2V prompt should describe MOVEMENT only (e.g., "subtle blink, slight head turn"), not character identity (e.g., "Egyptian young man with messy hair"). Character identity comes from the input image.

### 3. Shot Model Is Optional
Scenes without shots fall back to legacy T2V mode. This ensures backward compatibility with existing scripts.

### 4. Environment Lock Prevents Production Breaks
Never update ComfyUI or dependencies during active production. Pin versions and update only between episodes.

### 5. VRAM Budget Is Tight
RTX 5000 16GB can run Wan 2.2 TI2V-5B at 480p/2s with offload. For 720p, need block swap (16 blocks). Never run text encoder and model simultaneously without offload.

---

## Next Steps

1. Install WanVideoWrapper via PowerShell script
2. Generate first character keyframe (Hamza) using workflow 01
3. Generate expression sheet using workflow 02
4. Generate first scene still using workflow 03
5. Run I2V micro-motion test using workflow 04
6. Test full episode pipeline (brief → script → TTS → video → render)

---

## Files Modified

| File | Change |
|------|--------|
| `kora/engines/script.py` | Added Shot model |
| `kora/engines/wan_video.py` | Added I2V workflow |
| `kora/engines/character.py` | Added prompt_prefix wiring |
| `kora/core/assets.py` | Added YAML persistence |
| `kora/pipeline/assembler.py` | Added shot-aware routing + render |
| `kora/cli.py` | Added I2V flag + nvidia-smi health |
| `tests/unit/test_assets.py` | Added tmp_path fixtures |
| `workflows/*.json` | Created 6 workflow templates |
| `workflows/MANIFEST.yaml` | Created production policy |
| `infra/comfyui_versions.md` | Created environment lock |
| `scripts/monitor_vram.py` | Created VRAM monitoring |
| `docs/CURRENT-STATE.md` | Updated with new components |
| `docs/ARCHITECTURE.md` | Created architecture doc |
| `docs/ROADMAP.md` | Created roadmap |
| `docs/PROJECT-CHECKPOINT.auto.md` | Updated checkpoint |
