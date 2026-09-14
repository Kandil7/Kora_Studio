"""Tests for new CLI commands (script, timeline, qc).

Reference: docs/05-system-definition.md
"""

from __future__ import annotations

from click.testing import CliRunner

from kora.cli import cli


class TestScriptCLI:
    """Script CLI commands."""

    def test_script_group(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["script", "--help"])
        assert result.exit_code == 0
        assert "Script generation" in result.output

    def test_script_generate(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["script", "generate", "Test brief about football"])
        assert result.exit_code == 0
        assert "Generated script" in result.output

    def test_script_review(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["script", "review", "ep01"])
        assert result.exit_code == 0
        assert "Review for ep01" in result.output


class TestTimelineCLI:
    """Timeline CLI commands."""

    def test_timeline_group(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["timeline", "--help"])
        assert result.exit_code == 0
        assert "Timeline management" in result.output

    def test_timeline_show(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["timeline", "show", "ep01"])
        assert result.exit_code == 0
        assert "Timeline: ep01" in result.output

    def test_timeline_validate(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["timeline", "validate", "ep01"])
        assert result.exit_code == 0
        assert "PASS" in result.output


class TestQCCLI:
    """QC CLI commands."""

    def test_qc_group(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["qc", "--help"])
        assert result.exit_code == 0
        assert "Quality control" in result.output

    def test_qc_rules(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["qc", "rules"])
        assert result.exit_code == 0
        assert "QC Rules" in result.output

    def test_qc_rules_by_category(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["qc", "rules", "--category", "file"])
        assert result.exit_code == 0
        assert "QC Rules" in result.output
