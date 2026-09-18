"""Tests for CLI commands.

Reference: docs/05-system-definition.md
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from kora.cli import cli


class TestCLI:
    """CLI entry point tests."""

    def test_help(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "عالم الكورة" in result.output

    def test_version(self) -> None:
        from kora import __version__

        runner = CliRunner()
        result = runner.invoke(cli, ["version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    def test_version_flag(self) -> None:
        from kora import __version__

        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output


class TestDoctorCommand:
    """Doctor command tests."""

    @patch("kora.cli.detect_system_info")
    @patch("kora.cli.check_ollama")
    @patch("kora.cli.check_comfyui")
    def test_doctor_json_output(
        self, mock_comfy: MagicMock, mock_ollama: MagicMock, mock_info: MagicMock
    ) -> None:
        from kora.core.hardware import GPUInfo
        from kora.core.providers import ProviderStatus

        mock_info.return_value = MagicMock(
            pytorch_version="2.11.0",
            cuda_available=True,
            cuda_version="12.8",
            ffmpeg_version="ffmpeg version 9.0.1",
            total_ram_gb=32.0,
            available_ram_gb=24.0,
            disk_free_gb=500.0,
            gpu=GPUInfo(
                name="Quadro RTX 5000",
                driver_version="580.92",
                vram_total_mb=16384,
                vram_free_mb=12000,
                vram_used_mb=4384,
                temperature_c=49,
                utilization_pct=22,
                compute_capability="7.5",
            ),
        )
        mock_ollama.return_value = ProviderStatus(
            name="Ollama", available=True, detail="2 models", models=["qwen2.5-coder:7b"]
        )
        mock_comfy.return_value = ProviderStatus(
            name="ComfyUI", available=False, detail="Connection refused"
        )

        runner = CliRunner()
        result = runner.invoke(cli, ["doctor", "--json"])
        assert result.exit_code == 0
        assert "Quadro RTX 5000" in result.output
        assert "PASS" in result.output or "true" in result.output.lower()

    @patch("kora.cli.detect_system_info")
    @patch("kora.cli.check_ollama")
    @patch("kora.cli.check_comfyui")
    def test_doctor_all_pass(
        self, mock_comfy: MagicMock, mock_ollama: MagicMock, mock_info: MagicMock
    ) -> None:
        from kora.core.hardware import GPUInfo
        from kora.core.providers import ProviderStatus

        mock_info.return_value = MagicMock(
            pytorch_version="2.11.0",
            cuda_available=True,
            cuda_version="12.8",
            ffmpeg_version="ffmpeg version 9.0.1",
            total_ram_gb=32.0,
            available_ram_gb=24.0,
            disk_free_gb=500.0,
            gpu=GPUInfo(
                name="Quadro RTX 5000",
                driver_version="580.92",
                vram_total_mb=16384,
                vram_free_mb=12000,
                vram_used_mb=4384,
                temperature_c=49,
                utilization_pct=22,
                compute_capability="7.5",
            ),
        )
        mock_ollama.return_value = ProviderStatus(
            name="Ollama", available=True, detail="2 models", models=["qwen"]
        )
        mock_comfy.return_value = ProviderStatus(name="ComfyUI", available=True, detail="Connected")

        runner = CliRunner()
        result = runner.invoke(cli, ["doctor"])
        assert result.exit_code == 0
        assert "All checks passed" in result.output

    @patch("kora.cli.detect_system_info")
    @patch("kora.cli.check_ollama")
    @patch("kora.cli.check_comfyui")
    def test_doctor_some_fail(
        self, mock_comfy: MagicMock, mock_ollama: MagicMock, mock_info: MagicMock
    ) -> None:
        from kora.core.hardware import GPUInfo
        from kora.core.providers import ProviderStatus

        mock_info.return_value = MagicMock(
            pytorch_version="",
            cuda_available=False,
            cuda_version="",
            ffmpeg_version="",
            total_ram_gb=8.0,
            available_ram_gb=4.0,
            disk_free_gb=10.0,
            gpu=GPUInfo(),  # no GPU
        )
        mock_ollama.return_value = ProviderStatus(
            name="Ollama", available=False, detail="Connection refused"
        )
        mock_comfy.return_value = ProviderStatus(
            name="ComfyUI", available=False, detail="Connection refused"
        )

        runner = CliRunner()
        result = runner.invoke(cli, ["doctor"])
        assert result.exit_code == 1
        assert "Failed" in result.output
