"""Tests for contracts and validator modules.

Reference: docs/07-system-architecture.md
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx

from kora.core.contracts import (
    AssetContract,
    DashboardResponse,
    EpisodeContract,
    PipelineRequest,
    PipelineResponse,
    ProviderCapability,
    ProviderInfo,
    ProviderStatus,
    QCContract,
)
from kora.core.validator import ProviderValidator


class TestProviderInfo:
    """ProviderInfo contract."""

    def test_create(self) -> None:
        info = ProviderInfo(name="test", status=ProviderStatus.HEALTHY)
        assert info.name == "test"
        assert info.status == ProviderStatus.HEALTHY

    def test_with_capabilities(self) -> None:
        info = ProviderInfo(
            name="test",
            status=ProviderStatus.HEALTHY,
            capabilities=[ProviderCapability.LLM, ProviderCapability.TTS],
        )
        assert len(info.capabilities) == 2


class TestEpisodeContract:
    """EpisodeContract model."""

    def test_defaults(self) -> None:
        ep = EpisodeContract(id="ep01", title="Test")
        assert ep.status == "draft"
        assert ep.current_revision == 1


class TestAssetContract:
    """AssetContract model."""

    def test_create(self) -> None:
        a = AssetContract(id="a1", type="image", path="/path/to/file.png")
        assert a.status == "active"


class TestQCContract:
    """QCContract model."""

    def test_defaults(self) -> None:
        qc = QCContract()
        assert qc.status == "PENDING"


class TestPipelineRequest:
    """PipelineRequest model."""

    def test_defaults(self) -> None:
        req = PipelineRequest(episode_id="ep01")
        assert req.fps == 30
        assert req.resolution == (1920, 1080)


class TestPipelineResponse:
    """PipelineResponse model."""

    def test_defaults(self) -> None:
        resp = PipelineResponse(episode_id="ep01")
        assert resp.success is False
        assert resp.qc_status == "PENDING"


class TestDashboardResponse:
    """DashboardResponse model."""

    def test_defaults(self) -> None:
        d = DashboardResponse()
        assert d.gpu_name == ""


class TestProviderValidator:
    """ProviderValidator operations."""

    def test_validate_all(self) -> None:
        validator = ProviderValidator()
        results = validator.validate_all()
        assert len(results) == 3
        names = [r.name for r in results]
        assert "ollama" in names
        assert "comfyui" in names
        assert "edge-tts" in names

    def test_summary(self) -> None:
        validator = ProviderValidator()
        summary = validator.summary()
        assert summary["total"] == 3
        assert "healthy" in summary
        assert "providers" in summary

    def test_validate_ollama(self) -> None:
        validator = ProviderValidator()
        info = validator.validate_ollama()
        assert info.name == "ollama"
        assert info.status in (ProviderStatus.HEALTHY, ProviderStatus.UNHEALTHY)

    def test_validate_comfyui(self) -> None:
        validator = ProviderValidator()
        info = validator.validate_comfyui()
        assert info.name == "comfyui"
        assert info.status in (ProviderStatus.HEALTHY, ProviderStatus.UNHEALTHY)

    def test_validate_edge_tts(self) -> None:
        validator = ProviderValidator()
        info = validator.validate_edge_tts()
        assert info.name == "edge-tts"
        assert info.status == ProviderStatus.HEALTHY

    @patch("httpx.get")
    def test_validate_ollama_non_200(self, mock_get) -> None:
        mock_get.return_value = MagicMock(status_code=503)
        validator = ProviderValidator()
        info = validator.validate_ollama()
        assert info.status == ProviderStatus.UNHEALTHY
        assert "503" in info.details

    @patch("httpx.get")
    def test_validate_ollama_connect_error(self, mock_get) -> None:
        mock_get.side_effect = httpx.ConnectError("refused")
        validator = ProviderValidator()
        info = validator.validate_ollama()
        assert info.status == ProviderStatus.UNHEALTHY
        assert "Connection refused" in info.details

    @patch("httpx.get")
    def test_validate_ollama_generic_exception(self, mock_get) -> None:
        mock_get.side_effect = RuntimeError("something broke")
        validator = ProviderValidator()
        info = validator.validate_ollama()
        assert info.status == ProviderStatus.UNHEALTHY
        assert "something broke" in info.details

    @patch("httpx.get")
    def test_validate_comfyui_success(self, mock_get) -> None:
        mock_get.return_value = MagicMock(status_code=200)
        validator = ProviderValidator()
        info = validator.validate_comfyui()
        assert info.status == ProviderStatus.HEALTHY
        assert "comfyui" in info.name

    @patch("httpx.get")
    def test_validate_comfyui_non_200(self, mock_get) -> None:
        mock_get.return_value = MagicMock(status_code=404)
        validator = ProviderValidator()
        info = validator.validate_comfyui()
        assert info.status == ProviderStatus.UNHEALTHY
        assert "404" in info.details

    @patch("httpx.get")
    def test_validate_comfyui_connect_error(self, mock_get) -> None:
        mock_get.side_effect = httpx.ConnectError("refused")
        validator = ProviderValidator()
        info = validator.validate_comfyui()
        assert info.status == ProviderStatus.UNHEALTHY
        assert "Connection refused" in info.details

    @patch("httpx.get")
    def test_validate_comfyui_generic_exception(self, mock_get) -> None:
        mock_get.side_effect = RuntimeError("broken")
        validator = ProviderValidator()
        info = validator.validate_comfyui()
        assert info.status == ProviderStatus.UNHEALTHY
        assert "broken" in info.details

    @patch("httpx.get")
    def test_validate_edge_tts_import_error(self, mock_get) -> None:
        import builtins
        import sys

        saved = sys.modules.pop("edge_tts", None)
        original_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "edge_tts":
                raise ImportError("No module named 'edge_tts'")
            return original_import(name, *args, **kwargs)

        try:
            builtins.__import__ = mock_import
            validator = ProviderValidator()
            info = validator.validate_edge_tts()
            assert info.status == ProviderStatus.UNHEALTHY
            assert "Not installed" in info.details
        finally:
            builtins.__import__ = original_import
            if saved is not None:
                sys.modules["edge_tts"] = saved
