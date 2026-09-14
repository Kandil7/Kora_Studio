# 29 — ComfyUI Lifecycle and Workflow Management

ComfyUI is an execution backend; Kora Studio owns the workflow registry and production contract.

## Workflow record
workflow_id, semantic_name, revision, runtime compatibility, model refs, input/output schema, expected VRAM class, benchmark status, license notes, known issues, validation date.

## Lifecycle
health check → version check → model availability → workflow validation → execution → artifact collection → checksum/registration → resource evidence

## Failure policy
Transient connection failure may retry. Invalid workflow or missing model is BLOCKED. OOM gets one degraded-profile retry. Corrupt output is ERROR with bounded retry when appropriate.

## Production promotion
candidate → compatibility → RTX 5000 benchmark → Golden Episode comparison → license review → VALIDATED/PRODUCTION.

Never auto-update the production runtime without validation and rollback metadata.
