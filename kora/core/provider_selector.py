"""Provider selector — multi-dimension scoring for provider routing.

Inspired by OpenMontage's provider selection pattern: ranks providers across
7 dimensions (task fit, output quality, control, reliability, cost efficiency,
latency, continuity) to pick the best match for a given task.

Reference: docs/ADR-015-provider-selector-pattern.md
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class ProviderDimension(StrEnum):
    """Scoring dimensions for provider selection."""

    TASK_FIT = "task_fit"  # How well does this provider match the task?
    OUTPUT_QUALITY = "output_quality"  # Expected output quality
    CONTROL = "control"  # Level of control over parameters
    RELIABILITY = "reliability"  # Uptime and consistency
    COST = "cost"  # Cost efficiency (lower is better)
    LATENCY = "latency"  # Response time (lower is better)
    CONTINUITY = "continuity"  # How well does it integrate with pipeline?


@dataclass
class ProviderScore:
    """Score for a single provider across all dimensions."""

    provider_id: str
    provider_name: str
    scores: dict[ProviderDimension, float] = field(default_factory=dict)
    metadata: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Initialize missing dimensions to 0.5 (neutral)
        for dim in ProviderDimension:
            if dim not in self.scores:
                self.scores[dim] = 0.5

    @property
    def weighted_total(self) -> float:
        """Calculate weighted total score (0-10 scale)."""
        weights = {
            ProviderDimension.TASK_FIT: 0.25,
            ProviderDimension.OUTPUT_QUALITY: 0.25,
            ProviderDimension.CONTROL: 0.10,
            ProviderDimension.RELIABILITY: 0.15,
            ProviderDimension.COST: 0.10,
            ProviderDimension.LATENCY: 0.05,
            ProviderDimension.CONTINUITY: 0.10,
        }
        total = sum(self.scores.get(dim, 0.5) * weight for dim, weight in weights.items())
        return round(total * 10, 2)  # Scale to 0-10


@dataclass
class SelectionResult:
    """Result of provider selection."""

    task: str
    winners: list[ProviderScore] = field(default_factory=list)
    all_scores: list[ProviderScore] = field(default_factory=list)

    @property
    def best(self) -> ProviderScore | None:
        return self.winners[0] if self.winners else None

    @property
    def best_id(self) -> str:
        return self.best.provider_id if self.best else ""


class ProviderSelector:
    """Multi-dimension provider selector.

    Usage:
        selector = ProviderSelector()
        selector.register("edge-tts", ProviderScore(
            provider_id="edge-tts",
            provider_name="Edge TTS (Microsoft)",
            scores={
                ProviderDimension.TASK_FIT: 0.9,
                ProviderDimension.OUTPUT_QUALITY: 0.7,
                ProviderDimension.CONTROL: 0.5,
                ProviderDimension.RELIABILITY: 0.8,
                ProviderDimension.COST: 1.0,  # Free
                ProviderDimension.LATENCY: 0.6,
                ProviderDimension.CONTINUITY: 0.9,
            },
        ))
        result = selector.select("arabic_tts")
        print(result.best_id)  # → "edge-tts"
    """

    def __init__(self) -> None:
        self._providers: dict[str, ProviderScore] = {}
        self._task_providers: dict[str, list[str]] = {}

    def register(
        self,
        provider_id: str,
        score: ProviderScore,
        tasks: list[str] | None = None,
    ) -> None:
        """Register a provider with its scores.

        Args:
            provider_id: Unique identifier.
            score: Provider scores across dimensions.
            tasks: List of task types this provider handles.
        """
        self._providers[provider_id] = score
        if tasks:
            for task in tasks:
                if task not in self._task_providers:
                    self._task_providers[task] = []
                self._task_providers[task].append(provider_id)

    def select(
        self,
        task: str,
        available: list[str] | None = None,
        top_n: int = 1,
    ) -> SelectionResult:
        """Select the best provider for a task.

        Args:
            task: Task type (e.g., "arabic_tts", "image_gen", "video_gen").
            available: List of available provider IDs. None = all registered.
            top_n: Number of top providers to return.

        Returns:
            SelectionResult with ranked providers.
        """
        # Get candidates for this task
        task_provider_ids = self._task_providers.get(task, [])
        if available:
            task_provider_ids = [pid for pid in task_provider_ids if pid in available]

        # If no task-specific providers, use all available
        if not task_provider_ids:
            task_provider_ids = list(self._providers.keys())
            if available:
                task_provider_ids = [pid for pid in task_provider_ids if pid in available]

        # Score and rank
        scored = [self._providers[pid] for pid in task_provider_ids if pid in self._providers]
        scored.sort(key=lambda s: s.weighted_total, reverse=True)

        return SelectionResult(
            task=task,
            winners=scored[:top_n],
            all_scores=scored,
        )

    def get_provider(self, provider_id: str) -> ProviderScore | None:
        return self._providers.get(provider_id)

    def list_providers(self) -> list[str]:
        return list(self._providers.keys())

    def list_tasks(self) -> list[str]:
        return list(self._task_providers.keys())


def create_kora_selector() -> ProviderSelector:
    """Create a pre-configured selector with Kora Studio's providers."""
    selector = ProviderSelector()

    # TTS Providers
    selector.register(
        "edge-tts",
        ProviderScore(
            provider_id="edge-tts",
            provider_name="Edge TTS (Microsoft Cloud)",
            scores={
                ProviderDimension.TASK_FIT: 0.9,
                ProviderDimension.OUTPUT_QUALITY: 0.7,
                ProviderDimension.CONTROL: 0.5,
                ProviderDimension.RELIABILITY: 0.8,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.6,
                ProviderDimension.CONTINUITY: 0.9,
            },
            metadata={"type": "cloud", "languages": "100+", "cost": "free"},
        ),
        tasks=["tts", "arabic_tts", "edge_tts"],
    )

    selector.register(
        "namaa-tts",
        ProviderScore(
            provider_id="namaa-tts",
            provider_name="NAMAA Egyptian TTS (Chatterbox)",
            scores={
                ProviderDimension.TASK_FIT: 0.95,
                ProviderDimension.OUTPUT_QUALITY: 0.9,
                ProviderDimension.CONTROL: 0.8,
                ProviderDimension.RELIABILITY: 0.7,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.5,
                ProviderDimension.CONTINUITY: 0.85,
            },
            metadata={"type": "local", "languages": "Egyptian Arabic", "cost": "free"},
        ),
        tasks=["tts", "arabic_tts", "voice_clone"],
    )

    # Visual Providers
    selector.register(
        "comfyui-flux",
        ProviderScore(
            provider_id="comfyui-flux",
            provider_name="FLUX.1 dev FP8 (ComfyUI)",
            scores={
                ProviderDimension.TASK_FIT: 0.9,
                ProviderDimension.OUTPUT_QUALITY: 0.95,
                ProviderDimension.CONTROL: 0.9,
                ProviderDimension.RELIABILITY: 0.8,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.4,
                ProviderDimension.CONTINUITY: 0.9,
            },
            metadata={"type": "local", "vram": "13GB", "cost": "free"},
        ),
        tasks=["image_gen", "visual", "character_gen"],
    )

    # Video Providers
    selector.register(
        "comfyui-wan",
        ProviderScore(
            provider_id="comfyui-wan",
            provider_name="Wan 2.2 Ti2V 5B (ComfyUI)",
            scores={
                ProviderDimension.TASK_FIT: 0.85,
                ProviderDimension.OUTPUT_QUALITY: 0.85,
                ProviderDimension.CONTROL: 0.8,
                ProviderDimension.RELIABILITY: 0.75,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.3,
                ProviderDimension.CONTINUITY: 0.85,
            },
            metadata={"type": "local", "vram": "10GB", "cost": "free"},
        ),
        tasks=["video_gen", "motion", "animation"],
    )

    # LLM Providers
    selector.register(
        "ollama-qwen",
        ProviderScore(
            provider_id="ollama-qwen",
            provider_name="Ollama Qwen 3.5 9B",
            scores={
                ProviderDimension.TASK_FIT: 0.9,
                ProviderDimension.OUTPUT_QUALITY: 0.8,
                ProviderDimension.CONTROL: 0.7,
                ProviderDimension.RELIABILITY: 0.9,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.7,
                ProviderDimension.CONTINUITY: 0.95,
            },
            metadata={"type": "local", "vram": "6GB", "cost": "free"},
        ),
        tasks=["llm", "script_gen", "comedy_review"],
    )

    # STT Providers
    selector.register(
        "qwencleo-asr",
        ProviderScore(
            provider_id="qwencleo-asr",
            provider_name="QwenCleo ASR (Egyptian Arabic)",
            scores={
                ProviderDimension.TASK_FIT: 0.9,
                ProviderDimension.OUTPUT_QUALITY: 0.85,
                ProviderDimension.CONTROL: 0.7,
                ProviderDimension.RELIABILITY: 0.8,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.6,
                ProviderDimension.CONTINUITY: 0.9,
            },
            metadata={"type": "local", "vram": "4.7GB", "cost": "free"},
        ),
        tasks=["stt", "transcription", "asr"],
    )

    # UnoRouter (Cloud Free Fallback)
    selector.register(
        "unorouter-deepseek",
        ProviderScore(
            provider_id="unorouter-deepseek",
            provider_name="UnoRouter DeepSeek V4 Flash (Free)",
            scores={
                ProviderDimension.TASK_FIT: 0.8,
                ProviderDimension.OUTPUT_QUALITY: 0.75,
                ProviderDimension.CONTROL: 0.5,
                ProviderDimension.RELIABILITY: 0.6,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.7,
                ProviderDimension.CONTINUITY: 0.6,
            },
            metadata={"type": "cloud", "context": "1M", "cost": "free", "rate_limit": "1 req/min"},
        ),
        tasks=["llm", "script_gen", "comedy_review", "fallback"],
    )

    selector.register(
        "unorouter-whisper",
        ProviderScore(
            provider_id="unorouter-whisper",
            provider_name="UnoRouter Whisper V3 Turbo (Free)",
            scores={
                ProviderDimension.TASK_FIT: 0.8,
                ProviderDimension.OUTPUT_QUALITY: 0.8,
                ProviderDimension.CONTROL: 0.5,
                ProviderDimension.RELIABILITY: 0.6,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.6,
                ProviderDimension.CONTINUITY: 0.7,
            },
            metadata={"type": "cloud", "cost": "free", "rate_limit": "1 req/min"},
        ),
        tasks=["stt", "transcription", "asr", "fallback"],
    )

    selector.register(
        "unorouter-image",
        ProviderScore(
            provider_id="unorouter-image",
            provider_name="UnoRouter GPT Image 2 (Free)",
            scores={
                ProviderDimension.TASK_FIT: 0.7,
                ProviderDimension.OUTPUT_QUALITY: 0.8,
                ProviderDimension.CONTROL: 0.5,
                ProviderDimension.RELIABILITY: 0.6,
                ProviderDimension.COST: 1.0,
                ProviderDimension.LATENCY: 0.5,
                ProviderDimension.CONTINUITY: 0.6,
            },
            metadata={"type": "cloud", "cost": "free", "rate_limit": "1 req/min"},
        ),
        tasks=["image_gen", "visual", "character_gen", "fallback"],
    )

    return selector
