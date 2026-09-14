"""Script engine — LLM-based script generation and comedy review.

Reference: docs/09-runtime-flows.md, docs/08-domain-model.md
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum

from pydantic import BaseModel, Field


class ScriptStatus(StrEnum):
    """Script lifecycle status."""

    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    REJECTED = "rejected"


class SceneScript(BaseModel):
    """A single scene within an episode script."""

    id: str
    dialogue: str = ""
    action: str = ""
    visual_notes: str = ""
    duration_estimate: float = 0.0
    characters: list[str] = Field(default_factory=list)


class EpisodeScript(BaseModel):
    """Complete episode script with scenes, hook, punchline, and approval state."""

    episode_id: str
    version: int = 1
    scenes: list[SceneScript] = Field(default_factory=list)
    hook: str = ""
    punchline: str = ""
    afterbeat: str = ""
    status: ScriptStatus = ScriptStatus.DRAFT
    review_notes: str = ""

    @property
    def full_text(self) -> str:
        """Concatenate all scene dialogue into a single text block."""
        parts = []
        if self.hook:
            parts.append(f"[Hook] {self.hook}")
        for scene in self.scenes:
            if scene.dialogue:
                parts.append(scene.dialogue)
        if self.punchline:
            parts.append(f"[Punchline] {self.punchline}")
        if self.afterbeat:
            parts.append(f"[Afterbeat] {self.afterbeat}")
        return "\n".join(parts)

    @property
    def total_duration(self) -> float:
        """Sum of all scene duration estimates."""
        return sum(s.duration_estimate for s in self.scenes)


class ScriptReview(BaseModel):
    """Comedy review result for a script."""

    comedy_score: float = Field(0.0, ge=0.0, le=10.0)
    relatability_score: float = Field(0.0, ge=0.0, le=10.0)
    hook_effectiveness: float = Field(0.0, ge=0.0, le=10.0)
    pacing_notes: str = ""
    brand_fit: bool = True
    approved: bool = False
    reviewer_notes: str = ""


class BaseScriptEngine(ABC):
    """Abstract base for script generation backends."""

    @abstractmethod
    def generate_from_brief(
        self, brief_text: str, character_bibles: dict[str, str]
    ) -> EpisodeScript:
        """Generate an episode script from a production brief."""

    @abstractmethod
    def review_script(self, script: EpisodeScript) -> ScriptReview:
        """Run comedy review on a script."""

    @abstractmethod
    def revise_script(self, script: EpisodeScript, review: ScriptReview) -> EpisodeScript:
        """Revise a script based on review feedback."""


class OllamaScriptEngine(BaseScriptEngine):
    """Script engine backed by Ollama LLM."""

    def __init__(self, model: str = "qwen2.5-coder:7b") -> None:
        self._model = model

    def generate_from_brief(
        self, brief_text: str, character_bibles: dict[str, str]
    ) -> EpisodeScript:
        """Generate script via Ollama. Returns placeholder until Ollama is wired."""
        # TODO: Wire to Ollama provider for actual generation
        return EpisodeScript(
            episode_id="placeholder",
            scenes=[SceneScript(id="scene01", dialogue="[TODO: generate]")],
        )

    def review_script(self, script: EpisodeScript) -> ScriptReview:
        """Review script via Ollama. Returns placeholder."""
        # TODO: Wire to Ollama for comedy review
        return ScriptReview(approved=False, reviewer_notes="Review not yet wired")

    def revise_script(self, script: EpisodeScript, review: ScriptReview) -> EpisodeScript:
        """Revise script based on review. Returns placeholder."""
        # TODO: Wire to Ollama for revision
        return script
