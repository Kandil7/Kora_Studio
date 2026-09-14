"""Provider validation — health checks and capability verification.

Reference: docs/14-model-management.md, docs/29-comfyui-lifecycle.md
"""

from __future__ import annotations

import time

import httpx

from kora.core.contracts import ProviderCapability, ProviderInfo, ProviderStatus


class ProviderValidator:
    """Validates provider health and capabilities."""

    def __init__(
        self, ollama_url: str = "http://127.0.0.1:11434", comfyui_url: str = "http://127.0.0.1:8188"
    ) -> None:
        self._ollama_url = ollama_url
        self._comfyui_url = comfyui_url

    def validate_ollama(self) -> ProviderInfo:
        """Validate Ollama provider."""
        start = time.time()
        try:
            r = httpx.get(f"{self._ollama_url}/api/tags", timeout=5.0)
            latency = (time.time() - start) * 1000

            if r.status_code == 200:
                data = r.json()
                models = [m["name"] for m in data.get("models", [])]
                return ProviderInfo(
                    name="ollama",
                    status=ProviderStatus.HEALTHY,
                    capabilities=[ProviderCapability.LLM],
                    models=models,
                    details=f"{len(models)} models available",
                    latency_ms=latency,
                )
            return ProviderInfo(
                name="ollama",
                status=ProviderStatus.UNHEALTHY,
                details=f"HTTP {r.status_code}",
                latency_ms=latency,
            )
        except httpx.ConnectError:
            return ProviderInfo(
                name="ollama",
                status=ProviderStatus.UNHEALTHY,
                details="Connection refused",
            )
        except Exception as e:
            return ProviderInfo(
                name="ollama",
                status=ProviderStatus.UNHEALTHY,
                details=str(e),
            )

    def validate_comfyui(self) -> ProviderInfo:
        """Validate ComfyUI provider."""
        start = time.time()
        try:
            r = httpx.get(f"{self._comfyui_url}/system_stats", timeout=5.0)
            latency = (time.time() - start) * 1000

            if r.status_code == 200:
                return ProviderInfo(
                    name="comfyui",
                    status=ProviderStatus.HEALTHY,
                    capabilities=[
                        ProviderCapability.IMAGE,
                        ProviderCapability.VIDEO,
                        ProviderCapability.WORKFLOW,
                    ],
                    details="Connected",
                    latency_ms=latency,
                )
            return ProviderInfo(
                name="comfyui",
                status=ProviderStatus.UNHEALTHY,
                details=f"HTTP {r.status_code}",
                latency_ms=latency,
            )
        except httpx.ConnectError:
            return ProviderInfo(
                name="comfyui",
                status=ProviderStatus.UNHEALTHY,
                details="Connection refused",
            )
        except Exception as e:
            return ProviderInfo(
                name="comfyui",
                status=ProviderStatus.UNHEALTHY,
                details=str(e),
            )

    def validate_edge_tts(self) -> ProviderInfo:
        """Validate edge-tts provider (always healthy if installed)."""
        try:
            import edge_tts  # noqa: F401

            return ProviderInfo(
                name="edge-tts",
                status=ProviderStatus.HEALTHY,
                capabilities=[ProviderCapability.TTS],
                models=["ar-EG-ShakirNeural", "ar-EG-SalmaNeural"],
                details="Available",
            )
        except ImportError:
            return ProviderInfo(
                name="edge-tts",
                status=ProviderStatus.UNHEALTHY,
                details="Not installed",
            )

    def validate_all(self) -> list[ProviderInfo]:
        """Validate all providers."""
        return [
            self.validate_ollama(),
            self.validate_comfyui(),
            self.validate_edge_tts(),
        ]

    def summary(self) -> dict:
        """Get validation summary."""
        providers = self.validate_all()
        healthy = sum(1 for p in providers if p.status == ProviderStatus.HEALTHY)
        return {
            "total": len(providers),
            "healthy": healthy,
            "unhealthy": len(providers) - healthy,
            "providers": [p.model_dump() for p in providers],
        }
