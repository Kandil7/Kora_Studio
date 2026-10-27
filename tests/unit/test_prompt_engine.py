"""Tests for the prompt engine — ALAM EL KORA prompt generation."""

from __future__ import annotations

import pytest

from kora.engines.prompt_engine import PromptEngine
from kora.engines.prompt_styles import (
    EXPRESSION_MODIFIERS,
    FLUX_STYLE_LOCK,
    GLOBAL_STYLE_LOCK,
    UNIVERSE_MODIFIERS,
    WAN_STYLE_LOCK,
)


@pytest.fixture
def engine() -> PromptEngine:
    """Create a PromptEngine with real character data."""
    return PromptEngine()


@pytest.fixture
def engine_empty(tmp_path) -> PromptEngine:
    """Create an empty PromptEngine with no characters."""
    return PromptEngine(base_dir=tmp_path)


class TestPromptEngineLoading:
    """Test character loading from YAML files."""

    def test_loads_all_characters(self, engine: PromptEngine) -> None:
        chars = engine.list_characters()
        assert len(chars) >= 24
        assert "hamza" in chars
        assert "ragheb_tayeb" in chars
        assert "kory" in chars
        assert "farida" in chars

    def test_get_character(self, engine: PromptEngine) -> None:
        hamza = engine.get_character("hamza")
        assert hamza is not None
        assert hamza.name_en == "Hamza Abdel Karim"
        assert hamza.role == "hero"
        assert hamza.club_id == "nile_fc"

    def test_get_character_not_found(self, engine: PromptEngine) -> None:
        assert engine.get_character("nonexistent") is None

    def test_empty_dir(self, engine_empty: PromptEngine) -> None:
        assert engine_empty.list_characters() == []


class TestCharacterDescription:
    """Test the character description builder."""

    def test_hamza_description(self, engine: PromptEngine) -> None:
        desc = engine._build_character_desc("hamza")
        assert "Hamza Abdel Karim" in desc
        assert "lean" in desc
        assert "black" in desc
        assert "hair" in desc

    def test_ragheb_description(self, engine: PromptEngine) -> None:
        desc = engine._build_character_desc("ragheb_tayeb")
        assert "Ragheb Tayeb" in desc
        assert "heavy" in desc

    def test_kory_description(self, engine: PromptEngine) -> None:
        desc = engine._build_character_desc("kory")
        assert "Kory" in desc

    def test_unknown_character(self, engine: PromptEngine) -> None:
        desc = engine._build_character_desc("unknown")
        assert desc == "unknown"


class TestKeyframePrompt:
    """Test character keyframe prompt generation."""

    def test_basic_keyframe(self, engine: PromptEngine) -> None:
        prompt = engine.generate_keyframe_prompt("hamza")
        assert "Hamza Abdel Karim" in prompt
        assert engine.style_lock in prompt
        assert len(prompt) > 50
        # Should be reasonable length — under 600 chars
        assert len(prompt) < 600

    def test_keyframe_with_expression(self, engine: PromptEngine) -> None:
        prompt = engine.generate_keyframe_prompt("hamza", expression="angry")
        assert "furrowed brows" in prompt

    def test_keyframe_all_expressions(self, engine: PromptEngine) -> None:
        for expr in EXPRESSION_MODIFIERS:
            prompt = engine.generate_keyframe_prompt("hamza", expression=expr)
            assert len(prompt) > 50

    def test_keyframe_different_characters(self, engine: PromptEngine) -> None:
        for char_id in ["hamza", "ragheb_tayeb", "hossam", "abu_salah", "kory"]:
            prompt = engine.generate_keyframe_prompt(char_id)
            assert len(prompt) > 50

    def test_keyframe_unknown_character(self, engine: PromptEngine) -> None:
        prompt = engine.generate_keyframe_prompt("unknown")
        assert "unknown" in prompt
        assert engine.style_lock in prompt

    def test_keyframe_expression_changes_prompt(self, engine: PromptEngine) -> None:
        """Different expressions should produce different prompts."""
        p_neutral = engine.generate_keyframe_prompt("hamza", expression="neutral")
        p_angry = engine.generate_keyframe_prompt("hamza", expression="angry")
        p_happy = engine.generate_keyframe_prompt("hamza", expression="happy")
        assert p_neutral != p_angry != p_happy


