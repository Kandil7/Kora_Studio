"""Tests for QC engine module.

Reference: docs/15-testing-verification-qc.md, docs/30-error-taxonomy.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from kora.engines.qc import (
    QCEngine,
    QCFinding,
    QCReport,
    QCRule,
    QCSeverity,
    QCStatus,
)


class TestQCSeverity:
    """QC severity levels."""

    def test_all_levels(self) -> None:
        levels = [s.value for s in QCSeverity]
        assert "BLOCKER" in levels
        assert "ERROR" in levels
        assert "WARNING" in levels
        assert "INFO" in levels


class TestQCFinding:
    """QCFinding model."""

    def test_minimal(self) -> None:
        f = QCFinding(rule_id="TEST-001", severity=QCSeverity.ERROR, message="test")
        assert f.rule_id == "TEST-001"
        assert f.severity == QCSeverity.ERROR


class TestQCReport:
    """QCReport model."""

    def test_empty(self) -> None:
        r = QCReport()
        assert r.status == QCStatus.PENDING
        assert r.findings == []

    def test_has_blockers(self) -> None:
        r = QCReport(
            findings=[QCFinding(rule_id="B1", severity=QCSeverity.BLOCKER, message="blocker")]
        )
        assert r.has_blockers() is True

    def test_finalize_pass(self) -> None:
        r = QCReport(
            findings=[
                QCFinding(rule_id="W1", severity=QCSeverity.WARNING, message="warn"),
                QCFinding(rule_id="I1", severity=QCSeverity.INFO, message="info"),
            ]
        )
        r.finalize()
        assert r.status == QCStatus.PASS

    def test_finalize_fail_blocker(self) -> None:
        r = QCReport(
            findings=[QCFinding(rule_id="B1", severity=QCSeverity.BLOCKER, message="blocker")]
        )
        r.finalize()
        assert r.status == QCStatus.FAIL

    def test_finalize_fail_error(self) -> None:
        r = QCReport(findings=[QCFinding(rule_id="E1", severity=QCSeverity.ERROR, message="error")])
        r.finalize()
        assert r.status == QCStatus.FAIL


class TestQCRule:
    """QCRule model."""

    def test_defaults(self) -> None:
        rule = QCRule(id="T-001", name="Test", category="test")
        assert rule.severity == QCSeverity.ERROR
        assert rule.enabled is True


class TestQCEngine:
    """QCEngine operations."""

    def test_default_rules(self) -> None:
        engine = QCEngine()
        rules = engine.get_rules()
        assert len(rules) >= 10

    def test_filter_by_category(self) -> None:
        engine = QCEngine()
        file_rules = engine.get_rules(category="file")
        assert all(r.category == "file" for r in file_rules)
        assert len(file_rules) >= 2

    def test_check_file_missing(self) -> None:
        engine = QCEngine()
        report = engine.check_file(Path("/nonexistent/file.mp4"))
        assert report.status == QCStatus.FAIL
        assert report.has_blockers()

    def test_check_file_empty(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "empty.mp4"
            path.touch()
            engine = QCEngine()
            report = engine.check_file(path)
            assert report.has_blockers()

    def test_check_file_valid(self) -> None:
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "valid.mp4"
            path.write_bytes(b"fake video data")
            engine = QCEngine()
            report = engine.check_file(path)
            assert report.status == QCStatus.PASS

    def test_check_timeline_empty(self) -> None:
        engine = QCEngine()
        report = engine.check_timeline({})
        assert report.status == QCStatus.FAIL

    def test_check_timeline_invalid_fps(self) -> None:
        engine = QCEngine()
        report = engine.check_timeline({"tracks": [{"id": "t1"}], "fps": 0})
        assert report.status == QCStatus.FAIL

    def test_check_timeline_valid(self) -> None:
        engine = QCEngine()
        report = engine.check_timeline(
            {
                "tracks": [{"id": "t1"}],
                "fps": 30,
                "resolution": [1920, 1080],
            }
        )
        assert report.status == QCStatus.PASS

    def test_check_timeline_low_resolution(self) -> None:
        engine = QCEngine()
        report = engine.check_timeline(
            {
                "tracks": [{"id": "t1"}],
                "fps": 30,
                "resolution": [640, 480],
            }
        )
        # Should have warnings, not blockers
        assert report.status == QCStatus.PASS
        assert len(report.warnings) > 0
