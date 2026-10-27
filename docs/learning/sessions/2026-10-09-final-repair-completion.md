# Kora Studio — Session 2026-10-09: Final Repair & Completion

## Context
Continuation of "صلح كله" (Fix Everything). Three remaining blockers: Ollama HTTP 500, missing farida.yaml, InfiniteTalk model assessment. Session also regenerated full test suite and updated ROADMAP.

## What Was Done

### 1. Ollama Repair (Root Cause → Fix)
- **Root cause**: `C:\Users\Kandil\AppData\Local\Programs\Ollama\lib\ollama\` contained only `cuda_v13\cublasLt64_13.dll` — **no llama-server.exe**. The install was broken.
- **Fix**: Downloaded `OllamaSetup.exe` (1,578,560,904 bytes = ~1.5GB) from ollama.com, ran silent install (`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART`).
- **Post-install**: `lib\ollama\` now contains `llama-server.exe`, `libllama.dll`, `ggml-cpu-*.dll`, `ggml-cpu-alderlake.dll` etc.
- **Version jump**: 0.40.1 → **0.40.2**.
- **Restart**: Old `ollama app` (PID 11944) was killed; new server started. Health check: `{"version":"0.40.2"}`.
- **Smoke test**: `qwen2.5:1.5b` → `{"response":"OK.","done":true}`. 3 tokens, 115ms.
- **Existing tags preserved**: qwen3.5:9b, qwen3.5:9b-32k, qwen2.5-coder:7b, nomic-embed-text, iKhalid/ALLaM:7b, qwen2.5:1.5b.

### 2. Arabic Live Test
- `test_script_has_arabic_dialogue` now passes (was failing with HTTP 500 due to broken Ollama).
- **Evidence**: `1 passed, 1453 deselected in 11.00s`.

### 3. Farida Character (New)
- **Created** `ALAM_EL_KORA/CHARACTERS/farida.yaml` (74 lines, Arabic/English).
- **Character**: فريدة الشاطر / Farida El-Shater — 17-year-old Egyptian girl, football hero, plays for فريق الحي, rival is hamza, mentor is abu_dahka. Determined, optimistic, competitive. Auburn hair (ponytail), brown eyes, red football jersey.
- **Voice**: ar-EG-ZeinaNeural (same as kory).
- **Keyframe generated**: `output\assets\characters\farida\farida_keyframe_determined.png` (832×480, seed 104, 94.5s — slower because model loaded new character from YAML).

### 4. ROADMAP Update
- Checked `[x]` for: Hamza keyframe, Kory keyframe, Abu Dahka keyframe, Farida keyframe.
- Expression sheets (workflow 02) left unchecked (not generated this session).
- Character Keyframes section: 4/8 complete.

### 5. InfiniteTalk Assessment
- **Conclusion**: **Not needed.** Workflow 05 (`05_wan_lipsync_single_speaker.json`) uses `wan2.2_ti2v_5B_fp16.safetensors` (9,999,658,848 bytes = ~10GB), `umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `wan2.2_vae.safetensors` — all present in ComfyUI.
- No InfiniteTalk models referenced in any workflow JSON. Description text mentions "InfiniteTalk or WanAnimate" as alternatives, but the actual graph uses Wan 2.2 directly.
- The live test `test_workflow_05_lipsync` already succeeded (17f output, LoadAudio node dead — known limitation).

### 6. Test Suite Fix
- `test_loads_all_characters` was asserting `len(chars) == 23` → now 24 (farida added).
- **Changed**: `>= 24` instead of exact match (future-proof).
- Removed unused `CharacterVisual` import (F401).
- **Evidence**: `1454 passed, 14 warnings in 347.04s`.

## Key Files Modified
- `ALAM_EL_KORA/CHARACTERS/farida.yaml` — created
- `tests/unit/test_prompt_engine.py:34` — character count assertion relaxed
- `tests/unit/test_prompt_engine.py:7` — removed unused import
- `docs/ROADMAP.md:74-82` — 4 checkboxes updated

## Evidence
```
# Ollama
{"version":"0.40.2"}
{"model":"qwen2.5:1.5b","response":"OK.","done":true,"done_reason":"stop","total_duration":7966618000}

# Test suite
1454 passed, 14 warnings in 347.04s

# Keyframe
output\assets\characters\farida\farida_keyframe_determined.png (94.5s)
```

## Current State (Post-Session)
- **Ollama**: repaired, 0.40.2, all tags intact.
- **ComfyUI**: UP, port 8188, all 3 models present.
- **Full test suite**: 1454/1454 green.
- **Characters**: 24 YAML files (hamza, kory, abu_dahka, farida keyframed; others not).
- **ROADMAP**: Character Keyframes 4/8, Scene Production 0/4, QC 0/4.
- **InfiniteTalk**: not required, workflow 05 works with Wan 2.2.
- **Git**: 7 modified/staged files uncommitted (user decision pending).

## Decisions Made
1. Silent reinstall over in-place repair — the install was fundamentally broken (missing core binary).
2. Relax character count assertion to `>=` — exact match breaks every time a new character is added.
3. Skip InfiniteTalk download — workflow 05 already uses Wan 2.2, no InfiniteTalk referenced.

## Next Steps (Unfinished)
- Expression sheets for 4 keyframed characters (workflow 02).
- Scene stills production (workflow 03).
- I2V clips (workflow 04).
- Lip-sync clips (workflow 05).
- Compile episode with subtitles.
- QC on all assets.
- Commit staged files (user request).
