"""Episode aggregate — the primary production unit.

Reference: docs/08-domain-model.md, docs/11-episode-state-machine.md
"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from kora.core.state_machine import EpisodeState


class Idea(BaseModel):
    """Content idea with scoring."""

    title: str
    premise: str = ""
    pillar: str = ""  # Kora x Egypt, Football What If?, etc.
    hook: str = ""
    novelty_score: float = Field(0.0, ge=0.0, le=10.0)
    comedy_score: float = Field(0.0, ge=0.0, le=10.0)
    relatability_score: float = Field(0.0, ge=0.0, le=10.0)
    shareability_score: float = Field(0.0, ge=0.0, le=10.0)
    production_cost_score: float = Field(0.0, ge=0.0, le=10.0)


class Brief(BaseModel):
    """Production brief for an episode."""

    audience: str = "Egyptian football fans"
    premise: str = ""
    tone: str = "Egyptian, fast, playful, self-aware"
    duration_target: str = "60s"
    characters: list[str] = Field(default_factory=lambda: ["kory"])
    locations: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    required_beats: list[str] = Field(default_factory=list)


class SceneRef(BaseModel):
    """Reference to a scene within an episode script."""

    id: str
    duration: float = 0.0
    characters: list[str] = Field(default_factory=list)
    dialogue: str = ""
    visual_requirements: str = ""
    audio_requirements: str = ""
    status: str = "pending"


class ArtifactRef(BaseModel):
    """Reference to a production artifact (asset ID + metadata)."""

    artifact_id: str
    type: str
    path: str = ""
    checksum: str = ""


class Episode(BaseModel):
    """Primary production aggregate — tracks an episode through the full pipeline.

    State machine: DRAFT -> IDEA_APPROVED -> SCRIPTING -> SCRIPT_APPROVED
    -> AUDIO_READY -> VISUALS_READY -> RENDERING -> QC -> READY_TO_PUBLISH
    -> PRIVATE_UPLOADED -> PUBLISHED -> ANALYTICS
    """

    id: str
    title: str = ""
    state: EpisodeState = EpisodeState.DRAFT

    # Content
    idea: Idea | None = None
    brief: Brief | None = None
    scenes: list[SceneRef] = Field(default_factory=list)

    # Assets and artifacts
    artifact_refs: list[ArtifactRef] = Field(default_factory=list)

    # References
    character_ids: list[str] = Field(default_factory=lambda: ["kory"])

    # Metadata
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    version: int = 1
    notes: str = ""

    def transition_to(self, new_state: EpisodeState) -> None:
        """Transition to a new state (validates via state machine)."""
        from kora.core.state_machine import validate_transition

        validate_transition(self.state, new_state)
        self.state = new_state
        self.updated_at = datetime.now(UTC).isoformat()
        self.version += 1

    def add_artifact(self, artifact: ArtifactRef) -> None:
        """Register an artifact with this episode."""
        self.artifact_refs.append(artifact)
        self.updated_at = datetime.now(UTC).isoformat()

    def add_scene(self, scene: SceneRef) -> None:
        """Add a scene to this episode."""
        self.scenes.append(scene)
        self.updated_at = datetime.now(UTC).isoformat()
