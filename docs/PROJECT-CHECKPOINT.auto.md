# Auto Checkpoint (pre-compaction snapshot)

- Time: 2026-09-20T22:28:45.600Z
- Session: ses_f4ec1abd0ffeUKF3MA7Sk1Yr4L
- Project: D:\AI\Projects\Kora_Studio

## Recent user messages (tail)
- **user**: ultra think harder to review full @docs\plan\alam_el_kora_prompt_engine_v1.md for the current project in detials
- **user**: You are doing a thorough code review of the Kora Studio project to understand what's implemented vs what the prompt engine plan (`docs/plan/alam_el_kora_prompt_engine_v1.md`) envisions.

The prompt engine has 15 sections covering: World System Prompts, Trend & Idea Engine, Script Engine, Shot-List Engine, Character Visual Prompt Engine, ComfyUI Control Prompts, Audio/Lip-Sync, Brand Visual Prompts, Publishing Engine, QC Engine, Analytics Learning Loop, Asset Registry Templates, Recommended Prompt Packs, Launch Checklist, Starter Commands.

Search the codebase for:

1. **World Bible / Canon Tracker** - Is there a `CanonTracker` class or canon tracking system? Check `kora/core/world_bible.py` and `kora/models/canon_tracker.py`
2. **Script Engine prompts** - What prompts are actually used in `kora/engines/script.py`? What format do they output?
3. **Trend prompts** - What does the trend research engine actually do? Check `kora/engines/trends.py` and `kora/core/prompt_engine.py`
4. **Shot-list engine** - Is there a shot-list generator? Is it a prompt or actual code?
5. **Character visual prompts** - Are there master portrait, expression-sheet, outfit-sheet prompts? Check if these exist as code or are just documented
6. **ComfyUI workflows** - What does `kora/engines/visual.py` and `kora/engines/wan_video.py` actually support? What workflows?
7. **Audio/Lip-sync prompts** - Does `kora/engines/lip_sync.py` exist? What lip-sync methods are supported?
8. **Brand visual prompts** - Is
- **user**: implement all in detials and commit every step

> Regenerate a curated checkpoint with /checkpoint.