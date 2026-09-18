"""Tests for NamaaTTSProvider — HF snapshot + chatterbox wrapper."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import pytest

from kora.providers.namaa import NamaaTTSProvider


class TestProviderInit:
    """Construction and defaults."""

    def test_default_cache_dir(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider()
            assert provider.cache_dir.exists()

    def test_custom_cache_dir(self) -> None:
        with TemporaryDirectory() as tmpdir:
            cache = Path(tmpdir) / "my-namaa-cache"
            with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
                provider = NamaaTTSProvider(cache_dir=cache)
                assert provider.cache_dir == cache
                assert cache.exists()

    def test_invalid_device_falls_back(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider(device="invalid-device")
            # Invalid device strings should be sanitized to "cuda"
            assert provider._device == "cuda"

    def test_cpu_device_accepted(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider(device="cpu")
            assert provider._device == "cpu"

    def test_name_property(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider()
            assert provider.name == "NAMAA-Egyptian-TTS"


class TestProviderHealthCheck:
    """Provider availability checks."""

    def test_unavailable_when_chatterbox_missing(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=False):
            provider = NamaaTTSProvider()
            health = provider.health_check()
            assert health.available is False
            assert "chatterbox" in health.detail.lower()

    def test_unavailable_when_cuda_missing(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider(device="cuda")
            # Pretend torch.cuda is unavailable
            with patch.dict(
                "sys.modules",
                {"torch": MagicMock(cuda=MagicMock(is_available=MagicMock(return_value=False)))},
            ):
                health = provider.health_check()
                assert health.available is False
                assert "CUDA" in health.detail

    def test_available_when_cpu_selected(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider(device="cpu")
            health = provider.health_check()
            assert health.available is True

    def test_is_available_shortcut(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider(device="cpu")
            assert provider.is_available() is True


class TestChatterboxAvailability:
    """The module-level `_is_chatterbox_available` helper."""

    def test_returns_false_when_chatterbox_missing(self) -> None:
        import kora.providers.namaa as namaa_mod

        # Force the cached result to False
        original = namaa_mod._NAMAA_OK
        namaa_mod._NAMAA_OK = None
        try:
            with patch.dict("sys.modules", {"chatterbox": None}):
                with pytest.raises(ImportError):
                    import chatterbox  # noqa: F401
                # Direct call to the helper
                with patch("importlib.import_module", side_effect=ImportError):
                    result = namaa_mod._is_chatterbox_available()
                    assert result is False
        finally:
            namaa_mod._NAMAA_OK = original


class TestUnload:
    """VRAM cleanup path."""

    def test_unload_no_engine(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider()
            # Unloading without ever loading should be a no-op
            provider.unload()
            assert provider._engine is None

    def test_unload_releases_engine(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=True):
            provider = NamaaTTSProvider()
            provider._engine = MagicMock()
            provider.unload()
            assert provider._engine is None


class TestGetEngineRaisesWithoutChatterbox:
    """Lazy-load path errors when chatterbox is missing."""

    def test_get_engine_raises_when_chatterbox_missing(self) -> None:
        with patch("kora.providers.namaa._is_chatterbox_available", return_value=False):
            provider = NamaaTTSProvider(device="cpu")
            with pytest.raises(RuntimeError, match="chatterbox-tts"):
                provider.get_engine()
