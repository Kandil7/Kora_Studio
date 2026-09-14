# 08 — Domain Model

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Core entities

### Idea
`id, title, premise, pillar, hook, novelty_score, comedy_score, relatability_score, shareability_score, production_cost_score, status, created_at`

### ResearchItem
`id, topic, source/reference, facts, risks, created_at`

### Brief
`audience, premise, tone, duration_target, characters, locations, constraints, required_beats`

### Script
`episode_id, version, scenes, dialogue, action, hook, punchline, afterbeat, approval_state`

### Character
`id, name, bible_version, personality, visual_constraints, voice_config, asset_refs`

### Asset
`id, type, character_id, tags, path, version, source, rights/license metadata`

### Scene
`id, episode_id, duration, characters, dialogue, visual_requirements, audio_requirements, status`

### VoiceArtifact
`id, scene_id, provider, model, speaker, settings, path, duration`

### SubtitleArtifact
`id, transcript, timing_version, format, path`

### Timeline
`version, fps, resolution, tracks, clips, transitions, audio, subtitle_refs`

### Render
`id, timeline_version, encoder, settings, path, duration, checksum, status`

### Episode
Primary aggregate containing idea, brief, scripts, scenes, assets, artifacts, timeline, render, QC, publishing and analytics references.

### PublishJob
`platform, visibility, metadata, artifact, status, external_id, approval_record`

### AnalyticsItem
`episode, platform, impressions, views, CTR, retention, watch_time, engagement, subscriber_conversion`

### LearningRecord
Structured observation connecting content characteristics to measured performance with evidence and confidence.
