"""Tests for visual_qc engine."""

import os

from kora.engines.visual_qc import (
    QCIssue,
    QCRule,
    QCReport,
    QCSeverity,
    VisualQCEngine,
)


class TestQCSeverity:
    def test_severity_levels(self):
        assert QCSeverity.BLOCKER == "blocker"
        assert QCSeverity.ERROR == "error"
        assert QCSeverity.WARNING == "warning"
        assert QCSeverity.INFO == "info"


class TestQCRule:
    def test_rules(self):
        assert QCRule.RESOLUTION == "resolution"
        assert QCRule.FORMAT == "format"
        assert QCRule.FILE_SIZE == "file_size"
        assert QCRule.BRAND_COLORS == "brand_colors"


class TestQCIssue:
    def test_issue_model(self):
        issue = QCIssue(
            rule=QCRule.FORMAT,
            severity=QCSeverity.ERROR,
            message="Bad format",
        )
        assert issue.rule == QCRule.FORMAT
        assert issue.severity == QCSeverity.ERROR


class TestQCReport:
    def test_empty_report(self):
        report = QCReport(file_path="test.png")
        assert report.passed is True
        assert report.blocker_count == 0
        assert report.error_count == 0

    def test_add_blocker_fails(self):
        report = QCReport(file_path="test.png")
        report.add_issue(
            QCIssue(
                rule=QCRule.FORMAT,
                severity=QCSeverity.BLOCKER,
                message="Not found",
            )
        )
        assert report.passed is False
        assert report.blocker_count == 1

    def test_add_warning_still_passes(self):
        report = QCReport(file_path="test.png")
        report.add_issue(
            QCIssue(
                rule=QCRule.FILE_SIZE,
                severity=QCSeverity.WARNING,
                message="Large file",
            )
        )
        assert report.passed is True
        assert report.warning_count == 1


class TestVisualQCEngine:
    def setup_method(self):
        self.engine = VisualQCEngine()

    def test_check_missing_file(self):
        report = self.engine.check_image("nonexistent.png")
        assert report.passed is False
        assert report.blocker_count == 1

    def test_check_directory_empty(self, tmp_path):
        reports = self.engine.check_directory(tmp_path)
        assert len(reports) == 0

    def test_check_directory_with_files(self, tmp_path):
        for ext in [".png", ".jpg", ".txt"]:
            (tmp_path / f"test{ext}").write_text("data")
        reports = self.engine.check_directory(tmp_path)
        assert len(reports) == 2  # only .png and .jpg

    def test_brand_colors_defined(self):
        assert "navy" in self.engine.BRAND_COLORS
        assert "gold" in self.engine.BRAND_COLORS
        assert self.engine.BRAND_COLORS["navy"] == "0B1F3A"

    def test_generate_summary_empty(self):
        summary = self.engine.generate_summary([])
        assert summary["total_files"] == 0
        assert summary["pass_rate"] == 0

    def test_generate_summary_mixed(self):
        r1 = QCReport(file_path="a.png", passed=True)
        r2 = QCReport(file_path="b.png", passed=False)
        summary = self.engine.generate_summary([r1, r2])
        assert summary["total_files"] == 2
        assert summary["passed"] == 1
        assert summary["failed"] == 1
        assert summary["pass_rate"] == 50.0

    def test_supported_formats(self):
        assert ".png" in self.engine.SUPPORTED_FORMATS
        assert ".jpg" in self.engine.SUPPORTED_FORMATS
        assert ".webp" in self.engine.SUPPORTED_FORMATS
