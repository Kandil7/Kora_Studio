"""Integration tests for ComfyUI visual generation.

Requires ComfyUI running on localhost:8188.
Run with: pytest tests/integration/test_comfyui_live.py --run-live -v
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from kora.engines.visual import ComfyUIVisualEngine, VisualRequest, WorkflowRunRequest
from kora.providers.comfyui import ComfyUIProvider


pytestmark = pytest.mark.live


@pytest.fixture
def comfyui_provider():
    """ComfyUI provider (requires running server)."""
    return ComfyUIProvider()


@pytest.fixture
def comfyui_engine():
    """ComfyUI visual engine (requires running server)."""
    return ComfyUIVisualEngine()


class TestComfyUILiveHealth:
    """Live health check tests."""

    def test_provider_health(self, comfyui_provider):
        """Provider reports ComfyUI status."""
        health = comfyui_provider.health_check()
        assert health.available is True, f"ComfyUI not available: {health.detail}"
        assert "Connected" in health.detail

    def test_engine_health(self, comfyui_engine):
        """Engine can reach ComfyUI."""
        assert comfyui_engine._check_health() is True

    def test_system_stats(self, comfyui_provider):
        """System stats return valid data."""
        import httpx

        r = httpx.get("http://localhost:8188/system_stats", timeout=5.0)
        assert r.status_code == 200
        data = r.json()
        assert "system" in data
        assert "devices" in data
        # Check GPU is available
        devices = data["devices"]
        assert len(devices) > 0, "No GPU devices found"
        cuda_devices = [d for d in devices if d.get("type") == "cuda"]
        assert len(cuda_devices) > 0, "No CUDA devices found"


class TestComfyUILiveWorkflow:
    """Live workflow structure tests (no model needed)."""

    def test_workflow_loads(self, comfyui_engine):
        """Workflow JSON files are valid."""
        workflow_dir = Path("examples/workflows")
        for wf_file in workflow_dir.glob("*.json"):
            with open(wf_file) as f:
                data = json.load(f)
            assert "nodes" in data or "1" in data, f"Invalid workflow: {wf_file}"

    def test_build_image_workflow_structure(self, comfyui_engine):
        """Generated workflow has correct Flux nodes."""
        req = VisualRequest(id="test", prompt="test image", seed=42)
        workflow = comfyui_engine._build_image_workflow(req)

        # Check required nodes exist
        assert "1" in workflow  # UNETLoader
        assert "2" in workflow  # DualCLIPLoader
        assert "3" in workflow  # VAELoader
        assert "4" in workflow  # CLIPTextEncodeFlux
        assert "5" in workflow  # FluxGuidance
        assert "6" in workflow  # EmptyLatentImage
        assert "7" in workflow  # KSampler
        assert "8" in workflow  # VAEDecode
        assert "9" in workflow  # SaveImage

        # Check node types
        assert workflow["1"]["class_type"] == "UNETLoader"
        assert workflow["2"]["class_type"] == "DualCLIPLoader"
        assert workflow["3"]["class_type"] == "VAELoader"
        assert workflow["4"]["class_type"] == "CLIPTextEncodeFlux"
        assert workflow["5"]["class_type"] == "FluxGuidance"
        assert workflow["6"]["class_type"] == "EmptyLatentImage"
        assert workflow["7"]["class_type"] == "KSampler"
        assert workflow["8"]["class_type"] == "VAEDecode"
        assert workflow["9"]["class_type"] == "SaveImage"

        # Check prompt is set
        assert workflow["4"]["inputs"]["clip_l"] == "test image"
        assert workflow["4"]["inputs"]["t5xxl"] == "test image"

        # Check seed
        assert workflow["7"]["inputs"]["seed"] == 42

    def test_build_qwen_workflow_structure(self, comfyui_engine):
        """Qwen-Image 2.1 workflow has correct nodes and local model files."""
        workflow = comfyui_engine.build_qwen_workflow(prompt="test image", seed=42)

        assert workflow["1"]["class_type"] == "UNETLoader"
        assert workflow["1"]["inputs"]["unet_name"] == "qwen_image_2.1_int8_convrot.safetensors"
        assert workflow["2"]["class_type"] == "CLIPLoader"
        assert workflow["2"]["inputs"]["type"] == "qwen_image"
        assert workflow["3"]["class_type"] == "VAELoader"
        assert workflow["6"]["class_type"] == "ModelSamplingAuraFlow"
        assert workflow["8"]["class_type"] == "KSampler"
        assert workflow["8"]["inputs"]["seed"] == 42
        assert workflow["10"]["class_type"] == "SaveImage"

    def test_workflow_api_format(self, comfyui_engine):
        """Workflow is in ComfyUI API format (dict with string keys)."""
        req = VisualRequest(id="test", prompt="test")
        workflow = comfyui_engine._build_image_workflow(req)

        # All keys should be strings
        for key in workflow:
            assert isinstance(key, str), f"Key {key} is not a string"

        # Each node should have class_type and inputs
        for node_id, node in workflow.items():
            assert "class_type" in node, f"Node {node_id} missing class_type"
            assert "inputs" in node, f"Node {node_id} missing inputs"


class TestComfyUILiveNodes:
    """Test available ComfyUI nodes."""

    def test_object_info_available(self, comfyui_provider):
        """object_info endpoint returns nodes."""
        import httpx

        r = httpx.get("http://localhost:8188/object_info", timeout=10.0)
        assert r.status_code == 200
        data = r.json()

        # Check required Flux nodes exist
        required_nodes = [
            "CheckpointLoaderSimple",
            "CLIPTextEncode",
            "FluxGuidance",
            "BasicGuider",
            "BasicScheduler",
            "SamplerCustomAdvanced",
            "RandomNoise",
            "KSamplerSelect",
            "EmptyLatentImage",
            "VAEDecode",
            "SaveImage",
        ]
        for node in required_nodes:
            assert node in data, f"Required node {node} not found in ComfyUI"


class TestComfyUILiveModel:
    """Tests that require a model to be loaded.

    These tests will fail if flux1-dev-fp8.safetensors is not downloaded.
    Run: hf download Comfy-Org/flux1-dev flux1-dev-fp8.safetensors --local-dir D:\AI\ComfyUI\models\checkpoints
    """

    def test_model_exists(self):
        """Check if Flux model file exists."""
        model_path = Path("D:/AI/ComfyUI/models/checkpoints/flux1-dev-fp8.safetensors")
        if not model_path.exists():
            pytest.skip(
                "Flux model not downloaded yet. Run: hf download Comfy-Org/flux1-dev flux1-dev-fp8.safetensors --local-dir D:/AI/ComfyUI/models/checkpoints"
            )
        assert model_path.stat().st_size > 1_000_000_000, "Model file too small"

    @pytest.mark.skipif(
        not Path("D:/AI/ComfyUI/models/checkpoints/flux1-dev-fp8.safetensors").exists(),
        reason="Flux model not downloaded",
    )
    def test_generate_image(self, comfyui_engine):
        """Generate a test image (requires model)."""
        req = VisualRequest(
            id="integration_test",
            prompt="a simple red circle on white background",
            width=512,
            height=512,
            steps=4,
            seed=42,
        )
        output_dir = Path("projects/.kora/outputs/integration_test")
        result = comfyui_engine.generate_image(req, output_dir)

        assert result.success is True, f"Generation failed: {result.error}"
        assert result.output_path is not None
        assert Path(result.output_path).exists()
        assert result.generation_time > 0