class TestExpressionPrompts:
    """Test expression sheet prompt generation."""

    def test_expression_sheet_default(self, engine: PromptEngine) -> None:
        prompts = engine.generate_expression_prompts("hamza")
        assert len(prompts) >= 4
        for expr, prompt in prompts.items():
            assert "Hamza Abdel Karim" in prompt
            assert engine.style_lock in prompt

    def test_expression_sheet_custom(self, engine: PromptEngine) -> None:
        prompts = engine.generate_expression_prompts("hamza", expressions=["angry", "happy"])
        assert set(prompts.keys()) == {"angry", "happy"}
        assert "furrowed brows" in prompts["angry"]
        assert "smile" in prompts["happy"]

    def test_expression_prompts_differ(self, engine: PromptEngine) -> None:
        prompts = engine.generate_expression_prompts("hamza", expressions=["angry", "happy", "sad"])
        values = list(prompts.values())
        assert len(set(values)) == 3


class TestScenePrompt:
    """Test scene still prompt generation."""

    def test_single_character_scene(self, engine: PromptEngine) -> None:
        prompt = engine.generate_scene_prompt(
            scene_description="celebrating a goal",
            characters=[{"id": "hamza", "expression": "happy"}],
            environment="stadium_interior",
        )
        assert "Hamza Abdel Karim" in prompt
        assert "celebrating a goal" in prompt
        assert engine.style_lock in prompt

    def test_multi_character_scene(self, engine: PromptEngine) -> None:
        prompt = engine.generate_scene_prompt(
            scene_description="intense confrontation",
            characters=[
                {"id": "hamza", "position": "left", "expression": "angry"},
                {"id": "karim_mahmoud", "position": "right", "expression": "scheming"},
            ],
        )
        assert "Hamza Abdel Karim" in prompt
        assert "Karim Mahmoud" in prompt
        assert "intense confrontation" in prompt

    def test_scene_prompt_is_short(self, engine: PromptEngine) -> None:
        prompt = engine.generate_scene_prompt(
            "test scene", [{"id": "hamza"}], environment="stadium"
        )
        assert len(prompt) < 500

    def test_time_of_day(self, engine: PromptEngine) -> None:
        prompt = engine.generate_scene_prompt("test scene", [{"id": "hamza"}], time_of_day="night")
        assert "nighttime" in prompt


class TestI2VPrompt:
    """Test I2V motion prompt generation."""

    def test_idle_motion(self, engine: PromptEngine) -> None:
        prompt = engine.generate_i2v_motion_prompt("hamza", motion_type="idle")
        assert "Hamza Abdel Karim" in prompt
        assert "standing" in prompt
        assert WAN_STYLE_LOCK in prompt

    def test_celebrate_motion(self, engine: PromptEngine) -> None:
        prompt = engine.generate_i2v_motion_prompt("hamza", motion_type="celebrate")
        assert "celebration" in prompt or "pumping" in prompt

    def test_unknown_motion_fallback(self, engine: PromptEngine) -> None:
        prompt = engine.generate_i2v_motion_prompt("hamza", motion_type="unknown")
        # Falls back to the motion_type string itself
        assert "Hamza Abdel Karim" in prompt


class TestLipSyncPrompt:
    """Test lip-sync prompt generation."""

    def test_lipsync(self, engine: PromptEngine) -> None:
        prompt = engine.generate_lipsync_prompt("hamza")
        assert "Hamza Abdel Karim" in prompt
        assert "speaking" in prompt
        assert "lip sync" in prompt


