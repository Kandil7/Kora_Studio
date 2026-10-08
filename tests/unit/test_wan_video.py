"""Tests for Wan 2.2 video generation engine."""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from pathlib import Path

from kora.engines.wan_video import (
    VideoGenConfig,
    VideoGenMode,
    VideoGenProvider,
    VideoGenRequest,
    VideoGenResult,
    WanVideoEngine,
    PlaceholderVideoEngine,
)


class TestVideoGenConfig:
    def test_defaults(self):
        config = VideoGenConfig()
        assert config.provider == VideoGenProvider.COMFYUI
        assert config.model_path == "wan2.2_ti2v_5B_fp16.safetensors"
        assert config.comfyui_url == "http://localhost:8188"

    def test_custom(self):
        config = VideoGenConfig(
            provider=VideoGenProvider.WAN2VIDEO,
            model_path="custom_model.pt",
            comfyui_url="http://gpu-server:8188",
        )
        assert config.provider == VideoGenProvider.WAN2VIDEO
        assert config.model_path == "custom_model.pt"
        assert config.comfyui_url == "http://gpu-server:8188"


class TestVideoGenRequest:
    def test_defaults(self):
        request = VideoGenRequest(id="test", prompt="A cat")
        assert request.id == "test"
        assert request.prompt == "A cat"
        assert request.mode == VideoGenMode.TEXT_TO_VIDEO
        assert request.width == 832
        assert request.height == 480
        assert request.num_frames == 41
        assert request.fps == 24

    def test_i2v_mode(self):
        request = VideoGenRequest(
            id="test",
            prompt="A cat",
            mode=VideoGenMode.IMAGE_TO_VIDEO,
            input_image="/path/to/image.png",
        )
        assert request.mode == VideoGenMode.IMAGE_TO_VIDEO
        assert request.input_image == "/path/to/image.png"


class TestVideoGenResult:
    def test_empty(self):
        result = VideoGenResult(request_id="test")
        assert result.request_id == "test"
        assert result.success is False
        assert result.output_path is None

    def test_success(self):
        result = VideoGenResult(
            request_id="test",
            output_path="/output/test.mp4",
            duration_seconds=5.0,
            success=True,
        )
        assert result.success is True
        assert result.output_path == "/output/test.mp4"


