"""Tests for provider base class and concrete providers.

Reference: docs/07-system-architecture.md, ADR-002-provider-abstractions.md
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from kora.providers.base import BaseProvider, ProviderHealth
from kora.providers.comfyui import ComfyUIProvider
from kora.providers.ollama import OllamaProvider


class TestProviderHealth:
    """ProviderHealth dataclass."""

    def test_defaults(self) -> None:
        h = ProviderHealth(available=True)
        assert h.available is True
        assert h.detail == ""
        assert h.models == []
        assert h.latency_ms == 0.0


class TestBaseProvider:
    """BaseProvider ABC contract."""

    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseProvider()  # type: ignore[abstract]

    def test_concrete_implementation(self) -> None:
        class DummyProvider(BaseProvider):
            @property
            def name(self) -> str:
                return "Dummy"

            def health_check(self) -> ProviderHealth:
                return ProviderHealth(available=True)

            def is_available(self) -> bool:
                return True

        p = DummyProvider()
        assert p.name == "Dummy"
        assert p.is_available() is True
        assert p.list_models() == []


class TestOllamaProvider:
    """Ollama provider implementation."""

    @patch("httpx.get")
    def test_health_check_available(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"models": [{"name": "qwen2.5-coder:7b"}, {"name": "nomic-embed-text"}]},
        )
        provider = OllamaProvider()
        health = provider.health_check()
        assert health.available is True
        assert len(health.models) == 2
        assert health.latency_ms >= 0

    @patch("httpx.get")
    def test_health_check_connection_refused(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        provider = OllamaProvider()
        health = provider.health_check()
        assert health.available is False

    @patch("httpx.get")
    def test_is_available(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"models": []},
        )
        provider = OllamaProvider()
        assert provider.is_available() is True

    @patch("httpx.get")
    def test_list_models(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"models": [{"name": "qwen"}]},
        )
        provider = OllamaProvider()
        assert provider.list_models() == ["qwen"]

    @patch("httpx.post")
    def test_inference_success(self, mock_post: MagicMock) -> None:
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {"response": "Hello"},
        )
        provider = OllamaProvider()
        ok, text = provider.test_inference("qwen2.5-coder:7b")
        assert ok is True
        assert text == "Hello"

    @patch("httpx.post")
    def test_inference_failure(self, mock_post: MagicMock) -> None:
        mock_post.side_effect = Exception("timeout")
        provider = OllamaProvider()
        ok, text = provider.test_inference("qwen2.5-coder:7b")
        assert ok is False
        assert "timeout" in text

    @patch("httpx.get")
    def test_health_check_non_200(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=503)
        provider = OllamaProvider()
        health = provider.health_check()
        assert health.available is False
        assert "503" in health.detail

    @patch("httpx.get")
    def test_health_check_timeout(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.TimeoutException("timed out")
        provider = OllamaProvider()
        health = provider.health_check()
        assert health.available is False
        assert "Timed out" in health.detail

    @patch("httpx.get")
    def test_health_check_generic_exception(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = RuntimeError("something broke")
        provider = OllamaProvider()
        health = provider.health_check()
        assert health.available is False
        assert "something broke" in health.detail

    @patch("httpx.post")
    def test_generate_non_200(self, mock_post: MagicMock) -> None:
        mock_post.return_value = MagicMock(status_code=500)
        provider = OllamaProvider()
        ok, text = provider.generate("model", "prompt")
        assert ok is False
        assert "500" in text

    @patch("httpx.post")
    def test_generate_timeout(self, mock_post: MagicMock) -> None:
        mock_post.side_effect = httpx.TimeoutException("timeout")
        provider = OllamaProvider()
        ok, text = provider.generate("model", "prompt")
        assert ok is False
        assert "timed out" in text.lower()

    @patch("httpx.post")
    def test_generate_connect_error(self, mock_post: MagicMock) -> None:
        mock_post.side_effect = httpx.ConnectError("refused")
        provider = OllamaProvider()
        ok, text = provider.generate("model", "prompt")
        assert ok is False
        assert "refused" in text.lower()

    @patch("httpx.post")
    def test_generate_generic_exception(self, mock_post: MagicMock) -> None:
        mock_post.side_effect = RuntimeError("disk error")
        provider = OllamaProvider()
        ok, text = provider.generate("model", "prompt")
        assert ok is False
        assert "disk error" in text


class TestComfyUIProvider:
    """ComfyUI provider implementation."""

    @patch("httpx.get")
    def test_health_check_available(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"system": {"vram_total": 16 * 1024**3}},
        )
        provider = ComfyUIProvider()
        health = provider.health_check()
        assert health.available is True
        assert "16.0 GB" in health.detail

    @patch("httpx.get")
    def test_health_check_connection_refused(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        provider = ComfyUIProvider()
        health = provider.health_check()
        assert health.available is False

    @patch("httpx.get")
    def test_list_workflows(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"KSampler": {}, "CheckpointLoader": {}},
        )
        provider = ComfyUIProvider()
        workflows = provider.list_workflows()
        assert "KSampler" in workflows
        assert "CheckpointLoader" in workflows

    @patch("httpx.get")
    def test_list_workflows_error(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = Exception("error")
        provider = ComfyUIProvider()
        assert provider.list_workflows() == []

    @patch("httpx.get")
    def test_health_check_non_200(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=503)
        provider = ComfyUIProvider()
        health = provider.health_check()
        assert health.available is False
        assert "503" in health.detail

    @patch("httpx.get")
    def test_health_check_timeout(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.TimeoutException("timed out")
        provider = ComfyUIProvider()
        health = provider.health_check()
        assert health.available is False
        assert "Timed out" in health.detail

    @patch("httpx.get")
    def test_health_check_generic_exception(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = RuntimeError("disk full")
        provider = ComfyUIProvider()
        health = provider.health_check()
        assert health.available is False
        assert "disk full" in health.detail

    @patch("httpx.get")
    def test_health_check_no_vram(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"system": {}},
        )
        provider = ComfyUIProvider()
        health = provider.health_check()
        assert health.available is True
        assert health.detail == "Connected"

    @patch("httpx.get")
    def test_is_available_delegates(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=200, json=lambda: {"system": {}})
        provider = ComfyUIProvider()
        assert provider.is_available() is True

    @patch("httpx.get")
    def test_list_workflows_non_200(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=500)
        provider = ComfyUIProvider()
        assert provider.list_workflows() == []

    @patch("httpx.get")
    def test_list_workflows_timeout(self, mock_get: MagicMock) -> None:
        mock_get.side_effect = httpx.TimeoutException("timeout")
        provider = ComfyUIProvider()
        assert provider.list_workflows() == []
