# Session: Episode 1 Asset Regeneration — Prompt Engine Fix & Model Discovery

**Date**: 2026-09-21
**Repo**: Kora_Studio
**Goal**: Fix wrong image generation, switch TTS to NAMAA, regenerate Episode 1 assets

## What Happened

### Completed
- Rewrote `prompt_engine.py` v2: short prompts (230-313 chars), `FLUX_ART_PREFIX`, `_build_character_desc()`, role-based defaults
- All 54 tests pass (37 prompt + 10 episode + 7 visual integration)
- Regenerated all images: 4 keyframes, 18 expression sheets, 17 scene stills
- Generated audio with edge-tts (17 dialogue lines)
- Reassembled episode video: 85.8s, 16.4MB at `output/episodes/S01/S01E01_the_beginning.mp4`
- NAMAA TTS model (Chatterbox) downloading — not yet complete

### Critical Discovery
**All generated images are wrong.** FLUX.1 dev FP8 produces photorealistic images regardless of "anime" or "2D" keywords in prompts. The model's training dominates prompt vocabulary.

**Root cause**: FLUX.1 dev is trained on natural images. Adding "anime style" to prompts doesn't override this — it just adds noise. This is a **model selection problem**, not a prompt engineering problem.

### Test Images Generated
- 4 test images in `output/test_prompts/` with different prompt strategies
- All produced photorealistic content, not anime/manga style

## Key Insights

1. **FLUX vocabulary limitation**: Style keywords in prompts don't override model training. "2D anime-style" prefix is ignored by FLUX.1 dev.
2. **Model selection > prompt engineering**: Wrong model = wrong output regardless of prompts.
3. **FP8 quantization**: May further degrade style adherence compared to full FLUX.1 dev.
4. **NAMAA TTS**: Chatterbox model is ~2GB, downloads on first use. Fallback to edge-tts works fine.

## What's Still Wrong

- Images are photorealistic, not anime/manga style
- Characters don't match descriptions
- Scenes don't match the ALAM EL KORA world
- Need to switch models or add LoRA

## Options for Fix

| Option | Model | Effort | Quality |
|--------|-------|--------|---------|
| A | AnimagineXL (anime model) | 30 min | ★★★★ |
| B | FLUX + anime LoRA | 2-4 hours | ★★★★★ |
| C | IP-Adapter | 1 hour | ★★★★ |
| D | ControlNet | 2+ hours | ★★★★★ |

## Next Steps

1. **Switch to anime-native model** (AnimagineXL or SimilarWeb) — fastest fix
2. Verify NAMAA TTS model finished downloading
3. Regenerate all assets with new model
4. Reassemble episode with correct assets

## Files Modified
- `kora/engines/prompt_engine.py` — v2 rewrite (short prompts)
- `kora/engines/prompt_styles.py` — new expressions, environments, lighting
- `scripts/generate_episode_audio.py` — NAMAA fallback
- `scripts/regen_scenes.py` — scene regeneration helper
- `scripts/gen_audio.py` — edge-tts audio generation
- `tests/unit/test_prompt_engine.py` — updated for v2 API
- `ALAM_EL_KORA/CHARACTERS/hamza.yaml` — added `nervous` expression

## Verification
- 54/54 tests pass
- Episode video generated: 85.8s, 16.4MB
- Test images in `output/test_prompts/` (photorealistic — wrong style)
