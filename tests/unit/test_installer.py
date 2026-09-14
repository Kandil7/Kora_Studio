"""Tests for installation and configuration.

Reference: docs/34-setup-walkthrough.md
"""

from __future__ import annotations

from tempfile import TemporaryDirectory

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
