"""Base provider abstraction — all AI backends implement this interface.

Reference: docs/07-system-architecture.md, ADR-002-provider-abstractions.md
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ProviderHealth:
    """Result of a provider health check."""

    available: bool
    detail: str = ""
    models: list[str] = field(default_factory=list)
    latency_ms: float = 0.0


class BaseProvider(ABC):
    """Abstract base for all AI providers (Ollama, ComfyUI, TTS, STT)."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for logging and display."""

    @abstractmethod
    def health_check(self) -> ProviderHealth:
        """Check if the provider is reachable and operational."""

    @abstractmethod
    def is_available(self) -> bool:
        """Quick check: can we reach this provider right now?"""

    def list_models(self) -> list[str]:
        """List available models/endpoints. Override if supported."""
        return []
