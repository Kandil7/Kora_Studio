# ALAM EL KORA — Project Checkpoint
> **Date:** 2026-09-19
> **Status:** Production Pipeline Complete — Full Documentation — Ready for First Episode

## Summary

All 11 items from the gap analysis have been implemented. Kora Studio now has a complete shot-aware production pipeline for ALAM EL KORA using Wan 2.2 on RTX 5000 16GB. Full documentation has been created including architecture, roadmap, workflow usage guide, and character consistency guide.

## Completed Work

### 1. Shot Model (`kora/engines/script.py`)
- `ShotType` enum: ESTABLISHING, WIDE, MEDIUM, CLOSE_UP, EXTREME_CLOSE_UP, OVER_SHOULDER, INSERT
- `VisualMethod` enum: STILL_PLUS_CAMERA, WAN_I2V, LIP_SYNC, OVERLAY
- `ShotStatus` enum: DRAFT, KEYFRAME_APPROVED, MOTION_RENDERED, LIP_SYNC_RENDERED, QC_PASSED
- `Shot` model: id, shot_type, visual_method, characters, dialogue, camera, expression, asset_refs, workflow, seed, status, duration_seconds
- `SceneScript` now has `shots` field

### 2. I2V Workflow (`kora/engines/wan_video.py`)
- `_build_i2v_workflow()`: LoadImage → WAN I2V pipeline (9 nodes)
- `_build_t2v_workflow()`: Text-only pipeline (8 nodes)
- `_upload_image()`: uploads reference images to ComfyUI `/upload/image` endpoint
- `VideoGenMode.IMAGE_TO_VIDEO` / `TEXT_TO_VIDEO` routing

### 3. Character `prompt_prefix` Wiring (`kora/engines/character.py`)
- `prompt_prefix`: complete character prompt for direct use
- `negative_prompt`: generated from style + forbidden elements
- `expression_library`: dict of expressions with pose/expression/focal_point
- `generate_prompt()`: uses prompt_prefix when available, falls back to composed prompt
- `get_master_reference()`: returns keyframe path for IP-Adapter

### 4. Workflow JSON Templates (`workflows/`)
- `MANIFEST.yaml`: production policy and workflow registry
- `01_character_keyframe.json`: character keyframe generation
- `02_expression_sheet.json`: expression sheet generation
- `03_scene_still.json`: scene stills (80% of shots)
- `04_wan_i2v_micro_motion.json`: animate keyframes (2-3s, 832x480, 20 steps, cfg 5.0)
- `05_wan_lipsync_single_speaker.json`: audio-driven lip-sync (3s, 832x480)
- `06_vertical_short_reframe.json`: FFmpeg vertical crop for Shorts

### 5. AssetRegistry YAML Persistence (`kora/core/assets.py`)
- Saves to `projects/.kora/assets/registry.yaml`
- New fields: seed, prompt, prompt_version, workflow, workflow_version, character_id_ref, expression, shot_id, qc_status
- New methods: find_by_seed, find_by_workflow, find_approved, update_qc

### 6. Assembler Shot-Aware Routing (`kora/pipeline/assembler.py`)
- `_generate_videos()`: routes shots by visual_method (WAN_I2V, STILL_PLUS_CAMERA, etc.)
- `_build_motion_prompt()`: builds I2V prompts from shot expression/camera (movement only, not identity)
- `_build_timeline()`: shot-level asset resolution with fallback to scene-level (legacy)
- `render()`: generates subtitles + compiles with ASS burn-in

### 7. CLI Updates (`kora/cli.py`)
- `video generate --image/-i`: I2V mode with reference image
- `video health`: nvidia-smi VRAM check (used/total/temp/utilization)

### 8. Environment Lock (`infra/comfyui_versions.md`)
- ComfyUI commit, PyTorch, CUDA, driver, custom nodes
- VRAM budget breakdown (11GB model + 6GB encoder + 2GB VAE)
- RTX5000_SAFE and RTX5000_HERO presets
- Update procedure (never update during production)

### 9. VRAM Monitoring Script (`scripts/monitor_vram.py`)
- Logs VRAM usage to CSV during workflow execution
- Polls nvidia-smi every 0.5s

### 10. Full Documentation
- `docs/CURRENT-STATE.md`: Updated to v2.1.0 with new pipeline components
- `docs/ARCHITECTURE.md`: Complete architecture documentation with Mermaid diagrams
- `docs/ROADMAP.md`:5-phase roadmap with success criteria
- `docs/learning/sessions/2026-09-19-video-pipeline-implementation.md`: Session walkthrough
- `docs/tutorials/workflow-usage-guide.md`: How to use the6 workflow templates
- `docs/tutorials/character-consistency-guide.md`: How to maintain character consistency

## Test Results

- **1011 passed**, 8 failed, 14 skipped
- All 8 failures are pre-existing `edge_tts` module issues (not from our changes)
- Asset tests fixed with `tmp_path` fixture

## Key Configuration

| Setting | Value |
|---------|-------|
| Resolution | 832x480 |
| FPS | 24 |
| Batch | 1 |
| Steps | 20 |
| CFG | 5.0 |
| Sampler | uni_pc |
| Scheduler | simple |
| Text encoder | FP8 offload |
| VAE | tiled |

## Next Steps

1. **Install WanVideoWrapper**: Run `C:\Users\Kandil\Downloads\install-alam-el-kora-workflows.ps1` for WanVideoWrapper + 5 upstream workflows
2. **Generate first character keyframe**: Use workflow 01 for Hamza
3. **Generate expression sheet**: Use workflow 02 for Hamza's14 expressions
4. **Generate first scene still**: Use workflow 03 for a test scene
5. **Run I2V micro-motion**: Use workflow 04 with the keyframe
6. **Test full pipeline**: brief → script → TTS → video → render

## Files Modified

### Code
- `kora/engines/script.py` — Shot model
- `kora/engines/wan_video.py` — I2V workflow
- `kora/engines/character.py` — prompt_prefix wiring
- `kora/core/assets.py` — YAML persistence
- `kora/pipeline/assembler.py` — shot-aware routing + render
- `kora/cli.py` — I2V flag + nvidia-smi health check
- `tests/unit/test_assets.py` — tmp_path fixtures

### Workflows
- `workflows/MANIFEST.yaml` — production policy
- `workflows/01_character_keyframe.json` — character keyframe
- `workflows/02_expression_sheet.json` — expression sheet
- `workflows/03_scene_still.json` — scene stills
- `workflows/04_wan_i2v_micro_motion.json` — I2V micro-motion
- `workflows/05_wan_lipsync_single_speaker.json` — lip-sync
- `workflows/06_vertical_short_reframe.json` — vertical crop

### Infrastructure
- `infra/comfyui_versions.md` — environment lock
- `scripts/monitor_vram.py` — VRAM monitoring
- `D:\AI\ComfyUI\workflows\alam_el_kora_optimized.json` — optimized ComfyUI workflow

### Documentation
- `docs/CURRENT-STATE.md` — updated to v2.1.0
- `docs/ARCHITECTURE.md` — new architecture doc
- `docs/ROADMAP.md` — new roadmap
- `docs/PROJECT-CHECKPOINT.auto.md` — this file
- `docs/learning/sessions/2026-09-19-video-pipeline-implementation.md` — session walkthrough
- `docs/tutorials/workflow-usage-guide.md` — workflow usage guide
- `docs/tutorials/character-consistency-guide.md` — character consistency guide
