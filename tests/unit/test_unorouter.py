"""Tests for kora/providers/unorouter.py."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from kora.providers.unorouter import (
    FREE_MODEL_CATALOG,
    FreeModel,
    ModelCategory,
    RateLimiter,
    UnoRouterProvider,
)


class TestRateLimiter:
    def test_no_wait_first_call(self):
        limiter = RateLimiter(min_interval=60.0)
        wait = limiter.wait_if_needed("model-a")
        assert wait == 0

    def test_waits_on_second_call(self):
        limiter = RateLimiter(min_interval=60.0)
        limiter.wait_if_needed("model-a")
        # Second call immediately should trigger wait
        with patch("kora.providers.unorouter.time.sleep") as mock_sleep:
            limiter.wait_if_needed("model-a")
            mock_sleep.assert_called_once()

    def test_different_models_independent(self):
        limiter = RateLimiter(min_interval=60.0)
        limiter.wait_if_needed("model-a")
        # Different model should not wait
        with patch("kora.providers.unorouter.time.sleep") as mock_sleep:
            limiter.wait_if_needed("model-b")
            mock_sleep.assert_not_called()


class TestFreeModel:
    def test_is_free(self):
        m = FreeModel(id="deepseek-v4-flash:free", name="Test", category=ModelCategory.LLM)
        assert m.is_free is True

    def test_not_free(self):
        m = FreeModel(id="deepseek-v4-flash", name="Test", category=ModelCategory.LLM)
        assert m.is_free is False


class TestFreeModelCatalog:
    def test_has_llm_models(self):
        llm = [m for m in FREE_MODEL_CATALOG.values() if m.category == ModelCategory.LLM]
        assert len(llm) >= 5

    def test_has_image_models(self):
        img = [m for m in FREE_MODEL_CATALOG.values() if m.category == ModelCategory.IMAGE]
        assert len(img) >= 2

    def test_has_embedding_models(self):
        emb = [m for m in FREE_MODEL_CATALOG.values() if m.category == ModelCategory.EMBEDDING]
        assert len(emb) >= 2

    def test_has_audio_models(self):
        audio = [m for m in FREE_MODEL_CATALOG.values() if m.category == ModelCategory.AUDIO]
        assert len(audio) >= 1

    def test_all_free_models_end_with_free(self):
        for m in FREE_MODEL_CATALOG.values():
            assert m.is_free, f"{m.id} should end with :free"

    def test_arabic_tagged_models(self):
        arabic = [m for m in FREE_MODEL_CATALOG.values() if "arabic" in m.tags]
        assert len(arabic) >= 2


class TestUnoRouterProvider:
    def test_init_no_key(self):
        with patch.dict("os.environ", {}, clear=True):
            p = UnoRouterProvider()
            assert p._api_key == ""

    def test_init_with_key(self):
        p = UnoRouterProvider(api_key="test-key")
        assert p._api_key == "test-key"

    def test_health_check_no_key(self):
        with patch.dict("os.environ", {}, clear=True):
            p = UnoRouterProvider()
            h = p.health_check()
            assert h.available is False
            assert "UNOROUTER_API_KEY" in h.detail

    def test_health_check_with_key(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {"id": "model-a:free"},
                {"id": "model-b:free"},
                {"id": "model-c"},
            ]
        }
        with patch.object(p._http, "get", return_value=mock_response):
            h = p.health_check()
            assert h.available is True
            assert "2 free" in h.detail

    def test_list_models_free_only(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {"id": "a:free"},
                {"id": "b:free"},
                {"id": "c"},
            ]
        }
        with patch.object(p._http, "get", return_value=mock_response):
            models = p.list_models(free_only=True)
            assert len(models) == 2

    def test_list_models_all(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": [{"id": "a:free"}, {"id": "b"}]}
        with patch.object(p._http, "get", return_value=mock_response):
            models = p.list_models(free_only=False)
            assert len(models) == 2

    def test_get_free_models_by_category(self):
        p = UnoRouterProvider(api_key="test-key")
        llm = p.get_free_models(category=ModelCategory.LLM)
        assert all(m.category == ModelCategory.LLM for m in llm)
        assert len(llm) >= 5

    def test_complete(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "Hello!"}}]}
        with patch.object(p._http, "post", return_value=mock_response):
            result = p.complete(
                model="deepseek-v4-flash:free",
                messages=[{"role": "user", "content": "Hi"}],
            )
            assert result == "Hello!"

    def test_complete_rate_limit_retry(self):
        p = UnoRouterProvider(api_key="test-key")
        error_response = MagicMock()
        error_response.status_code = 429
        error_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "429", request=MagicMock(), response=error_response
        )

        success_response = MagicMock()
        success_response.status_code = 200
        success_response.raise_for_status = MagicMock()
        success_response.json.return_value = {"choices": [{"message": {"content": "OK"}}]}

        with patch.object(p._http, "post", side_effect=[error_response, success_response]):
            with patch("kora.providers.unorouter.time.sleep"):
                result = p.complete(
                    model="test:free",
                    messages=[{"role": "user", "content": "test"}],
                )
                assert result == "OK"

    def test_generate_image(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"data": [{"url": "https://example.com/image.png"}]}
        with patch.object(p._http, "post", return_value=mock_response):
            url = p.generate_image(
                model="gpt-image-2:free",
                prompt="Egyptian man in kitchen",
            )
            assert url == "https://example.com/image.png"

    def test_transcribe(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"text": "مرحبا بالعالم"}

        with patch.object(p._http, "post", return_value=mock_response):
            with patch("builtins.open", MagicMock()):
                text = p.transcribe(
                    model="whisper-large-v3-turbo:free",
                    audio_path="test.wav",
                )
                assert text == "مرحبا بالعالم"

    def test_embed(self):
        p = UnoRouterProvider(api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"data": [{"embedding": [0.1, 0.2, 0.3]}]}
        with patch.object(p._http, "post", return_value=mock_response):
            embeddings = p.embed(
                model="bge-multilingual-gemma2:free",
                text="test text",
            )
            assert len(embeddings) == 1
            assert len(embeddings[0]) == 3
