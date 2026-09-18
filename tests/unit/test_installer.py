"""Tests for installation and configuration.

Reference: docs/34-setup-walkthrough.md
"""

from __future__ import annotations

from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.core.installer import InstallResult, KoraConfig, check_prerequisites


class TestKoraConfig:
    """KoraConfig operations."""

    def test_defaults(self) -> None:
        cfg = KoraConfig()
        assert cfg.ollama_url == "http://localhost:11434"
        assert cfg.comfyui_url == "http://localhost:8188"
        assert cfg.default_model == "qwen3.5:9b"

    def test_save_and_load(self) -> None:
        with TemporaryDirectory() as tmpdir:
            config_path = f"{tmpdir}/kora.json"
            cfg = KoraConfig(default_model="test-model")
            cfg.save(config_path)

            loaded = KoraConfig.load(config_path)
            assert loaded.default_model == "test-model"

    def test_load_missing_file(self) -> None:
        cfg = KoraConfig.load("/nonexistent/kora.json")
        assert cfg.default_model == "qwen3.5:9b"


class TestInstallResult:
    """InstallResult model."""

    def test_defaults(self) -> None:
        result = InstallResult()
        assert result.success is False
        assert result.checks == []


class TestCheckPrerequisites:
    """check_prerequisites function."""

    def test_returns_result(self) -> None:
        result = check_prerequisites()
        assert isinstance(result, InstallResult)
        assert len(result.checks) >= 3

    def test_python_check(self) -> None:
        result = check_prerequisites()
        python_check = next((c for c in result.checks if c["name"] == "Python"), None)
        assert python_check is not None
        assert python_check["status"] == "ok"

    @patch("subprocess.run")
    def test_ffmpeg_not_found(self, mock_run) -> None:
        mock_run.side_effect = FileNotFoundError("ffmpeg not found")
        from kora.core.installer import check_prerequisites

        result = check_prerequisites()
        ffmpeg_check = next((c for c in result.checks if c["name"] == "FFmpeg"), None)
        assert ffmpeg_check is not None
        assert ffmpeg_check["status"] == "error"
        assert any("FFmpeg not found" in e for e in result.errors)

    @patch("subprocess.run")
    def test_ffmpeg_generic_exception(self, mock_run) -> None:
        mock_run.side_effect = OSError("permission denied")
        from kora.core.installer import check_prerequisites

        result = check_prerequisites()
        ffmpeg_check = next((c for c in result.checks if c["name"] == "FFmpeg"), None)
        assert ffmpeg_check is not None
        assert ffmpeg_check["status"] == "error"

    @patch("httpx.get")
    def test_ollama_http_error(self, mock_get) -> None:
        mock_get.return_value = MagicMock(status_code=503)
        from kora.core.installer import check_prerequisites

        result = check_prerequisites()
        ollama_check = next((c for c in result.checks if c["name"] == "Ollama"), None)
        assert ollama_check is not None
        assert ollama_check["status"] == "warning"

    @patch("httpx.get")
    def test_ollama_connection_failure(self, mock_get) -> None:
        mock_get.side_effect = Exception("connection refused")
        from kora.core.installer import check_prerequisites

        result = check_prerequisites()
        ollama_check = next((c for c in result.checks if c["name"] == "Ollama"), None)
        assert ollama_check is not None
        assert ollama_check["status"] == "warning"
