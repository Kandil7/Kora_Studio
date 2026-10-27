# Qwen Workflow Contract and Arabic Prompt Translation

**Date:** 2026-10-27
**Scope:** `workflows/`, `kora/engines/workflow_loader.py`, `kora/engines/prompt_translate.py`,
`kora/engines/prompt_engine.py`, `kora/engines/visual.py`, `kora/engines/model_profiles.py`,
`kora/engines/comfyui_templates.py`, `kora/cli.py`
**Verification:** `pytest tests/unit/` = 1595 passed, 7 failed (all edge-tts, external 403)

## What was wrong

1. **Workflow files could not run through the API path.** `visual.py`'s `_load_workflow`
   read `workflows/{id}.json` relative to the working directory and posted the whole
   wrapper object (`description`/`settings`/`nodes`) to `/prompt`. `{{seed}}` and other
   placeholders were never substituted. Tests passed because `_load_workflow` was mocked.
2. **Three conflicting Qwen-Image 2.1 recipes** were in play: the verified baseline
   (`qwen image generation.json`: res_multistep/simple/cfg 1.0/8 steps), content-studio's
   verified config (24 steps, CLIP type `pixart`), and the repo files (euler/cfg 4.0/50 steps).
3. **FLUX was hard-coded** as the stills model in `visual.py` and `prompt_engine.py` even
   though it crashes ComfyUI 0.39 + torch 2.11 on weight load (content-studio ADR-009).
   Animagine XL 4.0 was the default model but its checkpoint is not installed.
4. **Workflow sprawl**: five places built ComfyUI graphs with drifting settings.
5. **Broken files**: `05` had an unwired LoadAudio node (not lip-sync), `06` had no nodes,
   `04` declared fps 24 + 2 s but `length: 81` (3.375 s), and
   `D:\AI\ComfyUI\workflows\alam_el_kora_optimized.json` was an unloadable hybrid with a
   text-encoder filename that does not exist on disk.

## What was built

- **`kora/engines/workflow_loader.py`** - one contract for every workflow source. Loads
  wrapper and pure-API formats, resolves ids against the repo root, substitutes
  `{{placeholders}}` with typed coercion (seed stays an int), exports UI-format twins for
  the ComfyUI frontend, and validates links, settings-vs-node consistency, model files on
  disk, and node classes against `/object_info`.
- **`kora/engines/prompt_translate.py`** - smart Arabic-to-English prompt translation.
  Name protection (character/club names folded so spelling variants hit), longest-match
  glossary for football/cinema/emotion/dialect vocabulary, Ollama assist for leftover
  words with silent fallback, phrase assembly with duplicate collapse. Deterministic
  offline; the LLM only improves leftover fluency.
- **Prompt engine** - Qwen builders (`build_qwen_keyframe_workflow`,
  `build_qwen_expression_sheet_workflow`, `build_qwen_scene_workflow`), architecture
  dispatch including `qwen_image21`, Arabic accepted for expressions, scene descriptions,
  environments, time of day, and motion types. The SDXL clip-skip node is now actually
  wired into the text encoders.
- **Workflow files** - 01/02/03/07/08 on the locked Qwen recipe (shift 3.0, `sampling:
  flow`, res_multistep/simple/cfg 1.0/24 steps), 09 draft (8 steps, the reference config),
  04/05 with correct 4k+1 frame policy and the real `umt5_xxl_fp8_e4m3fn_scaled` encoder,
  05 declaring LatentSync 1.5 post-processing with fallback, 06 declared as FFmpeg
  post-processing.
- **CLI** - `kora workflow validate [--live]`, `kora workflow export-ui`,
  `kora prompt translate TEXT [--context visual|scene|dialogue] [--no-llm]`.
- **Model profiles** - `qwen-image-2.1-int8` is the default; Animagine and FLUX carry
  `available=False` with the reason. Recipe values live in one place.

## Decisions

- **CLIP type stays `qwen_image`.** `comfy/sd.py:1982` routes that type plus the
  qwen3vl_8b encoder to the Qwen-Image 2.1 text-encoder path. content-studio's `pixart`
  setting routes to the T5 wrapper and is wrong for this encoder; do not copy it.
- **Sampler recipe locked at 24 steps / cfg 1.0 / res_multistep / simple / shift 3.0**
  with an 8-step draft mode. Measured on this card (fixed seed 42, 1024x1024, same
  prompt, results in `output/bakeoff/`):

  | Config | Wall time | Verdict |
  |---|---|---|
  | 8 steps / cfg 1.0 | n/a (cached) | clean, flatter shading, good for drafts |
  | 24 steps / cfg 1.0 | 207 s | best quality per hour, rich shading and face detail |
  | 40 steps / cfg 4.0 | 470 s | no visible gain over 24 at 2.3x the time |

  The bake-off also exposed real sportswear brand marks on jerseys (swoosh, three
  stripes) and a crest resembling a real federation logo. The Qwen negative prompt
  now bans `brand logos, sportswear brand marks, nike swoosh, adidas stripes`.
- **Lip-sync stays post-processing.** Wan cannot condition on audio in this graph;
  workflow 05 produces a subtle-motion base clip and LatentSync 1.5 runs as a subprocess
  with per-scene fallback (content-studio ADR-010).
- **Reframe is FFmpeg, not ComfyUI** (content-studio ADR-007).

## Translation notes (measured)

- Clitics are stripped on a second lookup pass (`ال`, `و`, `ب`, `ك`, `ف`, `ل` and
  combinations). This is what turns `الجمهور`, `وهو`, `والكابتن`, `الخط` into
  glossary hits. Known false positive is avoided because phrase matches run first:
  `بكرة` stays "tomorrow", never "ball".
- The Ollama assist needs a 300 s timeout on this card. At 120 s it raised
  `ReadTimeout` whenever ComfyUI was rendering (shared VRAM), and the translator
  silently fell back to the glossary with a warning. That fallback is by design.

## Gotchas

- `to_ui_format` uses non-strict substitution on purpose: unfilled placeholders stay
  visible in the UI so an artist can type the prompt in the frontend.
- `validate_links` treats placeholders as legal; `substitute(strict=True)` is the gate
  that catches missing values at run time.
- edge-tts synthesis tests fail right now with `403 Invalid response status` from
  `speech.platform.bing.com`. That is the external service rejecting the client token,
  not a repo regression. Retry after an `edge-tts` upgrade.

## How to verify

```bash
python -m kora.cli workflow validate --live     # needs ComfyUI on 8188
python -m kora.cli prompt translate "حمزه واقف في الملعب" --no-llm
python scripts/export_ui_workflows.py           # UI twins into D:\AI\ComfyUI\workflows\kora
python -m pytest tests/unit/ -q
```
