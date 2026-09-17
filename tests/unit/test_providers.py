"""Tests for provider health checks.

Reference: docs/07-system-architecture.md, docs/29-comfyui-lifecycle.md
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx

from kora.core.providers import ProviderStatus, check_comfyui, check_comfyui_workflows, check_ollama


class TestCheckOllama:
    """Ollama provider health check."""

    @patch("httpx.get")
    def test_ollama_available(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"models": [{"name": "qwen2.5-coder:7b"}, {"name": "nomic-embed-text"}]},
        )
        status = check_ollama()
        assert status.available is True
        assert len(status.models) == 2
        assert "qwen2.5-coder:7b" in status.models

    @patch("httpx.get")
    def test_ollama_connection_refused(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        status = check_ollama()
        assert status.available is False
        assert "refused" in status.detail.lower() or "error" in status.detail.lower()

    @patch("httpx.get")
    def test_ollama_timeout(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.TimeoutException("timed out")
        status = check_ollama()
        assert status.available is False

    @patch("httpx.get")
    def test_ollama_http_error(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=500)
        status = check_ollama()
        assert status.available is False
        assert "500" in status.detail

    @patch("httpx.get")
    def test_ollama_empty_models(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"models": []},
        )
        status = check_ollama()
        assert status.available is True
        assert len(status.models) == 0
        assert "0 models" in status.detail


class TestCheckComfyUI:
    """ComfyUI provider health check."""

    @patch("httpx.get")
    def test_comfyui_available(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"system": {"vram_total": 16 * 1024 * 1024 * 1024}},
        )
        status = check_comfyui()
        assert status.available is True
        assert "16.0 GB" in status.detail

    @patch("httpx.get")
    def test_comfyui_no_vram_info(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"system": {}},
        )
        status = check_comfyui()
        assert status.available is True
        assert status.detail == "Connected"

    @patch("httpx.get")
    def test_comfyui_connection_refused(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        status = check_comfyui()
        assert status.available is False

    @patch("httpx.get")
    def test_comfyui_timeout(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.TimeoutException("timed out")
        status = check_comfyui()
        assert status.available is False


class TestCheckComfyUIWorkflows:
    """ComfyUI workflow discovery."""

    @patch("httpx.get")
    def test_workflows_discovered(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"KSampler": {}, "CheckpointLoader": {}, "CLIPTextEncode": {}},
        )
        status = check_comfyui_workflows()
        assert status.available is True
        assert len(status.models) == 3
        assert "3 node types" in status.detail

    @patch("httpx.get")
    def test_workflows_connection_refused(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        status = check_comfyui_workflows()
        assert status.available is False

    @patch("httpx.get")
    def test_workflows_timeout(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.TimeoutException("timed out")
        status = check_comfyui_workflows()
        assert status.available is False
        assert "timed out" in status.detail.lower()

    @patch("httpx.get")
    def test_workflows_generic_exception(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = RuntimeError("disk error")
        status = check_comfyui_workflows()
        assert status.available is False
        assert "disk error" in status.detail

    @patch("httpx.get")
    def test_workflows_non_200(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=500)
        status = check_comfyui_workflows()
        assert status.available is False
        assert "500" in status.detail


class TestCheckComfyUIErrorPaths:
    """Additional ComfyUI error paths."""

    @patch("httpx.get")
    def test_comfyui_non_200(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=503)
        status = check_comfyui()
        assert status.available is False
        assert "503" in status.detail

    @patch("httpx.get")
    def test_comfyui_generic_exception(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = RuntimeError("unexpected")
        status = check_comfyui()
        assert status.available is False
        assert "unexpected" in status.detail


class TestProviderStatus:
    """ProviderStatus dataclass."""

    def test_defaults(self) -> None:
        status = ProviderStatus(name="Test")
        assert status.name == "Test"
        assert status.available is False
        assert status.models == []
