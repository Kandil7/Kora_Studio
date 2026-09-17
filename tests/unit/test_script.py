"""Tests for script engine module.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

import json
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

    def test_full_text_no_hook(self) -> None:
        script = EpisodeScript(
            episode_id="ep01",
            scenes=[SceneScript(id="s1", dialogue="Line 1")],
        )
        assert script.full_text == "Line 1"

    def test_full_text_scene_empty_dialogue(self) -> None:
        script = EpisodeScript(
            episode_id="ep01",
            hook="Hook",
            scenes=[SceneScript(id="s1", dialogue=""), SceneScript(id="s2", dialogue="Line")],
            punchline="Punch",
        )
        assert "Line" in script.full_text
        assert "Hook" in script.full_text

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

    @patch("kora.providers.ollama.OllamaProvider")
    def test_generate_success(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        llm_response = json.dumps(
            {
                "episode_id": "ep_test",
                "hook": "Hook line",
                "punchline": "Punchline",
                "afterbeat": "Afterbeat",
                "scenes": [
                    {
                        "id": "s1",
                        "dialogue": "Hello",
                        "action": "wave",
                        "duration_estimate": 5.0,
                        "characters": ["kory"],
                    }
                ],
            }
        )
        mock_instance.generate.return_value = (True, llm_response)
        engine = OllamaScriptEngine()
        script = engine.generate_from_brief("Test brief", {})
        assert script.episode_id == "ep_test"
        assert script.hook == "Hook line"
        assert script.punchline == "Punchline"
        assert len(script.scenes) == 1
        assert script.scenes[0].dialogue == "Hello"

    @patch("kora.providers.ollama.OllamaProvider")
    def test_generate_llm_failure(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        mock_instance.generate.return_value = (False, "timeout error")
        engine = OllamaScriptEngine()
        script = engine.generate_from_brief("Test brief", {})
        assert script.episode_id == "error"
        assert "timeout error" in script.scenes[0].dialogue

    @patch("kora.providers.ollama.OllamaProvider")
    def test_generate_exception(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        mock_instance.generate.side_effect = RuntimeError("connection lost")
        engine = OllamaScriptEngine()
        script = engine.generate_from_brief("Test brief", {})
        assert script.episode_id == "error"

    @patch("kora.providers.ollama.OllamaProvider")
    def test_generate_empty_bibles(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        llm_response = json.dumps(
            {
                "episode_id": "ep_empty",
                "scenes": [],
            }
        )
        mock_instance.generate.return_value = (True, llm_response)
        engine = OllamaScriptEngine()
        script = engine.generate_from_brief("Brief", {})
        assert script.episode_id == "ep_empty"

    @patch("kora.providers.ollama.OllamaProvider")
    def test_review_success(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        review_json = json.dumps(
            {
                "comedy_score": 8.5,
                "relatability_score": 7.0,
                "hook_effectiveness": 9.0,
                "pacing_notes": "Good pacing",
                "approved": True,
                "reviewer_notes": "Great script",
            }
        )
        mock_instance.generate.return_value = (True, review_json)
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01")
        review = engine.review_script(script)
        assert review.comedy_score == 8.5
        assert review.approved is True
        assert review.pacing_notes == "Good pacing"

    @patch("kora.providers.ollama.OllamaProvider")
    def test_review_llm_failure(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        mock_instance.generate.return_value = (False, "LLM error")
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01")
        review = engine.review_script(script)
        assert review.approved is False
        assert "failed" in review.reviewer_notes.lower()

    @patch("kora.providers.ollama.OllamaProvider")
    def test_review_exception(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        mock_instance.generate.side_effect = RuntimeError("boom")
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01")
        review = engine.review_script(script)
        assert review.approved is False
        assert "boom" in review.reviewer_notes

    @patch("kora.providers.ollama.OllamaProvider")
    def test_revise_success(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        revised_json = json.dumps(
            {
                "episode_id": "ep01",
                "hook": "Revised hook",
                "punchline": "Revised punchline",
                "afterbeat": "",
                "scenes": [{"id": "s1", "dialogue": "Revised line"}],
            }
        )
        mock_instance.generate.return_value = (True, revised_json)
        engine = OllamaScriptEngine()
        script = EpisodeScript(
            episode_id="ep01",
            hook="Old hook",
            scenes=[SceneScript(id="s1", dialogue="Old line")],
        )
        review = ScriptReview(comedy_score=5.0, reviewer_notes="Too slow")
        revised = engine.revise_script(script, review)
        assert revised.hook == "Revised hook"
        assert revised.scenes[0].dialogue == "Revised line"

    @patch("kora.providers.ollama.OllamaProvider")
    def test_revise_llm_failure_returns_original(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        mock_instance.generate.return_value = (False, "error")
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01", hook="Original")
        review = ScriptReview()
        revised = engine.revise_script(script, review)
        assert revised.hook == "Original"

    @patch("kora.providers.ollama.OllamaProvider")
    def test_revise_exception_returns_original(self, MockProvider: MagicMock) -> None:
        mock_instance = MockProvider.return_value
        mock_instance.is_available.return_value = True
        mock_instance.generate.side_effect = RuntimeError("network")
        engine = OllamaScriptEngine()
        script = EpisodeScript(episode_id="ep01", hook="Keep me")
        review = ScriptReview()
        revised = engine.revise_script(script, review)
        assert revised.hook == "Keep me"


class TestParseScript:
    def test_parse_valid_json(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        data = json.dumps(
            {
                "episode_id": "ep_parsed",
                "hook": "Hook",
                "punchline": "Punch",
                "afterbeat": "After",
                "scenes": [{"id": "s1", "dialogue": "Line", "duration_estimate": 3.0}],
            }
        )
        result = engine._parse_script(data, "fallback")
        assert result.episode_id == "ep_parsed"
        assert result.hook == "Hook"
        assert len(result.scenes) == 1

    def test_parse_no_json(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        result = engine._parse_script("no json here", "fallback")
        assert result.episode_id == "fallback"
        assert result.scenes[0].dialogue == "no json here"

    def test_parse_invalid_json(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        result = engine._parse_script("text { broken json } more", "fallback")
        assert result.episode_id == "fallback"

    def test_parse_scenes_missing_fields(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        data = json.dumps(
            {
                "episode_id": "ep",
                "scenes": [{"id": "s1"}],
            }
        )
        result = engine._parse_script(data, "fallback")
        assert result.scenes[0].dialogue == ""
        assert result.scenes[0].duration_estimate == 5.0

    def test_parse_no_scenes_key(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        data = json.dumps({"episode_id": "ep"})
        result = engine._parse_script(data, "fallback")
        assert result.episode_id == "ep"
        assert len(result.scenes) == 0

    def test_parse_missing_episode_id(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        data = json.dumps({"scenes": []})
        result = engine._parse_script(data, "fallback")
        assert result.episode_id == "fallback"


class TestParseReview:
    def test_parse_valid_json(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        data = json.dumps(
            {
                "comedy_score": 8.0,
                "relatability_score": 7.0,
                "hook_effectiveness": 6.0,
                "pacing_notes": "Good",
                "approved": True,
                "reviewer_notes": "Nice",
            }
        )
        result = engine._parse_review(data)
        assert result.comedy_score == 8.0
        assert result.approved is True

    def test_parse_no_json(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        result = engine._parse_review("no json")
        assert result.approved is False
        assert result.reviewer_notes == "no json"

    def test_parse_invalid_json(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        result = engine._parse_review("text { broken } more")
        assert result.approved is False

    def test_parse_missing_fields(self) -> None:
        engine = OllamaScriptEngine.__new__(OllamaScriptEngine)
        data = json.dumps({})
        result = engine._parse_review(data)
        assert result.comedy_score == 5.0
        assert result.approved is False


class TestBaseScriptEngine:
    """BaseScriptEngine ABC contract."""

    def test_cannot_instantiate(self) -> None:
        try:
            BaseScriptEngine()  # type: ignore[abstract]
            assert False, "Should have raised TypeError"
        except TypeError:
            pass
