"""Tests for model profiles, style gate, and quality pipeline."""

from __future__ import annotations

import pytest

from kora.engines.model_profiles import (
    ANIMAGINE_XL_4,
    FLUX_1_DEV,
    ModelProfile,
    get_default_model,
    get_model,
    list_models,
)
from kora.engines.style_gate import (
    ImageQualityResult,
    StyleGateReport,
    evaluate_style_gate,
    generate_hamza_test_prompts,
)
from kora.engines.quality_pipeline import QualityPipeline, PipelineConfig


# ── Model Profiles Tests ────────────────────────────────────────────────────


class TestModelProfile:
    """Tests for ModelProfile dataclass."""

    def test_animagine_profile_exists(self):
        assert ANIMAGINE_XL_4 is not None
        assert ANIMAGINE_XL_4.model_id == "animagine-xl-4.0"

    def test_flux_profile_exists(self):
        assert FLUX_1_DEV is not None
        assert FLUX_1_DEV.model_id == "flux-1-dev-fp8"

    def test_animagine_is_default(self):
        assert ANIMAGINE_XL_4.is_default is True
        assert FLUX_1_DEV.is_default is False

    def test_architecture(self):
        assert ANIMAGINE_XL_4.architecture == "sdxl"
        assert FLUX_1_DEV.architecture == "flux"

    def test_checkpoint_loaders(self):
        assert ANIMAGINE_XL_4.checkpoint_loader == "CheckpointLoaderSimple"
        assert FLUX_1_DEV.checkpoint_loader == "UNETLoader"
        assert FLUX_1_DEV.clip_loader == "DualCLIPLoader"

    def test_default_sampler(self):
        assert ANIMAGINE_XL_4.default_sampler == "euler_ancestral"
        assert FLUX_1_DEV.default_sampler == "euler"

    def test_style_lock_not_empty(self):
        assert len(ANIMAGINE_XL_4.style_lock) > 0
        assert len(FLUX_1_DEV.style_lock) > 0

    def test_negative_prompt(self):
        assert len(ANIMAGINE_XL_4.negative_prompt) > 0
        assert FLUX_1_DEV.negative_prompt == ""  # FLUX ignores negatives

    def test_quality_thresholds(self):
        assert ANIMAGINE_XL_4.min_stylized_2d_score == 18
        assert ANIMAGINE_XL_4.min_no_photorealism_score == 19
        assert ANIMAGINE_XL_4.min_identity_match_score == 16

    def test_vram_estimate(self):
        assert ANIMAGINE_XL_4.vram_gb == 6.0
        assert FLUX_1_DEV.vram_gb == 12.0


class TestModelRegistry:
    """Tests for model registry functions."""

    def test_get_default_model(self):
        model = get_default_model()
        assert model.model_id == "animagine-xl-4.0"

    def test_get_model_by_id(self):
        model = get_model("animagine-xl-4.0")
        assert model.model_id == "animagine-xl-4.0"

    def test_get_model_none_returns_default(self):
        model = get_model(None)
        assert model.model_id == "animagine-xl-4.0"

    def test_get_model_invalid_raises(self):
        with pytest.raises(ValueError, match="Unknown model"):
            get_model("nonexistent-model")

    def test_list_models(self):
        models = list_models()
        assert len(models) >= 2
        model_ids = [m.model_id for m in models]
        assert "animagine-xl-4.0" in model_ids
        assert "flux-1-dev-fp8" in model_ids


# ── Style Gate Tests ────────────────────────────────────────────────────────


class TestStyleGate:
    """Tests for style gate prompt generation and evaluation."""

    def test_generate_hamza_prompts_count(self):
        prompts = generate_hamza_test_prompts()
        assert len(prompts) == 20  # 6 expressions × 3 angles + 2 bonus

    def test_generate_hamza_prompts_structure(self):
        prompts = generate_hamza_test_prompts()
        for p in prompts:
            assert "prompt" in p
            assert "negative_prompt" in p
            assert "expression" in p
            assert "angle" in p
            assert "filename" in p
            assert "style_gate_hamza_" in p["filename"]

    def test_generate_hamza_prompts_expressions(self):
        prompts = generate_hamza_test_prompts()
        expressions = {p["expression"] for p in prompts}
        assert "determined" in expressions
        assert "angry" in expressions
        assert "happy" in expressions

    def test_generate_hamza_prompts_angles(self):
        prompts = generate_hamza_test_prompts()
        angles = {p["angle"] for p in prompts}
        assert "close_up" in angles
        assert "medium_shot" in angles
        assert "full_body" in angles

    def test_generate_hamza_prompts_with_flux(self):
        prompts = generate_hamza_test_prompts("flux-1-dev-fp8")
        assert len(prompts) == 20
        # FLUX prompts should not have negative prompts
        for p in prompts:
            assert p["negative_prompt"] == ""


class TestImageQualityResult:
    """Tests for ImageQualityResult dataclass."""

    def test_create_result(self):
        result = ImageQualityResult(
            image_path="test.png",
            expression="determined",
            angle="close_up",
            is_stylized_2d=True,
            no_photorealism=True,
            identity_match=True,
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
            generation_time_s=45.0,
        )
        assert result.is_stylized_2d is True
        assert result.generation_time_s == 45.0

    def test_default_values(self):
        result = ImageQualityResult(
            image_path="test.png",
            expression="happy",
            angle="medium_shot",
        )
        assert result.is_stylized_2d is False
        assert result.usable is False


