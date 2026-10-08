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


# ── Shot models (fundamental production unit) ──────────────────────────────


class ShotType(StrEnum):
    """Camera shot types for production."""

    ESTABLISHING = "establishing"
    WIDE = "wide"
    MEDIUM = "medium"
    MEDIUM_CLOSE_UP = "medium_close_up"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"
    TWO_SHOT = "two_shot"
    OVER_SHOULDER = "over_shoulder"
    REACTION = "reaction"
    CUTAWAY = "cutaway"
    INSERT = "insert"


class VisualMethod(StrEnum):
    """How a shot is produced visually."""

    STILL_PLUS_CAMERA = "still_motion"
    WAN_I2V = "wan_i2v"
    LIP_SYNC = "lip_sync"
    OVERLAY = "overlay"
    TRANSITION = "transition"


class ShotStatus(StrEnum):
    """Shot production lifecycle status."""

    PLANNED = "planned"
    KEYFRAME_READY = "keyframe_ready"
    GENERATED = "generated"
    APPROVED = "approved"
    EDITED = "edited"
    FINAL = "final"
    REJECTED = "rejected"


class Shot(BaseModel):
    """A single shot within a scene — the fundamental production unit.

    Each shot maps to one visual asset (still, video clip, or lip-sync clip)
    and has all the metadata needed for ComfyUI generation and QC.
    """

    id: str
    beat: str = ""  # narrative beat this shot serves
    duration_seconds: float = 3.0
    shot_type: ShotType = ShotType.MEDIUM
    visual_method: VisualMethod = VisualMethod.STILL_PLUS_CAMERA
    location: str = ""
    characters: list[str] = Field(default_factory=list)
    expression: dict[str, str] = Field(default_factory=dict)  # {"hamza": "angry"}
    description: str = ""
    camera: str = "static"  # "slow push in", "fast punch-in", "static", "zoom in"
    dialogue: dict[str, str] | None = None  # {"speaker": "hamza", "text": "...", "line_id": "..."}
    audio_file: str | None = None
    asset_refs: list[str] = Field(default_factory=list)
    workflow: str = "scene_still_v1"
    subtitle_safe_area: str = "bottom_22_percent"
    canon_note: str = ""
    status: ShotStatus = ShotStatus.PLANNED
    seed: int | None = None  # locked seed for reproducibility


class SceneScript(BaseModel):
    """A single scene within an episode script."""

    id: str
    dialogue: str = ""
    action: str = ""
    visual_notes: str = ""
    duration_estimate: float = 0.0
    characters: list[str] = Field(default_factory=list)
    shots: list[Shot] = Field(default_factory=list)  # production shot list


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
    """Comedy review result for a script — 9 criteria per Plan Section 10.1."""

    comedy_score: float = Field(0.0, ge=0.0, le=10.0)
    relatability_score: float = Field(0.0, ge=0.0, le=10.0)
    hook_effectiveness: float = Field(0.0, ge=0.0, le=10.0)
    character_voice_differentiation: float = Field(0.0, ge=0.0, le=10.0)
    comedy_density: float = Field(0.0, ge=0.0, le=10.0)
    clarity_for_first_time_viewer: float = Field(0.0, ge=0.0, le=10.0)
    canon_consistency: float = Field(0.0, ge=0.0, le=10.0)
    originality: float = Field(0.0, ge=0.0, le=10.0)
    cultural_safety: float = Field(0.0, ge=0.0, le=10.0)
    production_feasibility: float = Field(0.0, ge=0.0, le=10.0)
    ending_hook: float = Field(0.0, ge=0.0, le=10.0)
    pacing_notes: str = ""
    brand_fit: bool = True
    approved: bool = False
    reviewer_notes: str = ""
    lines_to_cut: list[str] = Field(default_factory=list)
    stronger_opening: str = ""
    stronger_punchline: str = ""
    total_score: float = Field(0.0, ge=0.0, le=110.0)

    @property
    def computed_total(self) -> float:
        return (
            self.hook_effectiveness
            + self.character_voice_differentiation
            + self.comedy_density
            + self.clarity_for_first_time_viewer
            + self.canon_consistency
            + self.originality
            + self.cultural_safety
            + self.production_feasibility
            + self.ending_hook
        )

    @property
    def score_table(self) -> dict[str, float]:
        return {
            "comedy": self.comedy_score,
            "relatability": self.relatability_score,
            "hook": self.hook_effectiveness,
            "character_voice": self.character_voice_differentiation,
            "comedy_density": self.comedy_density,
            "clarity": self.clarity_for_first_time_viewer,
            "canon": self.canon_consistency,
            "originality": self.originality,
            "cultural_safety": self.cultural_safety,
            "production": self.production_feasibility,
            "ending_hook": self.ending_hook,
        }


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

        prompt = f"""You are a comedy script writer for عالم الكورة (ALAM EL KORA).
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
        """Review script via Ollama — 9 criteria per Plan Section 10.1."""
        from kora.core.errors import classify_exception

        if not self._provider.is_available():
            return ScriptReview(approved=False, reviewer_notes="Ollama not available")

        prompt = f"""You are the ALAM EL KORA script quality controller.

