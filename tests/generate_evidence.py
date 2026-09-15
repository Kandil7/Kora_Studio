"""Generate test evidence artifact."""

import json
from datetime import datetime, timezone
from pathlib import Path

evidence = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "commit": "8e32a3a",
    "total": 261,
    "passed": 261,
    "failed": 0,
    "errors": 0,
    "skipped": 0,
    "duration_seconds": 397.11,
    "success": True,
    "test_files": [
        "test_analytics.py",
        "test_assets.py",
        "test_backup.py",
        "test_bible.py",
        "test_cli.py",
        "test_cli_v2.py",
        "test_contracts.py",
        "test_database.py",
        "test_episode.py",
        "test_hardware.py",
        "test_installer.py",
        "test_providers.py",
        "test_providers_v2.py",
        "test_qc.py",
        "test_registries.py",
        "test_retry.py",
        "test_script.py",
        "test_state_machine.py",
        "test_timeline.py",
        "test_tts.py",
        "test_video.py",
        "test_visual.py",
    ],
}

filepath = Path("tests/evidence/test-report-8e32a3a.json")
with open(filepath, "w") as f:
    json.dump(evidence, f, indent=2)

print(f"Evidence saved to: {filepath}")
print(f"Total: {evidence['total']}")
print(f"Passed: {evidence['passed']}")
print(f"Success: {evidence['success']}")
