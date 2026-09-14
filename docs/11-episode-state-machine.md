# 11 — Episode State Machine

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

```text
DRAFT → IDEA_APPROVED → SCRIPTING → SCRIPT_APPROVED → AUDIO_READY → VISUALS_READY → RENDERING → QC → READY_TO_PUBLISH → PRIVATE_UPLOADED → PUBLISHED → ANALYTICS
```

## Failure states
Any production state may enter `FAILED` with error code, class, job, retry eligibility and attempt count.

`FAILED → RETRY_PENDING → prior state` for recoverable failures.

`FAILED → BLOCKED` for non-recoverable or unresolved failures.

## Transition evidence
- IDEA_APPROVED: idea passes screening.
- SCRIPT_APPROVED: comedy review + creator approval.
- AUDIO_READY: voice artifacts valid.
- VISUALS_READY: required assets exist.
- RENDERING: valid timeline.
- QC: render exists.
- READY_TO_PUBLISH: mandatory QC passes.
- PRIVATE_UPLOADED: private upload complete.
- PUBLISHED: human approval recorded.
- ANALYTICS: metrics can be attached.

No transition is valid without its required evidence.
