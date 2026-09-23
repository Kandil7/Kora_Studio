"""Tests for shot-list generator (Plan Sections 4.1, 4.2, 6.1)."""

from __future__ import annotations

import pytest

from kora.engines.shot_list import (
    AssetDecision,
    AssetDecisionRequest,
    AssetGenerationDecider,
    ShotListGenerator,
    ShotListRequest,
    ShotListResult,
    VisualMethodDecision,
    VisualPromptGenerator,
)
from kora.engines.script import EpisodeScript, SceneScript, Shot, VisualMethod


def make_simple_script() -> EpisodeScript:
    return EpisodeScript(
        episode_id="ep001",
        hook="Hamza: I will go to Europe!",
        punchline="Ragab: I called the president. He hung up.",
        scenes=[
            SceneScript(
                id="scene01",
                dialogue="Hamza: I will score ten goals\nRagab: We have no budget",
                action="Hamza trains alone",
                duration_estimate=15.0,
                characters=["hamza", "ragab"],
                visual_notes="nile_fc_office",
            ),
            SceneScript(
                id="scene02",
                dialogue="Abu Salah: Breaking news!\nHossam: Focus on the match",
                action="Abu Salah presents",
                duration_estimate=10.0,
                characters=["abu_salah", "hossam"],
                visual_notes="tv_studio",
            ),
        ],
    )


class TestShotListGenerator:
    def test_generate_basic(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        assert result.episode_id == "ep001"
        assert len(result.shots) > 0
        assert result.total_duration > 0

    def test_establishing_shots(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        establishing = [s for s in result.shots if s.beat == "establishing"]
        assert len(establishing) == 2  # one per scene

    def test_dialogue_shots(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        dialogue = [s for s in result.shots if s.beat == "dialogue"]
        assert len(dialogue) >= 4  # 4 dialogue lines

    def test_reaction_shots(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        reactions = [s for s in result.shots if s.beat == "reaction"]
        assert len(reactions) == 2  # one per scene

    def test_required_assets(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        assert "hamza" in result.required_character_assets
        assert "ragab" in result.required_character_assets
        assert "abu_salah" in result.required_character_assets
        assert "hossam" in result.required_character_assets

    def test_required_backgrounds(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        assert "nile_fc_office" in result.required_background_assets
        assert "tv_studio" in result.required_background_assets

    def test_audio_files(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        assert len(result.required_audio_files) >= 4

    def test_estimated_hours(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        assert "keyframe_generation" in result.estimated_hours_by_stage
        assert "wan_rendering" in result.estimated_hours_by_stage
        assert "compositing" in result.estimated_hours_by_stage
        assert result.estimated_hours_by_stage["keyframe_generation"] > 0

    def test_visual_methods_assigned(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        methods = set(s.visual_method for s in result.shots)
        assert len(methods) > 0

    def test_wan_budget_respected(self):
        gen = ShotListGenerator(max_wan_clips=1)
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script, max_wan_clips=1))
        assert result.wan_clip_count <= 1

    def test_shot_ids_unique(self):
        gen = ShotListGenerator()
        script = make_simple_script()
        result = gen.generate(ShotListRequest(script=script))
        ids = [s.id for s in result.shots]
        assert len(ids) == len(set(ids))

    def test_empty_script(self):
        gen = ShotListGenerator()
        script = EpisodeScript(episode_id="empty", scenes=[])
        result = gen.generate(ShotListRequest(script=script))
        assert len(result.shots) == 0


class TestVisualPromptGenerator:
    def test_generate_shot_prompt(self):
        gen = VisualPromptGenerator()
        shot = Shot(
            id="ep001_s01_shot01",
            beat="dialogue",
            shot_type="medium_close_up",
            visual_method="lip_sync",
            location="stadium",
            characters=["hamza"],
            expression={"hamza": "angry"},
        )
        prompt = gen.generate_shot_prompt(shot)
        assert "positive_prompt" in prompt
        assert "negative_prompt" in prompt
        assert "hamza" in prompt["positive_prompt"]
        assert "angry" in prompt["positive_prompt"]
        assert prompt["control_method"] == "audio-driven talking head"
        assert prompt["output_type"] == "lip_sync_source"

    def test_establishing_shot_prompt(self):
        gen = VisualPromptGenerator()
        shot = Shot(
            id="ep001_s01_shot01",
            beat="establishing",
            shot_type="establishing",
            visual_method="still_motion",
            location="nile_fc_office",
            characters=[],
        )
        prompt = gen.generate_shot_prompt(shot)
        assert "16:9" in prompt["aspect_ratio"]
        assert prompt["output_type"] == "still"

    def test_negative_prompt_excludes_real_logos(self):
        gen = VisualPromptGenerator()
        shot = Shot(id="test", characters=["hamza"])
        prompt = gen.generate_shot_prompt(shot)
        assert "real club logos" in prompt["negative_prompt"]
        assert "real player likenesses" in prompt["negative_prompt"]

    def test_filename_format(self):
        gen = VisualPromptGenerator()
        shot = Shot(
            id="ep001_s01_shot01",
            characters=["hamza"],
            location="stadium",
        )
        prompt = gen.generate_shot_prompt(shot)
        assert "ep001_s01_shot01" in prompt["filename"]
        assert "hamza" in prompt["filename"]


class TestAssetGenerationDecider:
    def test_still_for_static(self):
        decider = AssetGenerationDecider()
        decision = decider.decide(
            AssetDecisionRequest(
                has_speech=False,
                needs_motion=False,
                character_count=1,
            )
        )
        assert decision.method == VisualMethodDecision.STILL_PLUS_CAMERA
        assert decision.vram_risk == "low"

    def test_lipsync_for_single_speaker(self):
        decider = AssetGenerationDecider()
        decision = decider.decide(
            AssetDecisionRequest(
                has_speech=True,
                needs_motion=False,
                character_count=1,
            )
        )
        assert decision.method == VisualMethodDecision.LIP_SYNC
        assert decision.vram_risk == "medium"

    def test_wan_for_motion(self):
        decider = AssetGenerationDecider()
        decision = decider.decide(
            AssetDecisionRequest(
                has_speech=False,
                needs_motion=True,
                character_count=2,
            )
        )
        assert decision.method == VisualMethodDecision.WAN_I2V
        assert decision.vram_risk == "medium"

    def test_still_for_complex_scene(self):
        decider = AssetGenerationDecider()
        decision = decider.decide(
            AssetDecisionRequest(
                has_speech=True,
                needs_motion=True,
                character_count=5,
            )
        )
        assert decision.method == VisualMethodDecision.STILL_PLUS_CAMERA
        assert decision.vram_risk == "low"

    def test_decision_has_rollback(self):
        decider = AssetGenerationDecider()
        decision = decider.decide(AssetDecisionRequest())
        assert decision.rollback_plan != ""
