"""Tests for Script QC upgrade — 9-criteria review (Plan Section 10.1)."""

from __future__ import annotations

import pytest

from kora.engines.script import EpisodeScript, SceneScript, ScriptReview, ScriptStatus


class TestScriptReview9Criteria:
    def test_default_scores(self):
        review = ScriptReview()
        assert review.comedy_score == 0.0
        assert review.hook_effectiveness == 0.0
        assert review.character_voice_differentiation == 0.0
        assert review.comedy_density == 0.0
        assert review.clarity_for_first_time_viewer == 0.0
        assert review.canon_consistency == 0.0
        assert review.originality == 0.0
        assert review.cultural_safety == 0.0
        assert review.production_feasibility == 0.0
        assert review.ending_hook == 0.0
        assert review.total_score == 0.0

    def test_score_table(self):
        review = ScriptReview(
            comedy_score=4.0,
            hook_effectiveness=3.0,
            character_voice_differentiation=5.0,
            comedy_density=4.0,
            clarity_for_first_time_viewer=3.0,
            canon_consistency=5.0,
            originality=4.0,
            cultural_safety=5.0,
            production_feasibility=3.0,
            ending_hook=4.0,
        )
        table = review.score_table
        assert table["comedy"] == 4.0
        assert table["hook"] == 3.0
        assert table["character_voice"] == 5.0
        assert table["comedy_density"] == 4.0
        assert table["clarity"] == 3.0
        assert table["canon"] == 5.0
        assert table["originality"] == 4.0
        assert table["cultural_safety"] == 5.0
        assert table["production"] == 3.0
        assert table["ending_hook"] == 4.0
        assert len(table) == 11

    def test_total_score_calculation(self):
        review = ScriptReview(
            hook_effectiveness=4.0,
            character_voice_differentiation=5.0,
            comedy_density=4.0,
            clarity_for_first_time_viewer=3.0,
            canon_consistency=5.0,
            originality=4.0,
            cultural_safety=5.0,
            production_feasibility=3.0,
            ending_hook=4.0,
        )
        assert review.computed_total == 37.0

    def test_approved_threshold(self):
        review = ScriptReview(approved=True)
        assert review.approved is True

    def test_lines_to_cut(self):
        review = ScriptReview(
            lines_to_cut=["Hamza: I will go to Europe", "Ragab: No you won't"],
        )
        assert len(review.lines_to_cut) == 2

    def test_stronger_opening_and_punchline(self):
        review = ScriptReview(
            stronger_opening="Abu Salah: Breaking news! The transfer window is a lie!",
            stronger_punchline="Ragab: I called the president. He hung up.",
        )
        assert "Breaking news" in review.stronger_opening
        assert "hung up" in review.stronger_punchline

    def test_backward_compatibility(self):
        review = ScriptReview(
            comedy_score=8.0,
            relatability_score=7.0,
            hook_effectiveness=6.0,
        )
        assert review.comedy_score == 8.0
        assert review.relatability_score == 7.0
        assert review.hook_effectiveness == 6.0