class TestStyleGateEvaluation:
    """Tests for style gate report evaluation."""

    def _make_results(self, count: int, **overrides) -> list[ImageQualityResult]:
        results = []
        for i in range(count):
            result = ImageQualityResult(
                image_path=f"img_{i}.png",
                expression="determined",
                angle="close_up",
                **overrides,
            )
            results.append(result)
        return results

    def test_all_pass(self):
        results = self._make_results(
            20,
            is_stylized_2d=True,
            no_photorealism=True,
            identity_match=True,
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
        )
        report = evaluate_style_gate(results)
        assert report.passed is True
        assert len(report.failure_reasons) == 0

    def test_fail_stylized_2d(self):
        results = self._make_results(
            20,
            is_stylized_2d=False,  # All fail
            no_photorealism=True,
            identity_match=True,
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
        )
        report = evaluate_style_gate(results)
        assert report.passed is False
        assert any("Stylized 2D" in r for r in report.failure_reasons)

    def test_fail_identity_match(self):
        results = self._make_results(
            20,
            is_stylized_2d=True,
            no_photorealism=True,
            identity_match=False,  # All fail
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
        )
        report = evaluate_style_gate(results)
        assert report.passed is False
        assert any("Identity match" in r for r in report.failure_reasons)

    def test_partial_pass(self):
        results = self._make_results(
            20,
            is_stylized_2d=True,
            no_photorealism=True,
            identity_match=True,
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
        )
        # Make 5 images fail identity match (below threshold of 16)
        for i in range(5):
            results[i].identity_match = False

        report = evaluate_style_gate(results)
        # 15/20 < 16 required → fails
        assert report.passed is False
        assert report.identity_match_count == 15

    def test_report_summary(self):
        results = self._make_results(
            20,
            is_stylized_2d=True,
            no_photorealism=True,
            identity_match=True,
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
        )
        report = evaluate_style_gate(results)
        summary = report.summary()
        assert "Style Gate Report" in summary
        assert "PASS" in summary

    def test_timing_check(self):
        results = self._make_results(
            20,
            is_stylized_2d=True,
            no_photorealism=True,
            identity_match=True,
            no_logos=True,
            no_text=True,
            hands_face_intact=True,
            usable=True,
            generation_time_s=100.0,  # Over 90s limit
        )
        report = evaluate_style_gate(results)
        assert report.passed is False
        assert any("gen time" in r for r in report.failure_reasons)


# ── Quality Pipeline Tests ──────────────────────────────────────────────────


class TestQualityPipeline:
    """Tests for the quality pipeline."""

    def test_pipeline_default_config(self):
        pipeline = QualityPipeline()
        assert pipeline.config.model_id == "animagine-xl-4.0"
        assert pipeline.model.model_id == "animagine-xl-4.0"

    def test_pipeline_custom_config(self):
        config = PipelineConfig(model_id="flux-1-dev-fp8")
        pipeline = QualityPipeline(config)
        assert pipeline.model.model_id == "flux-1-dev-fp8"

    def test_pipeline_generates_prompts(self):
        pipeline = QualityPipeline()
        prompts = pipeline.generate_test_prompts()
        assert len(prompts) == 20

    def test_pipeline_evaluate_results(self):
        pipeline = QualityPipeline()
        results = [
            ImageQualityResult(
                image_path=f"img_{i}.png",
                expression="determined",
                angle="close_up",
                is_stylized_2d=True,
                no_photorealism=True,
                identity_match=True,
                no_logos=True,
                no_text=True,
                hands_face_intact=True,
                usable=True,
            )
            for i in range(20)
        ]
        report = pipeline.evaluate_results(results)
        assert report.passed is True


# ── Prompt Engine Model-Aware Tests ─────────────────────────────────────────


class TestPromptEngineModelAware:
    """Tests for model-aware prompt engine."""

    def test_engine_default_model(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine()
        assert engine.model.model_id == "animagine-xl-4.0"

    def test_engine_flux_model(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine(model_id="flux-1-dev-fp8")
        assert engine.model.model_id == "flux-1-dev-fp8"

    def test_engine_style_lock(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine()
        assert "stylized 2D" in engine.style_lock

    def test_engine_negative_prompt(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine()
        assert len(engine.negative_prompt) > 0

    def test_engine_flux_no_negative(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine(model_id="flux-1-dev-fp8")
        assert engine.negative_prompt == ""

    def test_engine_keyframe_workflow_sdxl(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine()
        workflow = engine.build_keyframe_workflow("hamza", expression="determined")
        assert "CheckpointLoaderSimple" in str(workflow)
        assert "CLIPTextEncode" in str(workflow)

    def test_engine_keyframe_workflow_flux(self):
        from kora.engines.prompt_engine import PromptEngine

        engine = PromptEngine(model_id="flux-1-dev-fp8")
        workflow = engine.build_keyframe_workflow("hamza", expression="determined")
        assert "UNETLoader" in str(workflow)
        assert "CLIPTextEncodeFlux" in str(workflow)
