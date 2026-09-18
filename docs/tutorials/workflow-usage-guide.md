# Workflow Usage Guide — عالم الكورة

> **Last updated:** 2026-09-19
> **Scope:** How to use the6 workflow templates for ALAM EL KORA production

---

## Overview

The production pipeline uses6 workflow templates stored in `workflows/`. Each template is a JSON file that can be loaded directly into ComfyUI or used via the Kora Studio CLI.

---

## Prerequisites

1. **ComfyUI running** on port 8188
2. **Wan 2.2 models downloaded:**
   - `D:\AI\ComfyUI\models\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors` (9.31 GB)
   - `D:\AI\ComfyUI\models\text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors` (6.27 GB)
   - `D:\AI\ComfyUI\models\vae\wan2.2_vae.safetensors` (1.31 GB)
3. **VRAM:** RTX 5000 16GB (or equivalent)

---

## Workflow 01: Character Keyframe

**Purpose:** Generate master portrait/keyframe for character consistency.

**File:** `workflows/01_character_keyframe.json`

**Usage:**
```bash
# Via CLI (not yet implemented)
kora character generate --id hamza --workflow 01_character_keyframe

# Via ComfyUI manually
# Load workflow in ComfyUI, replace {{prompt}} with character prompt
```

**Prompt Format:**
```
Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, 
wearing Nile FC jersey number 10, athletic build, determined expression, 
cartoon style, warm lighting, detailed face
```

**Settings:**
- Resolution: 832x480
- Steps: 20
- CFG: 5.0
- Sampler: uni_pc
- Scheduler: simple

**Output:** PNG image in `projects/.kora/outputs/`

---

## Workflow 02: Expression Sheet

**Purpose:** Generate expression library for a character.

**File:** `workflows/02_expression_sheet.json`

**Usage:**
```bash
# Via CLI (not yet implemented)
kora character expressions --id hamza --workflow 02_expression_sheet

# Via ComfyUI manually
# Load workflow, replace {{prompt}} with character prompt + expression
```

**Prompt Format:**
```
Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, 
wearing Nile FC jersey number 10, athletic build, [EXPRESSION], 
cartoon style, warm lighting, detailed face
```

**Expressions:**
- `happy` — "genuine happiness, eyes slightly squinted"
- `angry` — "controlled frustration, tense jaw"
- `shocked` — "surprise, eyes wide, mouth slightly open"
- `nervous` — "anxiety, looking sideways, slight fidget"
- `confident` — "determination, chin raised, steady gaze"
- `sad` — "disappointment, drooping shoulders"
- `confused` — "puzzled expression, raised eyebrow"
- `excited` — "enthusiasm, bright eyes, smile"
- `thinking` — "contemplative, hand on chin"
- `laughing` — "hearty laughter, head tilted back"
- `whispering` — "conspiratorial, hand near mouth"
- `shouting` — "intense, mouth open wide"
- `sarcastic` — "raised eyebrow, smirk"
- `determined` — "focused, jaw set"

**Settings:**
- Resolution: 832x480
- Steps: 20
- CFG: 5.0
- Sampler: uni_pc
- Scheduler: simple

**Output:** PNG image in `projects/.kora/outputs/`

---

## Workflow 03: Scene Still

**Purpose:** Generate scene backgrounds/stills (80% of shots).

**File:** `workflows/03_scene_still.json`

**Usage:**
```bash
# Via CLI (not yet implemented)
kora scene generate --description "stadium exterior, rain" --workflow 03_scene_still

# Via ComfyUI manually
# Load workflow, replace {{prompt}} with scene description
```

**Prompt Format:**
```
cinematic wide shot, football stadium exterior, dramatic rain, modern architecture, 
Egyptian comedy style, warm lighting, cartoon aesthetic
```

**Settings:**
- Resolution: 832x480
- Steps: 20
- CFG: 5.0
- Sampler: uni_pc
- Scheduler: simple

**Output:** PNG image in `projects/.kora/outputs/`

---

## Workflow 04: Wan I2V Micro Motion

**Purpose:** Animate keyframes with subtle motion (2-3 seconds).

**File:** `workflows/04_wan_i2v_micro_motion.json`

**Usage:**
```bash
# Via CLI
kora video generate "subtle blink, slight head turn" -i hamza_keyframe.png

# Via ComfyUI manually
# Load workflow, replace {{input_image}} with keyframe path
# Replace {{motion_prompt}} with motion description
```

**Motion Prompt Format:**
```
subtle blink, slight head turn, stable character identity, stable outfit, 
static background, no scene changes, no new people, no camera cuts, no text
```

