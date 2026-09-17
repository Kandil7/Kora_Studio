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

    def __init__(self, model: str | None = None) -> None:
        if model is None:
            from kora.core.installer import KoraConfig

            model = KoraConfig.load().default_model
        self._model = model
        from kora.providers.ollama import OllamaProvider

        self._provider = OllamaProvider()
        self._engine_name = "script"

    def generate_from_brief(
        self, brief_text: str, character_bibles: dict[str, str]
    ) -> EpisodeScript:
        """Generate script via Ollama."""
        from kora.core.errors import ErrorCode, KoraError, classify_exception

        if not self._provider.is_available():
            return EpisodeScript(
                episode_id="error",
                scenes=[SceneScript(id="scene01", dialogue="[Ollama not available]")],
                review_notes=KoraError(
                    code=ErrorCode.PROVIDER_UNAVAILABLE,
                    message="Ollama not available",
                    engine=self._engine_name,
                ).message,
            )

        bibles_text = ""
        if character_bibles:
            for name, bible in character_bibles.items():
                bibles_text += f"\n\n### {name}\n{bible}"

        prompt = f"""You are a comedy script writer for Kora Studio.
Generate an Arabic comedy script.

## Brief
{brief_text}

## Character Bibles
{bibles_text}

## Instructions
Generate a JSON episode script with these fields:
- episode_id: string (use the brief topic)
- hook: string (opening line in Arabic)
- punchline: string (main joke in Arabic)
- afterbeat: string (closing line in Arabic)
- scenes: array of objects with:
  - id: string
  - dialogue: string (in Arabic)
  - action: string
  - duration_estimate: number (seconds)
  - characters: array of strings

Write in Egyptian Arabic (colloquial). Make it funny and relatable.
Return ONLY valid JSON, no markdown."""

        try:
            success, response_text = self._provider.generate(
                model=self._model,
                prompt=prompt,
                timeout=120.0,
            )
            if success:
                return self._parse_script(response_text, "golden-episode")
            else:
                return EpisodeScript(
                    episode_id="error",
                    scenes=[
                        SceneScript(id="scene01", dialogue=f"[Generation failed: {response_text}]")
                    ],
                )
        except Exception as e:
            error = classify_exception(e, self._engine_name)
            return EpisodeScript(
                episode_id="error",
                scenes=[SceneScript(id="scene01", dialogue=f"[{error.code.value}]")],
                review_notes=error.message,
            )

    def review_script(self, script: EpisodeScript) -> ScriptReview:
        """Review script via Ollama."""
        from kora.core.errors import classify_exception

        if not self._provider.is_available():
            return ScriptReview(approved=False, reviewer_notes="Ollama not available")

        prompt = f"""Review this Arabic comedy script for Kora Studio.

## Script
{script.full_text}

## Review Criteria (1-10)
1. Comedy: Is it funny? Cultural relevance?
2. Relatability: Will the target audience connect?
3. Hook: Does the opening grab attention?
4. Pacing: Are the scenes well-timed?

Return JSON:
- comedy_score: float
- relatability_score: float
- hook_effectiveness: float
- pacing_notes: string
- approved: boolean (score >= 7.0)
- reviewer_notes: string

Return ONLY valid JSON."""

        try:
            success, response_text = self._provider.generate(
                model=self._model,
                prompt=prompt,
                timeout=30.0,
            )
            if success:
                return self._parse_review(response_text)
        except Exception as e:
            error = classify_exception(e, self._engine_name)
            return ScriptReview(approved=False, reviewer_notes=error.message)

        return ScriptReview(approved=False, reviewer_notes="Review generation failed")

    def revise_script(self, script: EpisodeScript, review: ScriptReview) -> EpisodeScript:
        """Revise script based on review feedback."""

        if not self._provider.is_available():
            return script

        prompt = f"""Revise this Arabic comedy script based on review feedback.

## Original Script
{script.full_text}

## Review Feedback
- Comedy Score: {review.comedy_score}/10
- Notes: {review.reviewer_notes}
- Pacing: {review.pacing_notes}

## Instructions
Improve the script addressing the feedback. Keep it in Egyptian Arabic.
Return ONLY the revised script as JSON (same format as original)."""

        try:
            success, response_text = self._provider.generate(
                model=self._model,
                prompt=prompt,
                timeout=60.0,
            )
            if success:
                return self._parse_script(response_text, script.episode_id)
        except Exception as e:
            import logging

            logging.getLogger(__name__).warning("Script revision failed: %s", e)

        return script

    def _parse_script(self, text: str, episode_id: str) -> EpisodeScript:
        """Parse LLM response into EpisodeScript."""
        import json
        import re

        json_match = re.search(r"\{[\s\S]*\}", text)
        if not json_match:
            return EpisodeScript(
                episode_id=episode_id,
                scenes=[SceneScript(id="scene01", dialogue=text)],
            )

        try:
            data = json.loads(json_match.group())
            scenes = []
            for s in data.get("scenes", []):
                scenes.append(
                    SceneScript(
                        id=s.get("id", f"scene{len(scenes) + 1:02d}"),
                        dialogue=s.get("dialogue", ""),
                        action=s.get("action", ""),
                        duration_estimate=s.get("duration_estimate", 5.0),
                        characters=s.get("characters", []),
                    )
                )
            return EpisodeScript(
                episode_id=data.get("episode_id", episode_id),
                hook=data.get("hook", ""),
                punchline=data.get("punchline", ""),
                afterbeat=data.get("afterbeat", ""),
                scenes=scenes,
                status=ScriptStatus.DRAFT,
            )
        except json.JSONDecodeError:
            return EpisodeScript(
                episode_id=episode_id,
                scenes=[SceneScript(id="scene01", dialogue=text)],
            )

    def _parse_review(self, text: str) -> ScriptReview:
        """Parse LLM review response into ScriptReview."""
        import json
        import re

        json_match = re.search(r"\{[\s\S]*\}", text)
        if not json_match:
            return ScriptReview(approved=False, reviewer_notes=text)

        try:
            data = json.loads(json_match.group())
            return ScriptReview(
                comedy_score=data.get("comedy_score", 5.0),
                relatability_score=data.get("relatability_score", 5.0),
                hook_effectiveness=data.get("hook_effectiveness", 5.0),
                pacing_notes=data.get("pacing_notes", ""),
                approved=data.get("approved", False),
                reviewer_notes=data.get("reviewer_notes", ""),
            )
        except json.JSONDecodeError:
            return ScriptReview(approved=False, reviewer_notes=text)
