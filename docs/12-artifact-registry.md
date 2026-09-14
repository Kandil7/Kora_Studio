# 12 — Artifact Registry

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Philosophy
Artifacts are production evidence. Preserve them rather than treating them as disposable files.

## Layout
```text
projects/KORA-0001/
├── source/ research/ script/ voice/ scenes/ animation/ lipsync/
├── subtitles/ audio/ timeline/ thumbnail/ render/ qc/
└── manifest.json
```

## Capture
Episode ID, job ID, inputs, outputs, model/provider, workflow version, parameters, seeds when applicable, hardware profile, timings, VRAM peak when measurable, QC and publish status.

## Immutability
Approved scripts, accepted character definitions, accepted workflow/model references, and final render evidence must be versioned and preserved. Drafts and experiments may evolve only through versions.

## Storage
Large models and generated media are not normal Git history. Use manifests, checksums and external/local storage.

## Reproducibility
Exact bit-for-bit stochastic reproduction is not guaranteed; reproducibility means the system can identify the inputs, versions and settings used.
