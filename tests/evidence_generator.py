"""Test evidence generator — produces verifiable test reports.

Reference: docs/STATUS-VOCABULARY.md
"""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field


class TestEvidence(BaseModel):
    """Evidence artifact for test results."""

    timestamp: str
    commit: str
    total: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    duration_seconds: float = 0.0
    test_files: list[str] = Field(default_factory=list)
    success: bool = False


def get_git_commit() -> str:
    """Get current git commit hash."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.stdout.strip()
    except Exception:
        return "unknown"


def run_test_suite() -> TestEvidence:
    """Run the full test suite and produce evidence."""
    evidence = TestEvidence(
        timestamp=datetime.now(timezone.utc).isoformat(),
        commit=get_git_commit(),
    )

    start = time.time()

    try:
        result = subprocess.run(
            ["uv", "run", "pytest", "tests/", "-v", "--tb=short", "-q"],
            capture_output=True,
            text=True,
            timeout=300,
        )

        evidence.duration_seconds = time.time() - start

        # Parse output
        output = result.stdout + result.stderr
        lines = output.split("\n")

        for line in lines:
            if "passed" in line or "failed" in line:
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == "passed":
                        evidence.passed = int(parts[i - 1])
                    elif part == "failed":
                        evidence.failed = int(parts[i - 1])
                    elif part == "error":
                        evidence.errors = int(parts[i - 1])

            elif line.startswith("tests/") and ".py" in line:
                evidence.test_files.append(line.strip())

        evidence.total = evidence.passed + evidence.failed + evidence.errors
        evidence.success = evidence.failed == 0 and evidence.errors == 0

    except subprocess.TimeoutExpired:
        evidence.duration_seconds = time.time() - start
        evidence.success = False
    except Exception as e:
        evidence.duration_seconds = time.time() - start
        evidence.success = False

    return evidence


def save_evidence(evidence: TestEvidence) -> Path:
    """Save evidence artifact."""
    evidence_dir = Path("tests/evidence")
    evidence_dir.mkdir(parents=True, exist_ok=True)

    filename = f"test-report-{evidence.commit}.json"
    filepath = evidence_dir / filename

    with open(filepath, "w") as f:
        json.dump(evidence.model_dump(), f, indent=2)

    return filepath


def verify_evidence(commit: str) -> TestEvidence | None:
    """Load evidence for a specific commit."""
    filepath = Path(f"tests/evidence/test-report-{commit}.json")
    if filepath.exists():
        with open(filepath) as f:
            data = json.load(f)
        return TestEvidence(**data)
    return None


if __name__ == "__main__":
    print("Running test suite...")
    evidence = run_test_suite()

    print(f"\nResults:")
    print(f"  Total: {evidence.total}")
    print(f"  Passed: {evidence.passed}")
    print(f"  Failed: {evidence.failed}")
    print(f"  Duration: {evidence.duration_seconds:.1f}s")
    print(f"  Success: {evidence.success}")

    filepath = save_evidence(evidence)
    print(f"\nEvidence saved to: {filepath}")
