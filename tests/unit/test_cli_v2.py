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

    def test_timeline_show(self, tmp_path: object) -> None:
        from pathlib import Path

        # Create a minimal timeline.json so the CLI finds it
        ep_dir = Path("projects/.kora/outputs/ep01")
        ep_dir.mkdir(parents=True, exist_ok=True)
        tl_data = '{"version":"0.1","fps":30,"resolution":[1920,1080],'
        tl_data += '"duration_frames":0,"tracks":[],"transitions":[],"subtitles":[]}'
        (ep_dir / "timeline.json").write_text(tl_data, encoding="utf-8")
        try:
            runner = CliRunner()
            result = runner.invoke(cli, ["timeline", "show", "ep01"])
            assert result.exit_code == 0
            assert "Timeline: ep01" in result.output
            assert "FPS: 30" in result.output
        finally:
            (ep_dir / "timeline.json").unlink(missing_ok=True)
            ep_dir.rmdir()

    def test_timeline_validate(self, tmp_path: object) -> None:
        from pathlib import Path

        # Create a minimal timeline.json so the CLI finds it
        ep_dir = Path("projects/.kora/outputs/ep01")
        ep_dir.mkdir(parents=True, exist_ok=True)
        tl_data = '{"version":"0.1","fps":30,"resolution":[1920,1080],'
        tl_data += '"duration_frames":0,"tracks":[],"transitions":[],"subtitles":[]}'
        (ep_dir / "timeline.json").write_text(tl_data, encoding="utf-8")
        try:
            runner = CliRunner()
            result = runner.invoke(cli, ["timeline", "validate", "ep01"])
            assert result.exit_code == 0
        finally:
            (ep_dir / "timeline.json").unlink(missing_ok=True)
            ep_dir.rmdir()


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