SCRIPT
{script.full_text}

Evaluate each criterion 1-5:
1. Hook within first 5 seconds
2. Character voice differentiation
3. Comedy density (joke/reversal every 10-15 seconds)
4. Clarity for a first-time viewer
5. Canon consistency (original clubs/characters only)
6. Originality
7. Cultural safety (no abuse, slurs, religious mockery, political references)
8. Production feasibility (max locations, character count)
9. Ending hook for next episode

Return JSON:
- hook_within_5s: float (1-5)
- character_voice_differentiation: float (1-5)
- comedy_density: float (1-5)
- clarity_for_first_time_viewer: float (1-5)
- canon_consistency: float (1-5)
- originality: float (1-5)
- cultural_safety: float (1-5)
- production_feasibility: float (1-5)
- ending_hook: float (1-5)
- lines_to_cut: array of strings (exact lines to cut or rewrite)
- stronger_opening: string (one stronger opening option)
- stronger_punchline: string (one stronger punchline option)
- pacing_notes: string
- approved: boolean (total >= 30 out of 45)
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
        """Revise script based on 9-criteria review feedback."""

        if not self._provider.is_available():
            return script

        score_table = review.score_table
        weak_areas = [k for k, v in score_table.items() if v < 3.0]
        weak_str = ", ".join(weak_areas) if weak_areas else "none identified"

        prompt = f"""Revise this Arabic comedy script based on review feedback.

## Original Script
{script.full_text}

## Review Scores (out of 5 each)
{chr(10).join(f"- {k}: {v}" for k, v in score_table.items())}

## Weak Areas (score < 3)
{weak_str}

## Lines to Cut/Rewrite
{chr(10).join(f"- {line}" for line in review.lines_to_cut) if review.lines_to_cut else "- None"}

## Stronger Opening Suggestion
{review.stronger_opening or "None provided"}

## Stronger Punchline Suggestion
{review.stronger_punchline or "None provided"}

## Instructions
1. Improve weak areas while keeping strong ones intact.
2. Keep Egyptian Arabic, understandable across MENA.
3. Maintain character voice differentiation.
4. Every speaking character has a distinct voice.
5. Deliver a joke, reversal, or visual reaction every 10-15 seconds.
6. Do not use real club names, real player names, or fabricated real-world claims.
7. Do not use abuse, slurs, humiliation, religious mockery, or political references.
8. Mark overlays as [OVERLAY: ...] for the editor.
9. Keep scene count production-realistic.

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
        """Parse LLM review response into ScriptReview — 9 criteria."""
        import json
        import re

        json_match = re.search(r"\{[\s\S]*\}", text)
        if not json_match:
            return ScriptReview(approved=False, reviewer_notes=text)

        try:
            data = json.loads(json_match.group())
            score_keys = (
                "hook_within_5s",
                "hook_effectiveness",
                "character_voice_differentiation",
                "comedy_density",
                "clarity_for_first_time_viewer",
                "canon_consistency",
                "originality",
                "cultural_safety",
                "production_feasibility",
                "ending_hook",
                "comedy_score",
                "relatability_score",
            )
            has_scores = any(key in data for key in score_keys)
            hook = data.get("hook_within_5s", data.get("hook_effectiveness", 5.0))
            voice = data.get("character_voice_differentiation", 5.0)
            density = data.get("comedy_density", 5.0)
            clarity = data.get("clarity_for_first_time_viewer", 5.0)
            canon = data.get("canon_consistency", 5.0)
            originality = data.get("originality", 5.0)
            cultural = data.get("cultural_safety", 5.0)
            production = data.get("production_feasibility", 5.0)
            ending = data.get("ending_hook", 5.0)
            total = (
                hook
                + voice
                + density
                + clarity
                + canon
                + originality
                + cultural
                + production
                + ending
            )

            return ScriptReview(
                comedy_score=data.get("comedy_score", total / 9.0),
                relatability_score=data.get("relatability_score", total / 9.0),
                hook_effectiveness=hook,
                character_voice_differentiation=voice,
                comedy_density=density,
                clarity_for_first_time_viewer=clarity,
                canon_consistency=canon,
                originality=originality,
                cultural_safety=cultural,
                production_feasibility=production,
                ending_hook=ending,
                pacing_notes=data.get("pacing_notes", ""),
                approved=data.get("approved", has_scores and total >= 30),
                reviewer_notes=data.get("reviewer_notes", ""),
                lines_to_cut=data.get("lines_to_cut", []),
                stronger_opening=data.get("stronger_opening", ""),
                stronger_punchline=data.get("stronger_punchline", ""),
                total_score=total,
            )
        except json.JSONDecodeError:
            return ScriptReview(approved=False, reviewer_notes=text)
