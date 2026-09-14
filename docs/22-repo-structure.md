# 22 — Repo Structure

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

```text
kora-studio/
├── apps/{api,worker,dashboard}
├── core/{config,database,jobs,artifacts,hardware,scheduler,logging}
├── engines/{research,ideation,script,comedy,voice,visual,animation,lipsync,subtitles,audio,editing,thumbnail,qc,publishing,analytics}
├── providers/{llm,tts,stt,image,video,lipsync}
├── characters/kory
├── workflows/{image,video,lipsync,upscale}
├── configs
├── models
├── assets
├── projects
├── outputs
├── tests
├── install
├── scripts
└── docs
```

Large model weights, generated videos, secrets, local DBs and transient logs do not belong in normal Git history. Manifests and metadata should reference them.

Recommended branches: `main`, `develop`, `feature/*`, `fix/*`, `release/*`.
