"""Golden tests over the workflow files in workflows/.

These pin the locked Qwen-Image 2.1 recipe and catch drift between the
metadata settings block and the actual node graph.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from kora.engines.workflow_loader import (
    WORKFLOWS_DIR,
    load_workflow,
    substitute,
    unresolved_placeholders,
    validate_links,
    validate_settings_consistency,
    validate_workflow,
)

QWEN_STILL_IDS = [
    "01_character_keyframe",
    "02_expression_sheet",
    "03_scene_still",
    "07_qwen_image_t2i",
    "08_qwen_image_crest",
    "09_qwen_image_draft",
]
WAN_IDS = ["04_wan_i2v_micro_motion", "05_wan_lipsync_single_speaker"]

MODELS_ROOT = Path(r"D:\AI\ComfyUI\models")

ALL_IDS = sorted(p.stem for p in WORKFLOWS_DIR.glob("*.json"))


class TestAllWorkflows:
    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_loads(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        assert isinstance(spec.nodes, dict)

    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_links_resolve(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        assert validate_links(spec) == []

    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_settings_match_nodes(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        assert validate_settings_consistency(spec) == []

    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_all_placeholders_declared(self, workflow_id: str) -> None:
        """Every placeholder in the graph is listed in the placeholders key."""
        spec = load_workflow(workflow_id)
        declared = set(spec.metadata.get("placeholders", []))
        used = set(unresolved_placeholders(spec.nodes))
        assert used <= declared, f"undeclared placeholders: {used - declared}"

    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_placeholders_resolve_with_params(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        params = {
            "prompt": "test prompt",
            "positive_prompt": "test prompt",
            "negative_prompt": "bad",
            "seed": 1,
            "filename_prefix": "out",
            "input_image": "in.png",
            "audio": "a.wav",
        }
        resolved = substitute(spec.nodes, params, strict=True)
        assert unresolved_placeholders(resolved) == []

    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_no_retired_models_referenced(self, workflow_id: str) -> None:
        """FLUX and Animagine are not installed / retired on this stack."""
        spec = load_workflow(workflow_id)
        for node in spec.nodes.values():
            for name, value in node["inputs"].items():
                if isinstance(value, str):
                    assert "flux" not in value.lower(), f"{workflow_id} references FLUX"
                    assert "animagine" not in value.lower(), f"{workflow_id} references Animagine"

    @pytest.mark.skipif(not MODELS_ROOT.exists(), reason="ComfyUI models dir not present")
    @pytest.mark.parametrize("workflow_id", ALL_IDS)
    def test_model_files_exist(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        problems = [p for p in validate_workflow(spec, models_root=MODELS_ROOT)]
        assert problems == []


class TestQwenRecipeLocked:
    """The recipe in the reference workflow is what every still must use."""

    @pytest.mark.parametrize("workflow_id", QWEN_STILL_IDS)
    def test_sampling_node(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        sampling = [n for n in spec.nodes.values() if n["class_type"] == "ModelSamplingAuraFlow"]
        assert len(sampling) == 1
        assert sampling[0]["inputs"]["shift"] == 3.0
        assert sampling[0]["inputs"]["sampling"] == "flow"

    @pytest.mark.parametrize("workflow_id", QWEN_STILL_IDS)
    def test_ksampler_recipe(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        ksamplers = [n for n in spec.nodes.values() if n["class_type"] == "KSampler"]
        assert len(ksamplers) == 1
        inputs = ksamplers[0]["inputs"]
        assert inputs["sampler_name"] == "res_multistep"
        assert inputs["scheduler"] == "simple"
        assert inputs["cfg"] == 1.0

    @pytest.mark.parametrize("workflow_id", QWEN_STILL_IDS)
    def test_clip_type_is_qwen_image(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        loaders = [n for n in spec.nodes.values() if n["class_type"] == "CLIPLoader"]
        assert loaders[0]["inputs"]["type"] == "qwen_image"

    @pytest.mark.parametrize("workflow_id", QWEN_STILL_IDS)
    def test_model_files_match_profile(self, workflow_id: str) -> None:
        from kora.engines.model_profiles import get_model

        profile = get_model("qwen-image-2.1-int8")
        spec = load_workflow(workflow_id)
        values = {
            name: value
            for node in spec.nodes.values()
            for name, value in node["inputs"].items()
            if isinstance(value, str)
        }
        assert values["unet_name"] == profile.extra_settings["unet_name"]
        assert values["clip_name"] == profile.extra_settings["clip_name"]
        assert values["vae_name"] == profile.extra_settings["vae_name"]

    def test_draft_mode_is_8_steps(self) -> None:
        spec = load_workflow("09_qwen_image_draft")
        ksampler = next(n for n in spec.nodes.values() if n["class_type"] == "KSampler")
        assert ksampler["inputs"]["steps"] == 8

    def test_quality_mode_is_24_steps(self) -> None:
        spec = load_workflow("07_qwen_image_t2i")
        ksampler = next(n for n in spec.nodes.values() if n["class_type"] == "KSampler")
        assert ksampler["inputs"]["steps"] == 24


class TestWanFramePolicy:
    """Wan requires length = 4k+1 and fps must match the settings block."""

    @pytest.mark.parametrize("workflow_id", WAN_IDS)
    def test_length_is_4k_plus_1(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        node = next(n for n in spec.nodes.values() if n["class_type"] == "Wan22ImageToVideoLatent")
        length = node["inputs"]["length"]
        assert (length - 1) % 4 == 0, f"{workflow_id}: length {length} is not 4k+1"

    @pytest.mark.parametrize("workflow_id", WAN_IDS)
    def test_create_video_fps_matches_settings(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        create_video = next(n for n in spec.nodes.values() if n["class_type"] == "CreateVideo")
        assert create_video["inputs"]["fps"] == spec.settings["fps"]

    @pytest.mark.parametrize("workflow_id", WAN_IDS)
    def test_length_covers_declared_duration(self, workflow_id: str) -> None:
        spec = load_workflow(workflow_id)
        node = next(n for n in spec.nodes.values() if n["class_type"] == "Wan22ImageToVideoLatent")
        length = node["inputs"]["length"]
        fps = spec.settings["fps"]
        duration = spec.settings["duration_seconds"]
        assert abs(length / fps - duration) < 0.25

    @pytest.mark.parametrize("workflow_id", WAN_IDS)
    def test_correct_encoder_filename(self, workflow_id: str) -> None:
        """umt5-xxl-enc-bf16 does not exist on this machine."""
        spec = load_workflow(workflow_id)
        values = [
            v for node in spec.nodes.values() for v in node["inputs"].values() if isinstance(v, str)
        ]
        assert "umt5_xxl_fp8_e4m3fn_scaled.safetensors" in values
        assert "umt5-xxl-enc-bf16.safetensors" not in values


class TestPostProcessWorkflows:
    def test_lipsync_workflow_declares_postprocess(self) -> None:
        spec = load_workflow("05_wan_lipsync_single_speaker")
        post = spec.metadata.get("postprocess", {})
        assert post.get("type") == "latentsync"
        assert "fallback" in post

    def test_vertical_reframe_is_ffmpeg(self) -> None:
        spec = load_workflow("06_vertical_short_reframe")
        assert spec.metadata.get("kind") == "ffmpeg_postprocess"
        assert "ffmpeg_reframe" in spec.metadata.get("postprocess", {}).get("type", "")
        assert spec.nodes == {}
