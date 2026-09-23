"""Tests for video_qc engine."""

from kora.engines.video_qc import Severity, VideoIssue, VideoQC, VideoQCReport


class TestSeverity:
    def test_severities(self):
        assert Severity.CRITICAL == "critical"
        assert Severity.WARNING == "warning"
        assert Severity.INFO == "info"


class TestVideoIssue:
    def test_issue(self):
        issue = VideoIssue(check="fps", severity=Severity.INFO, message="OK")
        assert issue.check == "fps"
        assert issue.severity == Severity.INFO


class TestVideoQCReport:
    def test_add_issue_pass(self):
        report = VideoQCReport()
        report.add_issue("test", Severity.INFO, "all good")
        assert report.passed is True
        assert len(report.issues) == 1

    def test_add_issue_critical_fails(self):
        report = VideoQCReport()
        report.add_issue("test", Severity.CRITICAL, "bad")
        assert report.passed is False


class TestVideoQC:
    def setup_method(self):
        self.qc = VideoQC()

    def test_validate_missing_file(self):
        report = self.qc.validate("nonexistent.mp4")
        assert report.passed is False
        assert any(i.check == "file_exists" for i in report.issues)

    def test_validate_sync_missing_file(self):
        report = self.qc.validate_sync("nonexistent.mp4", audio_duration=10.0)
        assert any(i.check == "probe" for i in report.issues)

    def test_parse_fps_fraction(self):
        assert self.qc._parse_fps("24/1") == 24.0
        assert abs(self.qc._parse_fps("30000/1001") - 29.97) < 0.01

    def test_parse_fps_invalid(self):
        assert self.qc._parse_fps("invalid") == 0
