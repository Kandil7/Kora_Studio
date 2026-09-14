"""Ollama provider — local LLM inference backend.

Reference: docs/07-system-architecture.md, docs/29-comfyui-lifecycle.md
"""

from __future__ import annotations

import time

import httpx

from kora.providers.base import BaseProvider, ProviderHealth


class OllamaProvider(BaseProvider):
    """Ollama local LLM provider."""

    def __init__(self, base_url: str = "http://localhost:11434", timeout: float = 5.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    @property
    def name(self) -> str:
        return "Ollama"

    def health_check(self) -> ProviderHealth:
        """Check Ollama availability and list models."""
        start = time.monotonic()
        try:
            resp = httpx.get(f"{self._base_url}/api/tags", timeout=self._timeout)
            latency = (time.monotonic() - start) * 1000

            if resp.status_code == 200:
                data = resp.json()
                models = data.get("models", [])
                names = [m.get("name", "unknown") for m in models]
                return ProviderHealth(
                    available=True,
                    detail=f"{len(names)} models",
                    models=names,
                    latency_ms=latency,
                )
            return ProviderHealth(available=False, detail=f"HTTP {resp.status_code}")
        except httpx.ConnectError:
            return ProviderHealth(available=False, detail="Connection refused")
        except httpx.TimeoutException:
            return ProviderHealth(available=False, detail="Timed out")
        except Exception as e:
            return ProviderHealth(available=False, detail=str(e))

    def is_available(self) -> bool:
        return self.health_check().available

    def list_models(self) -> list[str]:
        return self.health_check().models

    def generate(self, model: str, prompt: str, timeout: float = 120.0) -> tuple[bool, str]:
        """Generate text using a model. Returns (success, response_text)."""
        try:
            resp = httpx.post(
                f"{self._base_url}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
                timeout=timeout,
            )
            if resp.status_code == 200:
                data = resp.json()
                return True, data.get("response", "")
            return False, f"HTTP {resp.status_code}"
        except httpx.TimeoutException:
            return False, "Request timed out"
        except httpx.ConnectError:
            return False, "Connection refused"
        except Exception as e:
            return False, str(e)

    def test_inference(
        self, model: str, prompt: str = "Say hello in one word."
    ) -> tuple[bool, str]:
        """Test a specific model with a simple prompt. Returns (success, response_text)."""
        return self.generate(model, prompt, timeout=30.0)
