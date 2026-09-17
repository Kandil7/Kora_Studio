"""Tests for script engine module.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from kora.engines.script import (
    BaseScriptEngine,
    EpisodeScript,
    OllamaScriptEngine,
    SceneScript,
    ScriptReview,
    ScriptStatus,
)


class TestSceneScript:
    """SceneScript model."""

    def test_minimal(self) -> None:
        s = SceneScript(id="s1")
        assert s.id == "s1"
        assert s.dialogue == ""

    def test_full(self) -> None:
        s = SceneScript(
            id="s1",
            dialogue="Kory: إيه يا كورة؟",
            action="Kory bounces",
            duration_estimate=10.0,
            characters=["kory"],
        )
        assert s.duration_estimate == 10.0


class TestEpisodeScript:
    """EpisodeScript model."""

    def test_empty(self) -> None:
        script = EpisodeScript(episode_id="ep01")
        assert script.status == ScriptStatus.DRAFT
        assert script.full_text == ""
        assert script.total_duration == 0.0

    def test_full_text_assembly(self) -> None:
        script = EpisodeScript(
            episode_id="ep01",
            hook="Intro hook",
            scenes=[
                SceneScript(id="s1", dialogue="Line 1"),
                SceneScript(id="s2", dialogue="Line 2"),
            ],
            punchline="Big punchline",
            afterbeat="Tag",
        )
        text = script.full_text
        assert "[Hook] Intro hook" in text
        assert "Line 1" in text
        assert "Line 2" in text
        assert "[Punchline] Big punchline" in text
        assert "[Afterbeat] Tag" in text

    def test_total_duration(self) -> None:
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[
                SceneScript(id="s1", duration_estimate=10.0),
                SceneScript(id="s2", duration_estimate=15.0),
            ],
        )
        assert script.total_duration == 25.0


class TestScriptReview:
    """ScriptReview model."""

    def test_defaults(self) -> None:
        r = ScriptReview()
        assert r.approved is False
        assert r.comedy_score == 0.0

    def test_approved(self) -> None:
        r = ScriptReview(
            comedy_score=8.5,
            relatability_score=7.0,
            hook_effectiveness=9.0,
            approved=True,
        )
        assert r.approved is True


class TestOllamaScriptEngine:
    """OllamaScriptEngine — mocked to avoid real Ollama calls."""

    @patch("kora.providers.ollama.OllamaProvider")
    def test_generate(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = False
        engine = OllamaScriptEngine()
        script = engine.generate_from_brief("Test brief", {"kory": "bible text"})
        assert script.episode_id is not None
        assert len(script.scenes) >= 1
        # When Ollama unavailable, should return fallback
        assert script.review_notes != ""

    @patch("kora.providers.ollama.OllamaProvider")
    def test_review(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = False
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01")
        review = engine.review_script(script)
        assert review.approved is False
        assert review.reviewer_notes != ""

    @patch("kora.providers.ollama.OllamaProvider")
    def test_revise(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = False
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01")
        review = ScriptReview()
        revised = engine.revise_script(script, review)
        assert revised.episode_id == "ep01"


class TestBaseScriptEngine:
    """BaseScriptEngine ABC contract."""

    def test_cannot_instantiate(self) -> None:
        try:
            BaseScriptEngine()  # type: ignore[abstract]
            assert False, "Should have raised TypeError"
        except TypeError:
            pass
