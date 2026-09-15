"""QC engine — rule-based quality checks for rendered output.

Reference: docs/15-testing-verification-qc.md, docs/30-error-taxonomy.md
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field


class QCSeverity(StrEnum):
    """QC check severity levels."""

    BLOCKER = "BLOCKER"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class QCStatus(StrEnum):
    """Overall QC result."""

    PASS = "PASS"
    FAIL = "FAIL"
    PENDING = "PENDING"


class QCFinding(BaseModel):
    """A single QC finding."""

    rule_id: str
    severity: QCSeverity
    message: str
    file_path: str | None = None
    details: str = ""


class QCReport(BaseModel):
    """Complete QC report for an artifact."""

    status: QCStatus = QCStatus.PENDING
    findings: list[QCFinding] = Field(default_factory=list)
    artifact_path: str | None = None
    artifact_type: str | None = None

    @property
    def blockers(self) -> list[QCFinding]:
        return [f for f in self.findings if f.severity == QCSeverity.BLOCKER]

    @property
    def errors(self) -> list[QCFinding]:
        return [f for f in self.findings if f.severity == QCSeverity.ERROR]

    @property
    def warnings(self) -> list[QCFinding]:
        return [f for f in self.findings if f.severity == QCSeverity.WARNING]

    def has_blockers(self) -> bool:
        return len(self.blockers) > 0

    def finalize(self) -> None:
        """Determine PASS/FAIL based on findings."""
        if self.has_blockers() or self.errors:
            self.status = QCStatus.FAIL
        else:
            self.status = QCStatus.PASS


class QCRule(BaseModel):
    """A single QC rule definition."""

    id: str
    name: str
    category: str  # file, video, audio, subtitle, brand
    severity: QCSeverity = QCSeverity.ERROR
    enabled: bool = True


# ── Built-in QC rules ────────────────────────────────────────────────────────

DEFAULT_QC_RULES: list[QCRule] = [
    QCRule(id="FILE-001", name="File exists", category="file", severity=QCSeverity.BLOCKER),
    QCRule(id="FILE-002", name="File is readable", category="file", severity=QCSeverity.BLOCKER),
    QCRule(id="FILE-003", name="File size > 0", category="file", severity=QCSeverity.BLOCKER),
    QCRule(
        id="VIDEO-001", name="Video duration > 0", category="video", severity=QCSeverity.BLOCKER
    ),
    QCRule(id="VIDEO-002", name="FPS is valid", category="video", severity=QCSeverity.ERROR),
    QCRule(id="VIDEO-003", name="Resolution is valid", category="video", severity=QCSeverity.ERROR),
    QCRule(
        id="VIDEO-004",
        name="No excessive black frames",
        category="video",
        severity=QCSeverity.WARNING,
    ),
    QCRule(
        id="AUDIO-001", name="Audio track present", category="audio", severity=QCSeverity.BLOCKER
    ),
    QCRule(id="AUDIO-002", name="Audio not silent", category="audio", severity=QCSeverity.WARNING),
    QCRule(id="AUDIO-003", name="No audio clipping", category="audio", severity=QCSeverity.ERROR),
    QCRule(
        id="SUB-001", name="Subtitle timing valid", category="subtitle", severity=QCSeverity.ERROR
    ),
    QCRule(
        id="SUB-002",
        name="Subtitle text non-empty",
        category="subtitle",
        severity=QCSeverity.WARNING,
    ),
    QCRule(
        id="SUB-003",
        name="Subtitle RTL for Arabic",
        category="subtitle",
        severity=QCSeverity.INFO,
    ),
    QCRule(
        id="SUB-004",
        name="Subtitle max duration check",
        category="subtitle",
        severity=QCSeverity.WARNING,
    ),
    QCRule(
        id="BRAND-001", name="Character consistency", category="brand", severity=QCSeverity.WARNING
    ),
    QCRule(
        id="BRAND-002", name="Rights/metadata present", category="brand", severity=QCSeverity.ERROR
    ),
]


class QCEngine:
    """Rule-based QC engine that checks artifacts against defined rules."""

    def __init__(self, rules: list[QCRule] | None = None) -> None:
        self.rules = rules or DEFAULT_QC_RULES

    def check_file(self, path: Path) -> QCReport:
        """Run file-level QC checks."""
        report = QCReport(artifact_path=str(path), artifact_type="file")

        if not path.exists():
            report.findings.append(
                QCFinding(
                    rule_id="FILE-001", severity=QCSeverity.BLOCKER, message="File does not exist"
                )
            )
            report.finalize()
            return report

        if not path.is_file():
            report.findings.append(
                QCFinding(
                    rule_id="FILE-001", severity=QCSeverity.BLOCKER, message="Path is not a file"
                )
            )
            report.finalize()
            return report

        try:
            stat = path.stat()
            if stat.st_size == 0:
                report.findings.append(
                    QCFinding(
                        rule_id="FILE-003", severity=QCSeverity.BLOCKER, message="File is empty"
                    )
                )
        except OSError as e:
            report.findings.append(
                QCFinding(
                    rule_id="FILE-002",
                    severity=QCSeverity.BLOCKER,
                    message=f"Cannot read file: {e}",
                )
            )

        report.finalize()
        return report

    def check_timeline(self, timeline_data: dict) -> QCReport:
        """Run QC checks on a timeline dict."""
        report = QCReport(artifact_type="timeline")

        # Check tracks exist
        tracks = timeline_data.get("tracks", [])
        if not tracks:
            report.findings.append(
                QCFinding(
                    rule_id="VIDEO-001",
                    severity=QCSeverity.BLOCKER,
                    message="No tracks in timeline",
                )
            )

        # Check FPS
        fps = timeline_data.get("fps", 0)
        if fps <= 0:
            report.findings.append(
                QCFinding(
                    rule_id="VIDEO-002", severity=QCSeverity.ERROR, message=f"Invalid FPS: {fps}"
                )
            )
        elif fps not in (24, 25, 30, 60):
            report.findings.append(
                QCFinding(
                    rule_id="VIDEO-002", severity=QCSeverity.WARNING, message=f"Unusual FPS: {fps}"
                )
            )

        # Check resolution
        resolution = timeline_data.get("resolution", [0, 0])
        if len(resolution) == 2 and resolution[0] > 0 and resolution[1] > 0:
            w, h = resolution
            if w < 720 or h < 480:
                report.findings.append(
                    QCFinding(
                        rule_id="VIDEO-003",
                        severity=QCSeverity.WARNING,
                        message=f"Low resolution: {w}x{h}",
                    )
                )
        else:
            report.findings.append(
                QCFinding(
                    rule_id="VIDEO-003", severity=QCSeverity.ERROR, message="Invalid resolution"
                )
            )

        report.finalize()
        return report

    def get_rules(self, category: str | None = None) -> list[QCRule]:
        """Return rules, optionally filtered by category."""
        if category:
            return [r for r in self.rules if r.category == category]
        return list(self.rules)
