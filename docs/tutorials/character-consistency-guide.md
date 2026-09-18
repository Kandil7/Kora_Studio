# Character Consistency Guide — عالم الكورة

> **Last updated:** 2026-09-19
> **Scope:** How to maintain character consistency across episodes

---

## Overview

Character consistency is critical for ALAM EL KORA. The audience must recognize characters across episodes, scenes, and shots. This guide explains the techniques and tools available for maintaining consistency.

---

## Techniques

### 1. Prompt Prefix (Primary)

The `prompt_prefix` field in character YAML is the primary technique for consistency. It contains a complete character description that gets used directly in ComfyUI prompts.

**Example (Hamza):**
```yaml
id: hamza
prompt_prefix: "Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, wearing Nile FC jersey number 10, athletic build, determined expression"
negative_prompt: "realistic, photographic, 3d render, anime, cartoon, low quality, blurry"
```

**How it works:**
1. When generating a keyframe, use `prompt_prefix` as the base prompt
2. When generating a scene still, use `prompt_prefix` + scene description
3. When generating I2V motion, use `prompt_prefix` as input image identity

**Key Rule:** `prompt_prefix` takes precedence over composed prompts. Always use it when available.

---

### 2. Expression Library

The `expression_library` field in character YAML defines how the character looks in different emotional states.

**Example (Hamza):**
```yaml
expression_library:
  happy:
    pose: "slight smile, relaxed shoulders"
    expression: "genuine happiness, eyes slightly squinted"
    focal_point: "face"
  angry:
    pose: "tense jaw, furrowed brows"
    expression: "controlled frustration"
    focal_point: "face"
  shocked:
    pose: "head pulled back, eyes wide"
    expression: "surprise, mouth slightly open"
    focal_point: "face"
```

**How it works:**
1. When generating an expression sheet, use `prompt_prefix` + expression description
2. When generating I2V motion, use expression to determine motion type
3. When generating lip-sync, use expression to determine facial movement

**Key Rule:** Always use the same expression library for the same character across episodes.

---

### 3. Approved Seeds

The `approved_seeds` field in character YAML stores seeds that produce good results for this character.

**Example:**
```yaml
approved_seeds:
  - 509115790476228
  - 1234567890123456
  - 9876543210987654
```

**How it works:**
1. Generate multiple keyframes with different seeds
2. Review and approve the best ones
3. Store approved seeds in `approved_seeds`
4. Reuse approved seeds for consistency

**Key Rule:** Use approved seeds when generating new assets for the same character.

---

### 4. IP-Adapter (Advanced)

IP-Adapter is a ComfyUI extension that allows image-to-image style transfer. It can be used for character consistency by transferring the style of a reference image to a new image.

**Status:** Not yet installed. Requires `ComfyUI_IPAdapter_plus` custom node.

**How it would work:**
1. Load character keyframe as reference image
2. Generate new image with IP-Adapter conditioning
3. New image inherits character appearance from reference

**Key Rule:** IP-Adapter is optional. Prompt prefix + approved seeds provide good consistency without it.

---

### 5. WanVideoWrapper (Advanced)

WanVideoWrapper is a ComfyUI extension that provides advanced Wan 2.2 workflows including pose control and motion transfer.

**Status:** Not yet installed. Requires `ComfyUI-WanVideoWrapper` custom node.

**How it would work:**
1. Load character keyframe as reference image
2. Use pose control to animate character
3. Use motion transfer to apply motion from another video

**Key Rule:** WanVideoWrapper is optional. Built-in Wan 2.2 I2V provides good results for micro-motion.

---

## Workflow

### Step 1: Generate Character Keyframe

1. Use workflow 01 (`01_character_keyframe.json`)
2. Use `prompt_prefix` as base prompt
3. Generate multiple seeds (5-10)
4. Review and approve the best one
5. Store approved seed in `approved_seeds`

**Prompt:**
```
Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, 
wearing Nile FC jersey number 10, athletic build, determined expression, 
cartoon style, warm lighting, detailed face
```

---

### Step 2: Generate Expression Sheet

1. Use workflow 02 (`02_expression_sheet.json`)
2. Use `prompt_prefix` + expression description
3. Generate all14 expressions
4. Review and approve each expression
5. Store approved expressions in `expression_library`

**Prompt (happy):**
```
Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, 
wearing Nile FC jersey number 10, athletic build, genuine happiness, eyes slightly squinted, 
cartoon style, warm lighting, detailed face
```

---

### Step 3: Generate Scene Stills

1. Use workflow 03 (`03_scene_still.json`)
2. Use `prompt_prefix` + scene description
3. Use approved seed from `approved_seeds`
4. Review and approve stills
5. Store approved stills in asset registry

