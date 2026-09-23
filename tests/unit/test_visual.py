"""Tests for visual engine module.

Reference: docs/09-runtime-flows.md
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from kora.engines.visual import (
    BaseVisualEngine,
    ComfyUIVisualEngine,
    ImageStyle,
    PlaceholderVisualEngine,
    VisualRequest,
    VisualResult,
    WorkflowRunRequest,
    WorkflowRunResult,
)


class TestVisualRequest:
    """VisualRequest model."""

    def test_minimal(self) -> None:
        req = VisualRequest(id="v1", prompt="Kory in a stadium")
        assert req.width == 1920
        assert req.style == ImageStyle.CARTOON

    def test_full(self) -> None:
        req = VisualRequest(
            id="v2",
            prompt="Kory kicking a ball",
            negative_prompt="blurry",
            width=1024,
            height=768,
            steps=50,
            seed=42,
        )
        assert req.seed == 42


class TestVisualResult:
    """VisualResult model."""

    def test_defaults(self) -> None:
        r = VisualResult(request_id="v1")
        assert r.success is False


class TestWorkflowRunRequest:
    """WorkflowRunRequest model."""

    def test_minimal(self) -> None:
        req = WorkflowRunRequest(workflow_id="wf01")
        assert req.parameters == {}


class TestWorkflowRunResult:
    """WorkflowRunResult model."""

    def test_defaults(self) -> None:
        r = WorkflowRunResult(workflow_id="wf01")
        assert r.success is False


class TestPlaceholderVisualEngine:
    """PlaceholderVisualEngine."""

    def test_generate_image(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = PlaceholderVisualEngine()
            req = VisualRequest(id="v1", prompt="test")
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is True
            assert result.output_path is not None

    def test_generate_scene_images(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = PlaceholderVisualEngine()
            requests = [
                VisualRequest(id="v1", prompt="scene 1"),
                VisualRequest(id="v2", prompt="scene 2"),
            ]
            results = engine.generate_scene_images(requests, Path(tmpdir))
            assert len(results) == 2
            assert all(r.success for r in results)

    def test_run_workflow(self) -> None:
        engine = PlaceholderVisualEngine()
        req = WorkflowRunRequest(workflow_id="wf01")
        result = engine.run_workflow(req)
        assert result.success is True


class TestComfyUIVisualEngine:
    """ComfyUIVisualEngine (not wired)."""

    def test_generate_image(self) -> None:
        with TemporaryDirectory() as tmpdir:
            engine = ComfyUIVisualEngine()
            req = VisualRequest(id="v1", prompt="test")
            result = engine.generate_image(req, Path(tmpdir))
            assert result.success is False

    def test_run_workflow(self) -> None:
        engine = ComfyUIVisualEngine()
        req = WorkflowRunRequest(workflow_id="wf01")
        result = engine.run_workflow(req)
        assert result.success is False


class TestComfyUIVisualEnginePromptIntegration:
    """Test PromptEngine integration in ComfyUIVisualEngine."""

    def test_generate_keyframe_offline(self) -> None:
        """generate_keyframe returns failure when ComfyUI is offline."""
        with TemporaryDirectory() as tmpdir:
            engine = ComfyUIVisualEngine(base_url="http://127.0.0.1:9999")
            result = engine.generate_keyframe(
                character_id="hamza",
                expression="neutral",
                output_dir=Path(tmpdir),
            )
            assert result.success is False
            assert "not reachable" in result.error

    def test_generate_expression_sheet_offline(self) -> None:
        """generate_expression_sheet returns failure when ComfyUI is offline."""
        with TemporaryDirectory() as tmpdir:
            engine = ComfyUIVisualEngine(base_url="http://127.0.0.1:9999")
            results = engine.generate_expression_sheet(
                character_id="hamza",
                expressions=["happy", "angry"],
                output_dir=Path(tmpdir),
            )
            assert len(results) == 2
            assert all(not r.success for r in results)

    def test_generate_scene_still_offline(self) -> None:
        """generate_scene_still returns failure when ComfyUI is offline."""
        with TemporaryDirectory() as tmpdir:
            engine = ComfyUIVisualEngine(base_url="http://127.0.0.1:9999")
            result = engine.generate_scene_still(
                scene_description="Hamza on the pitch",
                characters=[{"id": "hamza", "position": "center", "expression": "determined"}],
                output_dir=Path(tmpdir),
            )
            assert result.success is False
            assert "not reachable" in result.error

    def test_build_image_workflow_uses_flux_nodes(self) -> None:
        """_build_image_workflow uses FLUX node graph."""
        engine = ComfyUIVisualEngine(base_url="http://127.0.0.1:9999")
        req = VisualRequest(id="test", prompt="test prompt", seed=42)
        workflow = engine._build_image_workflow(req)

        assert workflow["1"]["class_type"] == "UNETLoader"
        assert workflow["2"]["class_type"] == "DualCLIPLoader"
        assert workflow["2"]["inputs"]["type"] == "flux"
        assert workflow["4"]["class_type"] == "CLIPTextEncodeFlux"
        assert workflow["5"]["class_type"] == "FluxGuidance"
        assert workflow["7"]["inputs"]["cfg"] == 1.0
        assert workflow["7"]["inputs"]["sampler_name"] == "euler"
        assert workflow["3"]["inputs"]["vae_name"] == "ae.safetensors"

    def test_build_image_workflow_uses_request_prompt(self) -> None:
        """_build_image_workflow passes request prompt to CLIPTextEncodeFlux."""
        engine = ComfyUIVisualEngine(base_url="http://127.0.0.1:9999")
        req = VisualRequest(id="test", prompt="my custom prompt", seed=42)
        workflow = engine._build_image_workflow(req)

        assert workflow["4"]["inputs"]["clip_l"] == "my custom prompt"
        assert workflow["4"]["inputs"]["t5xxl"] == "my custom prompt"


class TestBaseVisualEngine:
    """ABC contract."""

    def test_cannot_instantiate(self) -> None:
        try:
            BaseVisualEngine()  # type: ignore[abstract]
            assert False, "Should have raised TypeError"
        except TypeError:
            pass
