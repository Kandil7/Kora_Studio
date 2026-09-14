"""ComfyUI provider — image/video generation backend.

Reference: docs/29-comfyui-lifecycle.md, ADR-008-kora-studio-as-orchestrator.md
"""

from __future__ import annotations

import time

import httpx

from kora.providers.base import BaseProvider, ProviderHealth


class ComfyUIProvider(BaseProvider):
    """ComfyUI image/video generation provider."""

    def __init__(self, base_url: str = "http://localhost:8188", timeout: float = 5.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    @property
    def name(self) -> str:
        return "ComfyUI"

    def health_check(self) -> ProviderHealth:
        """Check ComfyUI availability and system stats."""
        start = time.monotonic()
        try:
            resp = httpx.get(f"{self._base_url}/system_stats", timeout=self._timeout)
            latency = (time.monotonic() - start) * 1000

            if resp.status_code == 200:
                data = resp.json()
                system = data.get("system", {})
                vram = system.get("vram_total", 0)
                detail = f"Connected (VRAM: {vram / (1024**3):.1f} GB)" if vram else "Connected"
                return ProviderHealth(available=True, detail=detail, latency_ms=latency)
            return ProviderHealth(available=False, detail=f"HTTP {resp.status_code}")
        except httpx.ConnectError:
            return ProviderHealth(available=False, detail="Connection refused")
        except httpx.TimeoutException:
            return ProviderHealth(available=False, detail="Timed out")
        except Exception as e:
            return ProviderHealth(available=False, detail=str(e))

    def is_available(self) -> bool:
        return self.health_check().available

    def list_workflows(self) -> list[str]:
        """List available node types from ComfyUI object_info."""
        try:
            resp = httpx.get(f"{self._base_url}/object_info", timeout=self._timeout)
            if resp.status_code == 200:
                data = resp.json()
                return sorted(data.keys())
        except Exception:
            pass
        return []
