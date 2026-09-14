# Status Vocabulary — Truth Layer

All project documentation MUST use these terms consistently.

## Status Definitions

| Status | Definition | Evidence Required |
|--------|------------|-------------------|
| **IMPLEMENTED** | Code exists and compiles | Source code in repo |
| **WIRED** | Connected to provider/runtime | Integration code exists |
| **AVAILABLE** | Provider is running and reachable | Health check passes |
| **VALIDATED** | Tested with real data end-to-end | Test artifact exists |
| **PRODUCTION** | Deterministic, observable, recoverable | Metric evidence |

## Rules

1. **Never use "Complete" without evidence artifact**
2. **Never use "Production" without 3 successful runs**
3. **Never use "Works" without test output**
4. **Dashboard must show actual status, not aspirational**
5. **README must only claim what is VALIDATED or higher**

## Evidence Artifact Format

Every claim must have a corresponding artifact:

```
tests/evidence/
├── test-report-{commit}.json
├── golden-episode-{id}/
│   ├── brief.md
│   ├── script.json
│   ├── audio/
│   ├── timeline.json
│   ├── qc-report.json
│   └── video.mp4
└── benchmark-{date}.json
```

## Dashboard Status Mapping

```python
class ComponentStatus:
    IMPLEMENTED = "implemented"  # Code exists
    WIRED = "wired"  # Connected but not tested
    AVAILABLE = "available"  # Provider running
    VALIDATED = "validated"  # End-to-end tested
    PRODUCTION = "production"  # 3+ successful runs
```
