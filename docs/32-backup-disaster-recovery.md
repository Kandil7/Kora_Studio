# 32 — Backup / Disaster Recovery

## Preserve
Kory Bible/source assets, workflows, model registry, episode manifests, scripts, published metadata, SQLite DB, config templates and release documentation.

## Strategy
Maintain working local copy plus off-machine backup; perform pre-release backup; periodically verify database/artifact restore.

## Recovery order
repo → config → database → Kory assets → workflow registry → runtime/model metadata → episode artifacts → services.

A backup is valid only after a restore drill succeeds. RPO/RTO targets are not considered met until measured.
