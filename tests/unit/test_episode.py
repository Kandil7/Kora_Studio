"""Tests for Episode aggregate model.

Reference: docs/08-domain-model.md, docs/11-episode-state-machine.md
"""

from __future__ import annotations

import pytest

from kora.core.episode import ArtifactRef, Brief, Episode, Idea, SceneRef
from kora.core.state_machine import EpisodeState, InvalidTransitionError


class TestIdea:
    """Idea model."""

    def test_minimal(self) -> None:
        idea = Idea(title="Test Episode")
        assert idea.title == "Test Episode"
        assert idea.comedy_score == 0.0

    def test_with_scores(self) -> None:
        idea = Idea(
            title="Football What If",
            premise="What if Kory...",
            pillar="Football What If?",
            comedy_score=8.5,
            novelty_score=7.0,
        )
        assert idea.pillar == "Football What If?"
        assert idea.comedy_score == 8.5


class TestBrief:
    """Brief model."""

    def test_defaults(self) -> None:
        brief = Brief()
        assert brief.audience == "Egyptian football fans"
        assert "kory" in brief.characters

    def test_custom(self) -> None:
        brief = Brief(
            duration_target="30s",
            characters=["kory", "abu_dahka"],
            required_beats=["hook", "setup", "punchline"],
        )
        assert brief.duration_target == "30s"
        assert len(brief.characters) == 2


class TestEpisode:
    """Episode aggregate model."""

    def test_create(self) -> None:
        ep = Episode(id="ep01", title="Test Episode")
        assert ep.id == "ep01"
        assert ep.state == EpisodeState.DRAFT
        assert ep.version == 1

    def test_transition(self) -> None:
        ep = Episode(id="ep01")
        ep.transition_to(EpisodeState.IDEA_APPROVED)
        assert ep.state == EpisodeState.IDEA_APPROVED
        assert ep.version == 2

    def test_full_happy_path(self) -> None:
        ep = Episode(id="ep01")
        states = [
            EpisodeState.IDEA_APPROVED,
            EpisodeState.SCRIPTING,
            EpisodeState.SCRIPT_APPROVED,
            EpisodeState.AUDIO_READY,
            EpisodeState.VISUALS_READY,
            EpisodeState.RENDERING,
            EpisodeState.QC,
            EpisodeState.READY_TO_PUBLISH,
            EpisodeState.PRIVATE_UPLOADED,
            EpisodeState.PUBLISHED,
            EpisodeState.ANALYTICS,
        ]
        for s in states:
            ep.transition_to(s)
        assert ep.state == EpisodeState.ANALYTICS
        assert ep.version == 12

    def test_invalid_transition(self) -> None:
        ep = Episode(id="ep01")
        with pytest.raises(InvalidTransitionError):
            ep.transition_to(EpisodeState.RENDERING)  # skip steps

    def test_add_artifact(self) -> None:
        ep = Episode(id="ep01")
        artifact = ArtifactRef(artifact_id="art01", type="image", path="/tmp/img.png")
        ep.add_artifact(artifact)
        assert len(ep.artifact_refs) == 1
        assert ep.artifact_refs[0].artifact_id == "art01"

    def test_add_scene(self) -> None:
        ep = Episode(id="ep01")
        scene = SceneRef(id="scene01", duration=10.0, characters=["kory"])
        ep.add_scene(scene)
        assert len(ep.scenes) == 1
        assert ep.scenes[0].duration == 10.0

    def test_with_idea_and_brief(self) -> None:
        ep = Episode(
            id="ep01",
            title="Kory vs Abu Dahka",
            idea=Idea(title="Kory vs Abu Dahka", pillar="Kory Universe"),
            brief=Brief(characters=["kory", "abu_dahka"]),
        )
        assert ep.idea is not None
        assert ep.brief is not None
        assert "abu_dahka" in ep.brief.characters
