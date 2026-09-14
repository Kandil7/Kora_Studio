"""Provider health checks — Ollama, ComfyUI, and provider abstractions.

Reference: docs/07-system-architecture.md, docs/29-comfyui-lifecycle.md
"""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx


@dataclass
class ProviderStatus:
    """Health status of a provider."""

    name: str
    available: bool = False
    detail: str = ""
    models: list[str] = field(default_factory=list)
    endpoint: str = ""


def check_ollama(base_url: str = "http://localhost:11434", timeout: float = 3.0) -> ProviderStatus:
    """Check Ollama availability and list models."""
    status = ProviderStatus(name="Ollama", endpoint=base_url)
    try:
        resp = httpx.get(f"{base_url}/api/tags", timeout=timeout)
        if resp.status_code == 200:
            data = resp.json()
            models = data.get("models", [])
            status.available = True
            status.models = [m.get("name", "unknown") for m in models]
            status.detail = f"{len(status.models)} models available"
        else:
            status.detail = f"HTTP {resp.status_code}"
    except httpx.ConnectError:
        status.detail = "Connection refused"
    except httpx.TimeoutException:
        status.detail = "Connection timed out"
    except Exception as e:
        status.detail = f"Error: {e}"
    return status


def check_comfyui(base_url: str = "http://localhost:8188", timeout: float = 3.0) -> ProviderStatus:
    """Check ComfyUI availability."""
    status = ProviderStatus(name="ComfyUI", endpoint=base_url)
    try:
        resp = httpx.get(f"{base_url}/system_stats", timeout=timeout)
        if resp.status_code == 200:
            status.available = True
            data = resp.json()
            system = data.get("system", {})
            vram = system.get("vram_total", 0)
            status.detail = (
                f"Connected (VRAM reported: {vram / (1024**3):.1f} GB)" if vram else "Connected"
            )
        else:
            status.detail = f"HTTP {resp.status_code}"
    except httpx.ConnectError:
        status.detail = "Connection refused"
    except httpx.TimeoutException:
        status.detail = "Connection timed out"
    except Exception as e:
        status.detail = f"Error: {e}"
    return status


def check_comfyui_workflows(
    base_url: str = "http://localhost:8188", timeout: float = 5.0
) -> ProviderStatus:
    """Discover available ComfyUI workflows."""
    status = ProviderStatus(name="ComfyUI Workflows", endpoint=base_url)
    try:
        resp = httpx.get(f"{base_url}/object_info", timeout=timeout)
        if resp.status_code == 200:
            data = resp.json()
            node_types = list(data.keys())
            status.available = True
            status.models = node_types[:20]  # cap for display
            status.detail = f"{len(node_types)} node types available"
        else:
            status.detail = f"HTTP {resp.status_code}"
    except httpx.ConnectError:
        status.detail = "Connection refused"
    except httpx.TimeoutException:
        status.detail = "Connection timed out"
    except Exception as e:
        status.detail = f"Error: {e}"
    return status