**Prompt:**
```
Egyptian young man, 22, messy black hair, expressive eyebrows, warm brown skin, 
wearing Nile FC jersey number 10, athletic build, determined expression, 
standing in football stadium, rain, dramatic lighting, 
cartoon style, warm lighting, detailed face
```

---

### Step 4: Generate I2V Clips

1. Use workflow 04 (`04_wan_i2v_micro_motion.json`)
2. Use approved keyframe as input image
3. Write motion prompt (movement only, not identity)
4. Use approved seed from `approved_seeds`
5. Review and approve clips
6. Store approved clips in asset registry

**Motion Prompt:**
```
subtle blink, slight head turn, stable character identity, stable outfit, 
static background, no scene changes, no new people, no camera cuts, no text
```

**Key Rule:** Motion prompts describe MOVEMENT only. Character identity comes from the input image.

---

### Step 5: Generate Lip-Sync Clips

1. Use workflow 05 (`05_wan_lipsync_single_speaker.json`)
2. Use character close-up as input image
3. Use cleaned dialogue WAV as input audio
4. Use approved seed from `approved_seeds`
5. Review and approve clips
6. Store approved clips in asset registry

**Key Rule:** One speaker per clip. Cut between speakers in montage.

---

## Best Practices

### Do's

- ✅ Always use `prompt_prefix` when available
- ✅ Use approved seeds for consistency
- ✅ Use expression library for emotional states
- ✅ Review and approve assets before using in production
- ✅ Store approved assets in asset registry
- ✅ Use the same style (cartoon, anime, realistic) across episodes
- ✅ Use the same lighting (warm, dramatic) across episodes
- ✅ Use the same color palette across episodes

### Don'ts

- ❌ Don't change `prompt_prefix` between episodes
- ❌ Don't use random seeds without reviewing
- ❌ Don't mix styles (cartoon + anime + realistic)
- ❌ Don't mix lighting (warm + cold + dramatic)
- ❌ Don't mix color palettes
- ❌ Don't use different character descriptions for the same character
- ❌ Don't use different expression libraries for the same character

---

## Troubleshooting

### Character Looks Different in Different Scenes

**Problem:** Character appearance changes between scenes.

**Solution:**
1. Use the same `prompt_prefix` for all scenes
2. Use the same approved seed for all scenes
3. Use the same style, lighting, and color palette
4. Check if `prompt_prefix` is being used correctly

### Character Looks Different in I2V Clips

**Problem:** Character appearance changes in I2V clips.

**Solution:**
1. Use approved keyframe as input image
2. Use approved seed for I2V generation
3. Use motion prompt (movement only, not identity)
4. Check if input image is being uploaded correctly

### Character Looks Different in Lip-Sync Clips

**Problem:** Character appearance changes in lip-sync clips.

**Solution:**
1. Use character close-up as input image
2. Use approved seed for lip-sync generation
3. Use cleaned dialogue WAV as input audio
4. Check if input image and audio are being loaded correctly

### Character Looks Different Across Episodes

**Problem:** Character appearance changes between episodes.

**Solution:**
1. Use the same `prompt_prefix` across episodes
2. Use the same approved seeds across episodes
3. Use the same expression library across episodes
4. Use the same style, lighting, and color palette across episodes
5. Document character consistency in `CHARACTERS.md`

---

## Tools

### Asset Registry

The asset registry tracks all generated assets with metadata including:
- `seed`: The seed used to generate the asset
- `prompt`: The prompt used to generate the asset
- `character_id_ref`: The character this asset belongs to
- `expression`: The expression shown in the asset
- `workflow`: The workflow used to generate the asset
- `qc_status`: Whether the asset passed QC

**Usage:**
```bash
# List all assets for a character
kora asset list --character hamza

# Find assets by seed
kora asset find --seed 509115790476228

# Find approved assets
kora asset find --qc-status approved
```

### Character CLI

The character CLI manages character profiles and consistency.

**Usage:**
```bash
# Show character profile
kora character show hamza

# Update character prompt_prefix
kora character update hamza --prompt-prefix "Egyptian young man, 22, messy black hair..."

# Add approved seed
kora character update hamza --add-seed 509115790476228

# List expressions
kora character expressions hamza
```

---

## References

- **Architecture:** `docs/ARCHITECTURE.md`
- **Workflow Usage Guide:** `docs/tutorials/workflow-usage-guide.md`
- **Character YAML:** `ALAM_EL_KORA/CHARACTERS/*.yaml`
- **Asset Registry:** `kora/core/assets.py`
