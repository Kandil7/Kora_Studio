"""Wan 2.2 video generation engine — text-to-video and image-to-video.

Uses ComfyUI with Wan 2.2 workflows for video generation.
Requires: ComfyUI running with Wan 2.2 model loaded, NVIDIA GPU with 11+ GB VRAM.

Reference: docs/09-runtime-flows.md, docs/08-domain-model.md
ComfyUI examples: https://comfyanonymous.github.io/ComfyUI_examples/wan22/
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel


class VideoGenProvider(StrEnum):
    """Supported video generation providers."""

    WAN2VIDEO = "wan2video"
    COMFYUI = "comfyui"
    CUSTOM = "custom"


class VideoGenMode(StrEnum):
    """Video generation modes."""

    TEXT_TO_VIDEO = "t2v"
    IMAGE_TO_VIDEO = "i2v"


class VideoGenRequest(BaseModel):
    """Request to generate a video clip."""

    id: str
    prompt: str
    negative_prompt: str = ""
    mode: VideoGenMode = VideoGenMode.TEXT_TO_VIDEO
    input_image: str | None = None  # Path to input image for I2V mode
    width: int = 832
    height: int = 480
    num_frames: int = 41  # 41 frames at 24fps ≈ 1.7s; 81 frames ≈ 3.4s
    num_inference_steps: int = 30
    cfg_scale: float = 5.0
    seed: int = 42
    fps: int = 24
    output_path: str | None = None


class VideoGenResult(BaseModel):
    """Result of video generation."""

    request_id: str
    output_path: str | None = None
    duration_seconds: float = 0.0
    generation_time: float = 0.0
    provider: VideoGenProvider = VideoGenProvider.WAN2VIDEO
    success: bool = False
    error: str = ""


class VideoGenConfig(BaseModel):
    """Configuration for video generation."""

    provider: VideoGenProvider = VideoGenProvider.COMFYUI
    model_path: str = "wan2.2_ti2v_5B_fp16.safetensors"
    device: str = "cuda"
    use_fp16: bool = True
    low_vram_mode: bool = True
    output_dir: str = "projects/.kora/outputs"
    default_width: int = 832
    default_height: int = 480
    default_frames: int = 41
    default_fps: int = 24
    default_steps: int = 30
    comfyui_url: str = "http://localhost:8188"


class BaseVideoGenEngine(ABC):
    """Abstract base for video generation backends."""

    @abstractmethod
    def generate_video(self, request: VideoGenRequest) -> VideoGenResult:
        """Generate a video clip from a prompt (and optional image)."""

    @abstractmethod
    def generate_scene_videos(
        self, requests: list[VideoGenRequest], output_dir: Path
    ) -> list[VideoGenResult]:
        """Generate video clips for multiple scenes."""

    @abstractmethod
    def check_health(self) -> bool:
        """Check if the video generation backend is available."""


class WanVideoEngine(BaseVideoGenEngine):
    """Wan 2.2 TI2V video generation engine.

    Uses ComfyUI with the official Wan 2.2 5B workflow.
    Requires ComfyUI running with Wan 2.2 models installed.

    Required model files:
    - ComfyUI/models/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors
    - ComfyUI/models/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors
    - ComfyUI/models/vae/wan2.2_vae.safetensors

    VRAM usage:
    - Wan 2.2 TI2V 5B: ~11 GB VRAM
    - RTX 5000 16GB: fits with room for other tasks

    Resolution support:
    - 480p: 832x480 (recommended for 16GB VRAM)
    - 720p: 1280x704 (tight fit, may need lower frame count)
    """

    def __init__(self, config: VideoGenConfig | None = None) -> None:
        self._config = config or VideoGenConfig()
        self._comfyui_url = self._config.comfyui_url

    def check_health(self) -> bool:
        """Check if ComfyUI is reachable and has Wan 2.2 nodes."""
        import httpx

        try:
            r = httpx.get(f"{self._comfyui_url}/system_stats", timeout=5.0)
            if r.status_code == 200:
                r2 = httpx.get(f"{self._comfyui_url}/object_info", timeout=5.0)
                if r2.status_code == 200:
                    nodes = r2.json()
                    # Wan 2.2 nodes: WanImageToVideo, Wan22ImageToVideoLatent, etc.
                    return any("Wan" in node for node in nodes.keys())
        except (httpx.ConnectError, httpx.TimeoutException):
            pass
        return False

    def generate_video(self, request: VideoGenRequest) -> VideoGenResult:
        """Generate a video clip using ComfyUI with Wan 2.2 workflow."""
        import time

        import httpx

        if not self.check_health():
            return VideoGenResult(
                request_id=request.id,
                success=False,
                error="ComfyUI not reachable or Wan 2.2 nodes not loaded",
            )

        workflow = self._build_workflow(request)

        try:
            start = time.time()
            r = httpx.post(
                f"{self._comfyui_url}/prompt",
                json={"prompt": workflow},
                timeout=600.0,
            )

            if r.status_code == 200:
                data = r.json()
                prompt_id = data.get("prompt_id")

                if prompt_id:
                    result = self._wait_for_completion(prompt_id, timeout=600.0)
                    if result:
                        if request.output_path:
                            output_path = Path(request.output_path)
                        else:
                            output_dir = Path(self._config.output_dir)
                            output_dir.mkdir(parents=True, exist_ok=True)
                            output_path = output_dir / f"{request.id}.mp4"
                        self._download_video(result, output_path)

                        duration = request.num_frames / request.fps if request.fps > 0 else 5.0
                        return VideoGenResult(
                            request_id=request.id,
                            output_path=str(output_path),
                            duration_seconds=duration,
                            generation_time=time.time() - start,
                            provider=VideoGenProvider.COMFYUI,
                            success=True,
                        )

            return VideoGenResult(
                request_id=request.id,
                success=False,
                error=f"ComfyUI API error: {r.status_code}",
            )
        except Exception as e:
            return VideoGenResult(
                request_id=request.id,
                success=False,
                error=str(e),
            )

    def generate_scene_videos(
        self, requests: list[VideoGenRequest], output_dir: Path
    ) -> list[VideoGenResult]:
        """Generate video clips for multiple scenes sequentially."""
        results = []
        for request in requests:
            request.output_path = str(output_dir / f"{request.id}.mp4")
            result = self.generate_video(request)
            results.append(result)
        return results

    def _build_workflow(self, request: VideoGenRequest) -> dict:
        """Build ComfyUI workflow for Wan 2.2 video generation.

        Supports both Text-to-Video (T2V) and Image-to-Video (I2V):
        - T2V: Empty latent, motion from prompt only
        - I2V: LoadImage -> Wan22ImageToVideoLatent with reference image

        Workflow: UNETLoader -> ModelSamplingSD3 -> KSampler -> VAEDecode ->
        CreateVideo -> SaveVideo
        Reference: https://comfyanonymous.github.io/ComfyUI_examples/wan22/
        """
        import random

        seed = request.seed if request.seed != 42 else random.randint(0, 2**32)
        # Wan22ImageToVideoLatent expects a frame count and compresses it
        # internally (latent_frames = ((length - 1) // 4) + 1), so pass the
        # requested frame count snapped to the required 4n+1 shape.
        length = ((request.num_frames - 1) // 4) * 4 + 1

        is_i2v = request.mode == VideoGenMode.IMAGE_TO_VIDEO and request.input_image

        if is_i2v:
            return self._build_i2v_workflow(request, seed, length)
        return self._build_t2v_workflow(request, seed, length)

    def _build_t2v_workflow(self, request: VideoGenRequest, seed: int, length: int) -> dict:
        """Build Text-to-Video workflow (no input image)."""
        return {
            "37": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": self._config.model_path,
                    "weight_dtype": "default",
                },
            },
            "38": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                    "type": "wan",
                    "device": "default",
                },
            },
            "39": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": "wan2.2_vae.safetensors"},
            },
            "48": {
                "class_type": "ModelSamplingSD3",
                "inputs": {"model": ["37", 0], "shift": 8.0},
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {"text": request.prompt, "clip": ["38", 0]},
            },
            "7": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": request.negative_prompt or "low quality, blurry, distorted",
                    "clip": ["38", 0],
                },
            },
            "55": {
                "class_type": "Wan22ImageToVideoLatent",
                "inputs": {
                    "vae": ["39", 0],
                    "width": request.width,
                    "height": request.height,
                    "length": length,
                    "batch_size": 1,
                },
            },
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["48", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["55", 0],
                    "seed": seed,
                    "steps": request.num_inference_steps,
                    "cfg": request.cfg_scale,
                    "sampler_name": "uni_pc",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["3", 0], "vae": ["39", 0]},
            },
            "29": {
                "class_type": "CreateVideo",
                "inputs": {"images": ["8", 0], "fps": float(request.fps)},
            },
            "30": {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["29", 0],
                    "filename_prefix": request.id,
                    "format": "mp4",
                },
            },
        }

    def _build_i2v_workflow(self, request: VideoGenRequest, seed: int, length: int) -> dict:
        """Build Image-to-Video workflow with input image as reference frame.

        Uploads the input image to ComfyUI, then feeds it into
        Wan22ImageToVideoLatent as the starting frame. The model
        generates motion from the reference image + prompt.
        """
        # Upload image to ComfyUI first
        image_filename = self._upload_image(request.input_image)
        if not image_filename:
            # Fallback to T2V if image upload fails
            return self._build_t2v_workflow(request, seed, length)

        return {
            # Load reference image
            "100": {
                "class_type": "LoadImage",
                "inputs": {"image": image_filename},
            },
            "37": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": self._config.model_path,
                    "weight_dtype": "default",
                },
            },
            "38": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                    "type": "wan",
                    "device": "default",
                },
            },
            "39": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": "wan2.2_vae.safetensors"},
            },
            "48": {
                "class_type": "ModelSamplingSD3",
                "inputs": {"model": ["37", 0], "shift": 8.0},
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {"text": request.prompt, "clip": ["38", 0]},
            },
            "7": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": request.negative_prompt or "low quality, blurry, distorted",
                    "clip": ["38", 0],
                },
            },
            # Wan22ImageToVideoLatent with reference image
            "55": {
                "class_type": "Wan22ImageToVideoLatent",
                "inputs": {
                    "vae": ["39", 0],
                    "start_image": ["100", 0],  # reference frame from loaded image
                    "width": request.width,
                    "height": request.height,
                    "length": length,
                    "batch_size": 1,
                },
            },
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["48", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["55", 0],
                    "seed": seed,
                    "steps": request.num_inference_steps,
                    "cfg": request.cfg_scale,
                    "sampler_name": "uni_pc",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["3", 0], "vae": ["39", 0]},
            },
            "29": {
                "class_type": "CreateVideo",
                "inputs": {"images": ["8", 0], "fps": float(request.fps)},
            },
            "30": {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["29", 0],
                    "filename_prefix": request.id,
                    "format": "mp4",
                },
            },
        }

    def _upload_image(self, image_path: str) -> str | None:
        """Upload an image to ComfyUI's input directory.

        Returns the filename to use in LoadImage node, or None on failure.
        """
        import httpx

        path = Path(image_path)
        if not path.exists():
            return None

        try:
            with open(path, "rb") as f:
                files = {"image": (path.name, f, "image/png")}
                data = {"overwrite": "true"}
                r = httpx.post(
                    f"{self._comfyui_url}/upload/image",
                    files=files,
                    data=data,
                    timeout=30.0,
                )
                if r.status_code == 200:
                    result = r.json()
                    return result.get("name", path.name)
        except Exception:
            pass
        return None

    def _wait_for_completion(self, prompt_id: str, timeout: float = 600.0) -> dict | None:
        """Wait for ComfyUI workflow completion."""
        import time

        import httpx

        start = time.time()
        while time.time() - start < timeout:
            try:
                r = httpx.get(f"{self._comfyui_url}/history/{prompt_id}", timeout=5.0)
                if r.status_code == 200:
                    data = r.json()
                    if prompt_id in data:
                        outputs = data[prompt_id].get("outputs", {})
                        for node_id, node_output in outputs.items():
                            for key in ("gifs", "videos", "images"):
                                if key in node_output:
                                    items = node_output[key]
                                    return (
                                        items[0]
                                        if isinstance(items, list) and items
                                        else node_output
                                    )
            except Exception:
                pass
            time.sleep(2.0)
        return None

    def _download_video(self, video_info: dict, output_path: Path) -> bool:
        """Download video/animation from ComfyUI."""
        import httpx

        filename = video_info.get("filename", "")
        subfolder = video_info.get("subfolder", "")
        video_type = video_info.get("type", "output")

        params = {"filename": filename, "subfolder": subfolder, "type": video_type}
        try:
            r = httpx.get(f"{self._comfyui_url}/view", params=params, timeout=60.0)
            if r.status_code == 200:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(r.content)
                return True
        except Exception:
            pass
        return False


class PlaceholderVideoEngine(BaseVideoGenEngine):
    """Placeholder video engine for testing."""

    def check_health(self) -> bool:
        return True

    def generate_video(self, request: VideoGenRequest) -> VideoGenResult:
        output_dir = Path(
            self._config.output_dir if hasattr(self, "_config") else "projects/.kora/outputs"
        )
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"{request.id}.mp4"
        path.write_bytes(b"")
        return VideoGenResult(
            request_id=request.id,
            output_path=str(path),
            success=True,
        )

    def generate_scene_videos(
        self, requests: list[VideoGenRequest], output_dir: Path
    ) -> list[VideoGenResult]:
        return [self.generate_video(r) for r in requests]