class TestFluxWorkflow:
    """Test FLUX ComfyUI workflow builder."""

    def test_workflow_nodes(self, engine: PromptEngine) -> None:
        wf = engine.build_flux_keyframe_workflow("hamza")
        node_types = [n["class_type"] for n in wf.values()]
        assert "UNETLoader" in node_types
        assert "DualCLIPLoader" in node_types
        assert "CLIPTextEncodeFlux" in node_types
        assert "FluxGuidance" in node_types
        assert "KSampler" in node_types
        assert "VAEDecode" in node_types
        assert "SaveImage" in node_types

    def test_workflow_cfg_is_one(self, engine: PromptEngine) -> None:
        wf = engine.build_flux_keyframe_workflow("hamza")
        ksampler = wf["7"]
        assert ksampler["inputs"]["cfg"] == 1.0

    def test_workflow_model_files(self, engine: PromptEngine) -> None:
        from kora.engines.prompt_engine import PromptEngine as PE

        flux_engine = PE(model_id="flux-1-dev-fp8")
        wf = flux_engine.build_flux_keyframe_workflow("hamza")
        assert wf["1"]["inputs"]["unet_name"] == "flux1-dev-fp8.safetensors"
        assert wf["2"]["inputs"]["clip_name1"] == "clip_l.safetensors"
        assert wf["2"]["inputs"]["clip_name2"] == "t5xxl_fp8_e4m3fn.safetensors"
        assert wf["3"]["inputs"]["vae_name"] == "ae.safetensors"

    def test_workflow_seed(self, engine: PromptEngine) -> None:
        wf = engine.build_flux_keyframe_workflow("hamza", seed=42)
        assert wf["7"]["inputs"]["seed"] == 42

    def test_workflow_filename_prefix(self, engine: PromptEngine) -> None:
        wf = engine.build_flux_keyframe_workflow("hamza", filename_prefix="test_hamza")
        assert wf["9"]["inputs"]["filename_prefix"] == "test_hamza"

    def test_expression_sheet_workflows(self, engine: PromptEngine) -> None:
        workflows = engine.build_flux_expression_sheet_workflow(
            "hamza", expressions=["angry", "happy"]
        )
        assert len(workflows) == 2
        assert workflows[0][0] == "angry"
        assert workflows[1][0] == "happy"


class TestValidation:
    """Test prompt validation."""

    def test_valid_prompt(self, engine: PromptEngine) -> None:
        valid, tokens = engine.validate_prompt("short prompt")
        assert valid is True
        assert tokens < 10

    def test_long_prompt(self, engine: PromptEngine) -> None:
        long = "word " * 500
        valid, tokens = engine.validate_prompt(long)
        assert valid is False
        assert tokens > 480

    def test_keyframe_prompt_valid(self, engine: PromptEngine) -> None:
        prompt = engine.generate_keyframe_prompt("hamza")
        valid, tokens = engine.validate_prompt(prompt)
        assert valid is True
        assert tokens < 480


class TestStyleConstants:
    """Test style constants are defined correctly."""

    def test_global_style_lock(self) -> None:
        assert len(GLOBAL_STYLE_LOCK) > 20
        assert "motion-comic" in GLOBAL_STYLE_LOCK

    def test_flux_style_lock(self) -> None:
        assert len(FLUX_STYLE_LOCK) > 20
        assert "illustration" in FLUX_STYLE_LOCK

    def test_flux_art_prefix(self) -> None:
        from kora.engines.model_profiles import ANIMAGINE_XL_4

        assert "2D" in ANIMAGINE_XL_4.style_lock
        assert "football" in ANIMAGINE_XL_4.style_lock

    def test_all_universes_have_modifiers(self) -> None:
        for universe in ["prime", "trendverse", "what_if", "chaos", "legends", "mockumentary"]:
            assert universe in UNIVERSE_MODIFIERS
            assert len(UNIVERSE_MODIFIERS[universe]) > 10

    def test_all_expressions_defined(self) -> None:
        required = ["neutral", "angry", "happy", "sad", "shocked", "determined"]
        for expr in required:
            assert expr in EXPRESSION_MODIFIERS
