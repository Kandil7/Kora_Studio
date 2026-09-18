"""UnoRouter provider — 190+ free AI models via OpenAI-compatible API.

UnoRouter aggregates free models from 18+ providers (Groq, Gemini, Cerebras,
SambaNova, Mistral, Cloudflare, NVIDIA NIM, SiliconFlow, etc.) behind one
endpoint. Free models have `:free` suffix, ~1 req/min rate limit.

Reference: https://unorouter.com/en/models
API: https://api.unorouter.com/v1 (OpenAI-compatible)
Key: https://unorouter.com/token
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from enum import StrEnum

import httpx
from pydantic import BaseModel, Field

from kora.core.logging import get_logger
from kora.providers.base import BaseProvider, ProviderHealth

logger = get_logger("unorouter")

# ── Rate Limiter ────────────────────────────────────────────────────────


class RateLimiter:
    """Per-model rate limiter (~1 req/min per free model)."""

    def __init__(self, min_interval: float = 60.0) -> None:
        self._min_interval = min_interval
        self._last_call: dict[str, float] = {}

    def wait_if_needed(self, model: str) -> float:
        """Returns wait time in seconds (0 if no wait needed)."""
        now = time.time()
        last = self._last_call.get(model, 0)
        wait = max(0, self._min_interval - (now - last))
        if wait > 0:
            logger.debug(f"Rate limit: waiting {wait:.1f}s for {model}")
            time.sleep(wait)
        self._last_call[model] = time.time()
        return wait


# ── Models ──────────────────────────────────────────────────────────────


class ModelCategory(StrEnum):
    """Model categories for routing."""

    LLM = "llm"
    EMBEDDING = "embedding"
    IMAGE = "image"
    AUDIO = "audio"
    MODERATION = "moderation"


@dataclass
class FreeModel:
    """A free model from UnoRouter."""

    id: str
    name: str
    category: ModelCategory
    context: int = 0
    provider: str = ""
    tags: list[str] = field(default_factory=list)

    @property
    def is_free(self) -> bool:
        return self.id.endswith(":free")


# Curated free models for Kora Studio tasks
FREE_MODEL_CATALOG: dict[str, FreeModel] = {
    # ── LLM (Script Generation, Comedy Review) ──
    "deepseek-v4-flash:free": FreeModel(
        id="deepseek-v4-flash:free",
        name="DeepSeek V4 Flash",
        category=ModelCategory.LLM,
        context=1_000_000,
        provider="deepseek",
        tags=["reasoning", "tools", "arabic"],
    ),
    "deepseek-v4-pro:free": FreeModel(
        id="deepseek-v4-pro:free",
        name="DeepSeek V4 Pro",
        category=ModelCategory.LLM,
        context=1_000_000,
        provider="deepseek",
        tags=["reasoning", "tools", "arabic"],
    ),
    "qwen3.5-397b-a17b:free": FreeModel(
        id="qwen3.5-397b-a17b:free",
        name="Qwen 3.5 397B",
        category=ModelCategory.LLM,
        context=262_144,
        provider="alibaba",
        tags=["reasoning", "tools", "arabic"],
    ),
    "glm-5.3:free": FreeModel(
        id="glm-5.3:free",
        name="GLM 5.3",
        category=ModelCategory.LLM,
        context=1_000_000,
        provider="zhipu",
        tags=["reasoning", "tools"],
    ),
    "glm-5.3-flash:free": FreeModel(
        id="glm-5.3-flash:free",
        name="GLM 5.3 Flash",
        category=ModelCategory.LLM,
        context=1_000_000,
        provider="zhipu",
        tags=["fast"],
    ),
    "gpt-5.5:free": FreeModel(
        id="gpt-5.5:free",
        name="GPT-5.5",
        category=ModelCategory.LLM,
        context=1_050_000,
        provider="openai",
        tags=["reasoning"],
    ),
    "nemotron-3-ultra-550b-a55b:free": FreeModel(
        id="nemotron-3-ultra-550b-a55b:free",
        name="Nemotron 3 Ultra 550B",
        category=ModelCategory.LLM,
        context=1_000_000,
        provider="nvidia",
        tags=["reasoning", "tools"],
    ),
    "step-3.7-flash:free": FreeModel(
        id="step-3.7-flash:free",
        name="Step 3.7 Flash",
        category=ModelCategory.LLM,
        context=256_000,
        provider="stepfun",
        tags=["fast", "reasoning"],
    ),
    "deepseek-chat:free": FreeModel(
        id="deepseek-chat:free",
        name="DeepSeek Chat",
        category=ModelCategory.LLM,
        context=1_000_000,
        provider="deepseek",
        tags=["chat"],
    ),
    "allam-2-7b:free": FreeModel(
        id="allam-2-7b:free",
        name="ALLaM 2 7B",
        category=ModelCategory.LLM,
        context=8_192,
        provider="saudi",
        tags=["arabic", "saudi"],
    ),
    # ── Image Generation ──
    "gpt-image-2:free": FreeModel(
        id="gpt-image-2:free",
        name="GPT Image 2",
        category=ModelCategory.IMAGE,
        context=128_000,
        provider="openai",
        tags=["4k", "text-rendering"],
    ),
    "cogview-4-250304:free": FreeModel(
        id="cogview-4-250304:free",
        name="CogView 4",
        category=ModelCategory.IMAGE,
        context=0,
        provider="zhipu",
        tags=["fast"],
    ),
    "agnes-image-2.0-flash:free": FreeModel(
        id="agnes-image-2.0-flash:free",
        name="Agnes Image 2.0 Flash",
        category=ModelCategory.IMAGE,
        context=0,
        provider="agnes",
        tags=["fast"],
    ),
    # ── Embeddings ──
    "bge-multilingual-gemma2:free": FreeModel(
        id="bge-multilingual-gemma2:free",
        name="BGE Multilingual Gemma2",
        category=ModelCategory.EMBEDDING,
        context=8_192,
        provider="bge",
        tags=["multilingual", "arabic"],
    ),
    "text-embedding-3-small:free": FreeModel(
        id="text-embedding-3-small:free",
        name="Text Embedding 3 Small",
        category=ModelCategory.EMBEDDING,
        context=8_192,
        provider="openai",
        tags=["fast"],
    ),
    "text-embedding-3-large:free": FreeModel(
        id="text-embedding-3-large:free",
        name="Text Embedding 3 Large",
        category=ModelCategory.EMBEDDING,
        context=8_192,
        provider="openai",
        tags=["quality"],
    ),
    # ── Audio (STT) ──
    "whisper-large-v3-turbo:free": FreeModel(
        id="whisper-large-v3-turbo:free",
        name="Whisper Large V3 Turbo",
        category=ModelCategory.AUDIO,
        context=0,
        provider="openai",
        tags=["stt", "multilingual"],
    ),
}


# ── Provider ────────────────────────────────────────────────────────────


class UnoRouterProvider(BaseProvider):
    """UnoRouter provider — 190+ free models via OpenAI-compatible API.

    Usage:
        provider = UnoRouterProvider(api_key="your-key")
        result = provider.complete(
            model="deepseek-v4-flash:free",
            messages=[{"role": "user", "content": "Write a joke in Arabic"}],
        )
        print(result)
    """

    name = "unorouter"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.unorouter.com/v1",
        rate_limit: float = 60.0,
    ) -> None:
        self._api_key = api_key or os.getenv("UNOROUTER_API_KEY", "")
        self._base_url = base_url.rstrip("/")
        self._rate_limiter = RateLimiter(min_interval=rate_limit)
        self._client: httpx.Client | None = None

    @property
    def _http(self) -> httpx.Client:
        if self._client is None or self._client.is_closed:
            self._client = httpx.Client(
                base_url=self._base_url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                timeout=60.0,
            )
        return self._client

    def health_check(self) -> ProviderHealth:
        if not self._api_key:
            return ProviderHealth(
                available=False,
                detail="UNOROUTER_API_KEY not set. Get one at https://unorouter.com/token",
            )
        try:
            r = self._http.get("/models")
            if r.status_code == 200:
                models = r.json().get("data", [])
                free = [m["id"] for m in models if m.get("id", "").endswith(":free")]
                return ProviderHealth(
                    available=True,
                    detail=f"Connected. {len(models)} total models, {len(free)} free.",
                )
            return ProviderHealth(available=False, detail=f"HTTP {r.status_code}")
        except Exception as e:
            return ProviderHealth(available=False, detail=str(e))

    def is_available(self) -> bool:
        return self.health_check().available

    def list_models(self, free_only: bool = True) -> list[dict]:
        """List available models from UnoRouter."""
        try:
            r = self._http.get("/models")
            if r.status_code != 200:
                return []
            models = r.json().get("data", [])
            if free_only:
                models = [m for m in models if m.get("id", "").endswith(":free")]
            return models
        except Exception:
            return []

    def get_free_models(self, category: ModelCategory | None = None) -> list[FreeModel]:
        """Get curated free models, optionally filtered by category."""
        models = list(FREE_MODEL_CATALOG.values())
        if category:
            models = [m for m in models if m.category == category]
        return models

    def complete(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs,
    ) -> str:
        """Send a chat completion request.

        Args:
            model: Model ID (e.g., "deepseek-v4-flash:free").
            messages: List of message dicts with "role" and "content".
            temperature: Sampling temperature.
            max_tokens: Max tokens to generate.

        Returns:
            Generated text content.
        """
        self._rate_limiter.wait_if_needed(model)

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs,
        }

        try:
            r = self._http.post("/chat/completions", json=payload)
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning(f"Rate limited on {model}, waiting 60s...")
                time.sleep(60)
                return self.complete(model, messages, temperature, max_tokens, **kwargs)
            raise
        except Exception as e:
            logger.error(f"UnoRouter error: {e}")
            raise

    def complete_json(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.3,
        **kwargs,
    ) -> dict:
        """Send a completion and parse JSON response."""
        response = self.complete(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
            **kwargs,
        )
        import json

        return json.loads(response)

    def generate_image(
        self,
        model: str,
        prompt: str,
        size: str = "1024x1024",
        **kwargs,
    ) -> str:
        """Generate an image via image model.

        Returns:
            Base64-encoded image or URL.
        """
        self._rate_limiter.wait_if_needed(model)

        payload = {
            "model": model,
            "prompt": prompt,
            "size": size,
            **kwargs,
        }

        r = self._http.post("/images/generations", json=payload)
        r.raise_for_status()
        data = r.json()
        return data["data"][0].get("url") or data["data"][0].get("b64_json", "")

    def transcribe(
        self,
        model: str,
        audio_path: str,
        **kwargs,
    ) -> str:
        """Transcribe audio via Whisper model."""
        self._rate_limiter.wait_if_needed(model)

        with open(audio_path, "rb") as f:
            files = {"file": (audio_path, f, "audio/wav")}
            data = {"model": model, **kwargs}
            r = self._http.post("/audio/transcriptions", files=files, data=data)
            r.raise_for_status()
            return r.json().get("text", "")

    def embed(
        self,
        model: str,
        text: str | list[str],
    ) -> list[list[float]]:
        """Get embeddings for text."""
        self._rate_limiter.wait_if_needed(model)

        input_text = [text] if isinstance(text, str) else text
        payload = {"model": model, "input": input_text}
        r = self._http.post("/embeddings", json=payload)
        r.raise_for_status()
        data = r.json()
        return [item["embedding"] for item in data["data"]]