class TestWanVideoEngine:
    def test_init(self):
        engine = WanVideoEngine()
        assert engine._comfyui_url == "http://localhost:8188"

    def test_init_custom_config(self):
        config = VideoGenConfig(comfyui_url="http://custom:8188")
        engine = WanVideoEngine(config=config)
        assert engine._comfyui_url == "http://custom:8188"

    def test_build_workflow_t2v(self):
        config = VideoGenConfig()
        engine = WanVideoEngine(config=config)
        request = VideoGenRequest(
            id="test",
            prompt="A cat walking",
            width=832,
            height=480,
            num_frames=41,
            num_inference_steps=30,
            cfg_scale=5.0,
            seed=12345,
            fps=24,
        )
        workflow = engine._build_workflow(request)

        # Verify standard ComfyUI node types are used
        assert workflow["37"]["class_type"] == "UNETLoader"
        assert workflow["38"]["class_type"] == "CLIPLoader"
        assert workflow["39"]["class_type"] == "VAELoader"
        assert workflow["48"]["class_type"] == "ModelSamplingSD3"
        assert workflow["6"]["class_type"] == "CLIPTextEncode"
        assert workflow["7"]["class_type"] == "CLIPTextEncode"
        assert workflow["55"]["class_type"] == "Wan22ImageToVideoLatent"
        assert workflow["3"]["class_type"] == "KSampler"
        assert workflow["8"]["class_type"] == "VAEDecode"
        assert workflow["29"]["class_type"] == "CreateVideo"
        assert workflow["30"]["class_type"] == "SaveVideo"

        # Verify model file names
        assert workflow["37"]["inputs"]["unet_name"] == "wan2.2_ti2v_5B_fp16.safetensors"
        assert workflow["38"]["inputs"]["clip_name"] == "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
        assert workflow["39"]["inputs"]["vae_name"] == "wan2.2_vae.safetensors"

        # Verify CLIP type
        assert workflow["38"]["inputs"]["type"] == "wan"

        # Verify ModelSamplingSD3 shift
        assert workflow["48"]["inputs"]["shift"] == 8.0

        # Verify KSampler settings
        assert workflow["3"]["inputs"]["steps"] == 30
        assert workflow["3"]["inputs"]["cfg"] == 5.0
        assert workflow["3"]["inputs"]["seed"] == 12345
        assert workflow["3"]["inputs"]["sampler_name"] == "uni_pc"
        assert workflow["3"]["inputs"]["scheduler"] == "simple"

        # Verify latent dimensions
        assert workflow["55"]["inputs"]["width"] == 832
        assert workflow["55"]["inputs"]["height"] == 480
        # Wan22ImageToVideoLatent expects the frame count (snapped to 4n+1);
        # 41 frames -> length 41 (it compresses to 11 latent frames internally).
        assert workflow["55"]["inputs"]["length"] == 41

        # Verify prompt
        assert workflow["6"]["inputs"]["text"] == "A cat walking"

        # Verify node connections
        assert workflow["48"]["inputs"]["model"] == ["37", 0]
        assert workflow["3"]["inputs"]["model"] == ["48", 0]
        assert workflow["3"]["inputs"]["positive"] == ["6", 0]
        assert workflow["3"]["inputs"]["negative"] == ["7", 0]
        assert workflow["3"]["inputs"]["latent_image"] == ["55", 0]
        assert workflow["8"]["inputs"]["samples"] == ["3", 0]
        assert workflow["8"]["inputs"]["vae"] == ["39", 0]

    def test_build_workflow_i2v(self):
        config = VideoGenConfig()
        engine = WanVideoEngine(config=config)
        request = VideoGenRequest(
            id="test",
            prompt="A cat walking",
            mode=VideoGenMode.IMAGE_TO_VIDEO,
            input_image="/path/to/image.png",
            num_frames=41,
        )
        with patch.object(engine, "_upload_image", return_value="image.png"):
            workflow = engine._build_workflow(request)
        assert workflow["6"]["inputs"]["text"] == "A cat walking"
        assert workflow["55"]["inputs"]["length"] == 41
        # Reference image must feed the node's start_image input (the only
        # image input it accepts); a wrong name silently drops the image.
        assert workflow["100"]["class_type"] == "LoadImage"
        assert workflow["100"]["inputs"]["image"] == "image.png"
        assert workflow["55"]["inputs"]["start_image"] == ["100", 0]
        assert "image" not in workflow["55"]["inputs"]

    def test_build_workflow_custom_model(self):
        config = VideoGenConfig(model_path="custom_model.safetensors")
        engine = WanVideoEngine(config=config)
        request = VideoGenRequest(id="test", prompt="test")
        workflow = engine._build_workflow(request)
        assert workflow["37"]["inputs"]["unet_name"] == "custom_model.safetensors"

    def test_check_health_no_comfyui(self):
        config = VideoGenConfig(comfyui_url="http://localhost:9999")
        engine = WanVideoEngine(config=config)
        assert engine.check_health() is False

    def test_generate_video_no_comfyui(self):
        config = VideoGenConfig(comfyui_url="http://localhost:9999")
        engine = WanVideoEngine(config=config)
        request = VideoGenRequest(id="test", prompt="A cat")
        result = engine.generate_video(request)
        assert result.success is False
        assert "ComfyUI not reachable" in result.error

    def test_negative_prompt(self):
        config = VideoGenConfig()
        engine = WanVideoEngine(config=config)
        request = VideoGenRequest(
            id="test",
            prompt="A cat",
            negative_prompt="blurry, low quality",
        )
        workflow = engine._build_workflow(request)
        assert workflow["7"]["inputs"]["text"] == "blurry, low quality"


class TestPlaceholderVideoEngine:
    def test_check_health(self):
        engine = PlaceholderVideoEngine()
        assert engine.check_health() is True

    def test_generate_video(self):
        engine = PlaceholderVideoEngine()
        request = VideoGenRequest(id="test", prompt="A cat")
        result = engine.generate_video(request)
        assert result.success is True
        assert result.output_path is not None

    def test_generate_scene_videos(self):
        engine = PlaceholderVideoEngine()
        requests = [
            VideoGenRequest(id="scene1", prompt="Scene 1"),
            VideoGenRequest(id="scene2", prompt="Scene 2"),
        ]
        results = engine.generate_scene_videos(requests, Path("output"))
        assert len(results) == 2
