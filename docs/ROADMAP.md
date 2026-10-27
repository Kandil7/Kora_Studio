# ROADMAP.md — عالم الكورة Production Roadmap

> **Last updated:** 2026-09-19
> **Current Phase:** Production Pipeline Complete — Ready for First Episode

---

## Phase 1: Foundation (Complete ✅)

### Core System
- [x] Project structure and configuration
- [x] CLI framework (42+ commands)
- [x] REST API + WebSocket dashboard
- [x] SQLite database + analytics
- [x] State machine (episode lifecycle)
- [x] QC engine (16 rules)
- [x] Batch processing
- [x] Backup/DR system

### Engines
- [x] Script engine (Ollama qwen3.5:9b)
- [x] TTS engine (Edge TTS + NAMAA voice cloning)
- [x] Timeline engine (JSON-based, frame-accurate)
- [x] Compiler engine (FFmpeg + NVENC)
- [x] Video assembly engine
- [x] Subtitle engine (ASS/SRT, Arabic RTL)
- [x] Publishing engine (5 platforms)
- [x] Visual engine (ComfyUI integration)

### Content
- [x] World Bible (6 universes, 20+ clubs, 10+ tournaments)
- [x] Character system (4 launch characters)
- [x] Brand system (tokens, guidelines)
- [x] Trend research (15+ platforms)

---

## Phase 2: Video Production Pipeline (Complete ✅)

### Wan 2.2 Integration
- [x] ComfyUI setup and verification
- [x] Wan 2.2 models downloaded (16.89 GB total)
- [x] Wan 2.2 T2V workflow working
- [x] Wan 2.2 I2V workflow working
- [x] MP4 output via CreateVideo + SaveVideo

### Shot-Aware Architecture
- [x] Shot model (ShotType, VisualMethod, ShotStatus)
- [x] Character prompt_prefix wiring
- [x] Expression library integration
- [x] Assembler shot-aware routing
- [x] Motion prompt building

### Workflow Templates
- [x] 01_character_keyframe.json
- [x] 02_expression_sheet.json
- [x] 03_scene_still.json
- [x] 04_wan_i2v_micro_motion.json
- [x] 05_wan_lipsync_single_speaker.json
- [x] 06_vertical_short_reframe.json
- [x] MANIFEST.yaml (production policy)

### Infrastructure
- [x] AssetRegistry YAML persistence
- [x] Environment lock (infra/comfyui_versions.md)
- [x] VRAM monitoring script
- [x] nvidia-smi health check in CLI
- [x] FFmpeg subtitle burn-in

---

## Phase 3: First Episode (In Progress 🔄)

### Character Keyframes
- [x] Generate Hamza keyframe (workflow 01)
- [ ] Generate Hamza expression sheet (workflow 02)
- [x] Generate Kory keyframe
- [ ] Generate Kory expression sheet
- [x] Generate Abu Dahka keyframe
- [ ] Generate Abu Dahka expression sheet
- [x] Generate Farida keyframe
- [ ] Generate Farida expression sheet

### Scene Production
- [ ] Generate scene stills (workflow 03)
- [ ] Generate I2V clips (workflow 04)
- [ ] Generate lip-sync clips (workflow 05)
- [ ] Compile episode with subtitles

### Quality Control
- [ ] Run QC on all assets
- [ ] Verify character consistency
- [ ] Verify lip-sync quality
- [ ] Verify VRAM usage stays under 16GB

---

## Phase 4: Production Optimization (Planned 📋)

### Character Consistency
- [ ] Install IP-Adapter for character consistency
- [ ] Install WanVideoWrapper for advanced workflows
- [ ] Test pose control (workflow 07)
- [ ] Test WanAnimate (workflow 08/09)

### Lip-Sync
- [ ] Test InfiniteTalk audio-driven lip-sync
- [ ] Optimize lip-sync quality
- [ ] Add multi-speaker support

### Performance
- [ ] Profile VRAM usage during generation
- [ ] Optimize batch processing
- [ ] Add parallel generation support
- [ ] Test 720p with block swap

### Automation
- [x] Add shot list generation command (`kora script shot-list`)
- [x] Add expression sheet generation command (`kora visual expression-sheet`)
- [x] Add scene still generation command (`kora visual scene-still`)
- [x] Add I2V batch generation command (`kora video i2v-batch`)
- [x] Add keyframe generation command (`kora visual keyframe`)

---

## Phase 5: Scale (Future 🔮)

### Multi-Episode Production
- [ ] Episode template system
- [ ] Character reuse across episodes
- [ ] Scene reuse across episodes
- [ ] Batch episode generation

### Publishing
- [ ] YouTube OAuth integration
- [ ] TikTok OAuth integration
- [ ] Automated upload workflow
- [ ] Analytics dashboard

### Advanced Features
- [x] STT — CohereX Arabic ASR (replaces Whisper, WER 25.87 vs 36.86)
- [x] Audio-based subtitle generation via `generate_from_audio()`
- [ ] Auto-subtitle generation from rendered audio
- [ ] Voice cloning optimization
- [ ] Background music generation

---

## Timeline

| Phase | Status | Target Date |
|-------|--------|-------------|
| Phase 1: Foundation | ✅ Complete | 2026-09-18 |
| Phase 2: Video Pipeline | ✅ Complete | 2026-09-19 |
| Phase 3: First Episode | 🔄 In Progress | 2026-09-20 |
| Phase 4: Optimization | 📋 Planned | 2026-09-25 |
| Phase 5: Scale | 🔮 Future | 2026-10-01 |

---

## Success Criteria

### First Episode
- [ ] All4 characters have keyframes
- [ ] All4 characters have expression sheets
- [ ] At least5 scene stills generated
- [ ] At least3 I2V clips generated
- [ ] At least2 lip-sync clips generated
- [ ] Episode compiles to MP4 with subtitles
- [ ] VRAM stays under 16GB during generation
- [ ] Total generation time < 30 minutes

### Production Quality
- [ ] Character consistency > 80% (manual review)
- [ ] Lip-sync quality > 70% (manual review)
- [ ] No OOM errors during generation
- [ ] No ComfyUI crashes during generation
- [ ] All assets tracked in registry

---

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| OOM at 720p | High | Use 480p default, block swap for 720p |
| Character inconsistency | High | Use prompt_prefix + approved seeds |
| Lip-sync quality | Medium | Use one speaker per clip, manual review |
| ComfyUI crashes | Medium | Environment lock, never update during production |
| Long generation times | Low | Use RTX5000_SAFE preset, batch processing |

---

## References

- **Architecture:** `docs/ARCHITECTURE.md`
- **Current State:** `docs/CURRENT-STATE.md`
- **Environment Lock:** `infra/comfyui_versions.md`
- **Workflow Templates:** `workflows/MANIFEST.yaml`
- **VRAM Budget:** `docs/13-hardware-vram-profile.md`
