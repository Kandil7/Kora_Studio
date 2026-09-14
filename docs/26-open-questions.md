# 26 — Open Questions

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Blocking for production freeze
- **OQ-001:** Exact production model matrix for image/video/TTS/LipSync.
- **OQ-002:** Exact TTS provider/workflow validated for Egyptian Arabic.
- **OQ-003:** Exact short-video workflow validated on RTX 5000 Turing 16 GB.
- **OQ-004:** Exact LipSync implementation if included in Golden Episode.

## Non-blocking
- Dashboard technology.
- PostgreSQL migration timing.
- Semantic/vector memory implementation.
- Multi-platform publishing automation.
- Exact domain/social availability.
- Case-specific legal treatment.

## Assumptions to validate
- WSL2 is the preferred Windows deployment layer.
- Machine has adequate RAM/SSD.
- NVIDIA driver exposes GPU correctly to WSL2.
- Selected runtimes remain compatible with Turing.