**Settings:**
- Resolution: 832x480
- Frames: 49 (~2s at 24fps)
- Steps: 20
- CFG: 5.0
- Sampler: uni_pc
- Scheduler: simple

**Output:** MP4 video in `projects/.kora/outputs/`

**VRAM Usage:** ~14 GB peak (fits RTX 5000 with offload)

---

## Workflow 05: Wan Lip-Sync Single Speaker

**Purpose:** Generate talking head clips for dialogue.

**File:** `workflows/05_wan_lipsync_single_speaker.json`

**Usage:**
```bash
# Via CLI (not yet implemented)
kora video lipsync --character hamza --audio dialogue.wav --workflow 05_wan_lipsync

# Via ComfyUI manually
# Load workflow, replace {{character_closeup}} with character close-up image
# Replace {{dialogue_audio}} with cleaned WAV file
```

**Prerequisites:**
- Character close-up image (from workflow 01 or 02)
- Dialogue WAV file (48kHz, 16-bit, cleaned)

**Settings:**
- Resolution: 832x480
- Frames: 73 (~3s at 24fps)
- Steps: 15
- CFG: 1.0
- Sampler: uni_pc
- Scheduler: simple

**Output:** MP4 video in `projects/.kora/outputs/`

**VRAM Usage:** ~14 GB peak (fits RTX 5000 with offload)

---

## Workflow 06: Vertical Short Reframe

**Purpose:** Reframe horizontal episodes to vertical for Shorts/TikTok.

**File:** `workflows/06_vertical_short_reframe.json`

**Usage:**
```bash
# Via FFmpeg (not ComfyUI)
ffmpeg -i input.mp4 -vf "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920" -c:v libx264 -crf 23 output.mp4

# Via CLI (not yet implemented)
kora episode reframe --input input.mp4 --output output_vertical.mp4
```

**Settings:**
- Source: 1920x1080 (16:9)
- Target: 1080x1920 (9:16)
- Crop: center with subtitle space

**Output:** MP4 video in `projects/.kora/outputs/`

---

## Production Workflow

### Step 1: Generate Character Keyframes
1. Use workflow 01 for each character
2. Review and approve keyframes
3. Store approved keyframes in `projects/.kora/assets/`

### Step 2: Generate Expression Sheets
1. Use workflow 02 for each character
2. Review and approve expressions
3. Store approved expressions in `projects/.kora/assets/`

### Step 3: Generate Scene Stills
1. Use workflow 03 for each scene background
2. Review and approve stills
3. Store approved stills in `projects/.kora/assets/`

### Step 4: Generate I2V Clips
1. Use workflow 04 for hero shots (20% of shots)
2. Use approved keyframes as input
3. Write motion prompts (movement only, not identity)
4. Review and approve clips
5. Store approved clips in `projects/.kora/assets/`

### Step 5: Generate Lip-Sync Clips
1. Use workflow 05 for dialogue shots
2. Use character close-up as input
3. Use cleaned dialogue WAV as input
4. Review and approve clips
5. Store approved clips in `projects/.kora/assets/`

### Step 6: Compile Episode
1. Use `kora episode assemble` to build timeline
2. Use `kora episode render` to compile with subtitles
3. Review final video
4. Publish to platforms

---

## Troubleshooting

### OOM Error at 720p
- Use 480p default (832x480)
- For 720p, use RTX5000_HERO preset with block_swap=16
- Never run text encoder and model simultaneously without offload

### Character Inconsistency
- Use `prompt_prefix` from character YAML
- Use approved seeds from `approved_seeds` list
- Use IP-Adapter for character consistency (requires installation)

### Lip-Sync Quality Issues
- Use one speaker per clip
- Clean dialogue audio (remove background noise)
- Use close-up images for lip-sync input
- Manual review required

### ComfyUI Crashes
- Check `infra/comfyui_versions.md` for version pinning
- Never update during active production
- Restart ComfyUI between episodes

### VRAM Usage Too High
- Use RTX5000_SAFE preset (832x480, 2s, batch 1)
- Enable text encoder offload
- Enable model offload
- Enable VAE tiling
- Monitor VRAM with `scripts/monitor_vram.py`

---

## References

- **Architecture:** `docs/ARCHITECTURE.md`
- **Environment Lock:** `infra/comfyui_versions.md`
- **VRAM Budget:** `docs/13-hardware-vram-profile.md`
- **Workflow Templates:** `workflows/MANIFEST.yaml`
