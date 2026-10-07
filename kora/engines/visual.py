"""Visual engine — image/video generation for episode scenes.

Reference: docs/09-runtime-flows.md, docs/08-domain-model.md
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class VisualProvider(StrEnum):
    """Supported visual generation providers."""

    COMFYUI = "comfyui"
    STABLE_DIFFUSION = "stable-diffusion"
    CUSTOM = "custom"


class ImageStyle(StrEnum):
    """Image generation styles matching Kory bible."""

    CARTOON = "cartoon"
    REALISTIC = "realistic"
    ANIME = "anime"
    PIXEL = "pixel"


class VisualRequest(BaseModel):
    """Request to generate a visual asset."""

    id: str
    prompt: str
    negative_prompt: str = ""
    style: ImageStyle = ImageStyle.CARTOON
    width: int = 1920
    height: int = 1080
    steps: int = 30
    cfg_scale: float = 7.0
    seed: int | None = None
    character_id: str | None = None
    scene_id: str | None = None


class VisualResult(BaseModel):
    """Result of visual generation."""

    request_id: str
    output_path: str | None = None
    seed_used: int = 0
    generation_time: float = 0.0
    provider: VisualProvider = VisualProvider.COMFYUI
    success: bool = False
    error: str = ""


class WorkflowRunRequest(BaseModel):
    """Request to run a ComfyUI workflow."""

    workflow_id: str
    prompt: str = ""
    parameters: dict = Field(default_factory=dict)
    input_images: list[str] = Field(default_factory=list)
    output_dir: str = "projects/.kora/outputs"


class WorkflowRunResult(BaseModel):
    """Result of a ComfyUI workflow run."""

    workflow_id: str
    output_files: list[str] = Field(default_factory=list)
    execution_time: float = 0.0
    success: bool = False
    error: str = ""


class BaseVisualEngine(ABC):
    """Abstract base for visual generation backends."""

    @abstractmethod
    def generate_image(self, request: VisualRequest, output_dir: Path) -> VisualResult:
        """Generate a single image from a prompt."""

    @abstractmethod
    def generate_scene_images(
        self, requests: list[VisualRequest], output_dir: Path
    ) -> list[VisualResult]:
        """Generate images for multiple scenes in a sequence."""

    @abstractmethod
    def run_workflow(self, request: WorkflowRunRequest) -> WorkflowRunResult:
        """Run a ComfyUI or other workflow by ID."""


class ComfyUIVisualEngine(BaseVisualEngine):
    """ComfyUI visual engine — wires to ComfyUI API.

    Requires ComfyUI running on base_url.
    FP8 workflows for RTX 5000 16GB (Turing sm_75).
    """

    def __init__(self, base_url: str | None = None) -> None:
        if base_url is None:
            from kora.core.installer import KoraConfig

            base_url = KoraConfig.load().comfyui_url
        self._base_url = base_url

    def _check_health(self) -> bool:
        """Check if ComfyUI is reachable."""
        import httpx

        try:
            r = httpx.get(f"{self._base_url}/system_stats", timeout=5.0)
            return r.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException):
            return False

    def generate_image(self, request: VisualRequest, output_dir: Path) -> VisualResult:
        import time

        import httpx

        if not self._check_health():
            return VisualResult(
                request_id=request.id,
                success=False,
                error="ComfyUI not reachable at " + self._base_url,
            )

        workflow = self._build_image_workflow(request)

        try:
            start = time.time()
            r = httpx.post(
                f"{self._base_url}/prompt",
                json={"prompt": workflow},
                timeout=120.0,
            )

            if r.status_code == 200:
                data = r.json()
                prompt_id = data.get("prompt_id")

                if prompt_id:
                    result = self._wait_for_completion(prompt_id, timeout=120.0)
                    if result:
                        output_path = output_dir / f"{request.id}.png"
                        output_dir.mkdir(parents=True, exist_ok=True)
                        if not self._download_image(result, output_path):
                            return VisualResult(
                                request_id=request.id,
                                success=False,
                                error="Generation completed but image download failed",
                            )
                        return VisualResult(
                            request_id=request.id,
                            output_path=str(output_path),
                            seed_used=workflow.get("seed", 0),
                            generation_time=time.time() - start,
                            success=True,
                        )

            return VisualResult(
                request_id=request.id,
                success=False,
                error=f"ComfyUI API error: {r.status_code}",
            )
        except Exception as e:
            return VisualResult(
                request_id=request.id,
                success=False,
                error=str(e),
            )

    def generate_scene_images(
        self, requests: list[VisualRequest], output_dir: Path
    ) -> list[VisualResult]:
        return [self.generate_image(r, output_dir) for r in requests]

    def run_workflow(self, request: WorkflowRunRequest) -> WorkflowRunResult:
        import time

        import httpx

        if not self._check_health():
            return WorkflowRunResult(
                workflow_id=request.workflow_id,
                success=False,
                error="ComfyUI not reachable",
            )

        try:
            workflow = self._load_workflow(request.workflow_id)
            if request.parameters:
                workflow.update(request.parameters)

            start = time.time()
            r = httpx.post(
                f"{self._base_url}/prompt",
                json={"prompt": workflow},
                timeout=120.0,
            )

            if r.status_code == 200:
                data = r.json()
                prompt_id = data.get("prompt_id")

                if prompt_id:
                    result = self._wait_for_completion(prompt_id, timeout=120.0)
                    if result:
                        output_dir = Path(request.output_dir)
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_files = []
                        for img_info in result.get("images", []):
                            filename = img_info.get("filename", "output.png")
                            output_path = output_dir / filename
                            if not self._download_image(img_info, output_path):
                                return WorkflowRunResult(
                                    workflow_id=request.workflow_id,
                                    output_files=output_files,
                                    success=False,
                                    error="Generation completed but image download failed",
                                )
                            output_files.append(str(output_path))

                        return WorkflowRunResult(
                            workflow_id=request.workflow_id,
                            output_files=output_files,
                            execution_time=time.time() - start,
                            success=True,
                        )

            return WorkflowRunResult(
                workflow_id=request.workflow_id,
                success=False,
                error=f"ComfyUI API error: {r.status_code}",
            )
        except Exception as e:
            return WorkflowRunResult(
                workflow_id=request.workflow_id,
                success=False,
                error=str(e),
            )

    def _build_image_workflow(self, request: VisualRequest) -> dict:
        """Build ComfyUI API workflow for FLUX FP8 image generation.

        Uses separate model loading: UNETLoader + DualCLIPLoader + CLIPTextEncodeFlux.
        FLUX uses cfg=1.0 (FluxGuidance node handles prompt adherence).
        """
        import random

        seed = request.seed if request.seed is not None else random.randint(0, 2**32)
        return {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": "flux1-dev-fp8.safetensors",
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "DualCLIPLoader",
                "inputs": {
                    "clip_name1": "clip_l.safetensors",
                    "clip_name2": "t5xxl_fp8_e4m3fn.safetensors",
                    "type": "flux",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": "ae.safetensors",
                },
            },
            "4": {
                "class_type": "CLIPTextEncodeFlux",
                "inputs": {
                    "clip": ["2", 0],
                    "clip_l": request.prompt,
                    "t5xxl": request.prompt,
                    "guidance": request.cfg_scale,
                },
            },
            "5": {
                "class_type": "FluxGuidance",
                "inputs": {
                    "conditioning": ["4", 0],
                    "guidance": request.cfg_scale,
                },
            },
            "6": {
                "class_type": "EmptyLatentImage",
                "inputs": {
                    "width": request.width,
                    "height": request.height,
                    "batch_size": 1,
                },
            },
            "7": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["1", 0],
                    "positive": ["5", 0],
                    "negative": ["5", 0],
                    "latent_image": ["6", 0],
                    "seed": seed,
                    "steps": request.steps,
                    "cfg": 1.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                },
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["7", 0],
                    "vae": ["3", 0],
                },
            },
            "9": {
                "class_type": "SaveImage",
                "inputs": {
                    "images": ["8", 0],
                    "filename_prefix": request.id,
                },
            },
        }

    def _wait_for_completion(self, prompt_id: str, timeout: float = 120.0) -> dict | None:
        """Wait for ComfyUI workflow completion."""
        import time

        import httpx

        start = time.time()
        while time.time() - start < timeout:
            try:
                r = httpx.get(f"{self._base_url}/history/{prompt_id}", timeout=5.0)
                if r.status_code == 200:
                    data = r.json()
                    if prompt_id in data:
                        outputs = data[prompt_id].get("outputs", {})
                        for node_id, node_output in outputs.items():
                            if "images" in node_output:
                                return node_output
            except Exception:
                pass
            time.sleep(1.0)
        return None

    def _download_image(self, image_info: dict, output_path: Path) -> bool:
        """Download image from ComfyUI with retries (server can 400 transiently)."""
        import time

        import httpx

        filename = image_info.get("filename", "")
        subfolder = image_info.get("subfolder", "")
        img_type = image_info.get("type", "output")

        params = {"filename": filename, "subfolder": subfolder, "type": img_type}
        for attempt in range(5):
            try:
                r = httpx.get(f"{self._base_url}/view", params=params, timeout=30.0)
                if r.status_code == 200:
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    output_path.write_bytes(r.content)
                    return True
            except Exception:
                pass
            time.sleep(1.0 * (attempt + 1))
        return False

    def _load_workflow(self, workflow_id: str) -> dict:
        """Load workflow from file."""
        import json

        workflow_path = Path(f"workflows/{workflow_id}.json")
        if workflow_path.exists():
            with open(workflow_path) as f:
                return json.load(f)
        return {}

    # ── PromptEngine Integration ─────────────────────────────────────────────

    def generate_keyframe(
        self,
        character_id: str,
        expression: str = "neutral",
        width: int = 1024,
        height: int = 1024,
        steps: int = 20,
        guidance: float = 3.5,
        seed: int | None = None,
        output_dir: Path | None = None,
    ) -> VisualResult:
        """Generate a character keyframe using PromptEngine.

        Uses PromptEngine to build optimized prompt and workflow.
        """
        from kora.engines.prompt_engine import PromptEngine

        if output_dir is None:
            output_dir = Path("output/assets/characters") / character_id
        output_dir.mkdir(parents=True, exist_ok=True)

        engine = PromptEngine()
        workflow = engine.build_flux_keyframe_workflow(
            character_id=character_id,
            expression=expression,
            width=width,
            height=height,
            steps=steps,
            guidance=guidance,
            seed=seed,
        )

        return self._execute_workflow(workflow, f"{character_id}_keyframe_{expression}", output_dir)

    def generate_expression_sheet(
        self,
        character_id: str,
        expressions: list[str] | None = None,
        width: int = 1024,
        height: int = 1024,
        steps: int = 20,
        guidance: float = 3.5,
        output_dir: Path | None = None,
    ) -> list[VisualResult]:
        """Generate expression sheet for a character using PromptEngine.

        Generates one image per expression.
        """
        from kora.engines.prompt_engine import PromptEngine

        if output_dir is None:
            output_dir = Path("output/assets/characters") / character_id / "expressions"
        output_dir.mkdir(parents=True, exist_ok=True)

        engine = PromptEngine()
        workflows = engine.build_flux_expression_sheet_workflow(
            character_id=character_id,
            expressions=expressions,
            width=width,
            height=height,
            steps=steps,
            guidance=guidance,
        )

        results = []
        for expr, workflow in workflows:
            result = self._execute_workflow(workflow, f"{character_id}_{expr}", output_dir)
            results.append(result)

        return results

    def generate_scene_still(
        self,
        scene_description: str,
        characters: list[dict[str, Any]],
        environment: str = "stadium",
        lighting: str = "stadium",
        time_of_day: str = "evening",
        universe: str = "prime",
        composition: str = "medium_shot",
        width: int = 832,
        height: int = 480,
        steps: int = 20,
        guidance: float = 3.5,
        seed: int | None = None,
        output_dir: Path | None = None,
        filename_prefix: str = "scene",
    ) -> VisualResult:
        """Generate a scene still using PromptEngine.

        Multi-character scene with optimized prompt.
        """
        import random as _random

        from kora.engines.prompt_engine import PromptEngine

        if output_dir is None:
            output_dir = Path("output/assets/scenes")
        output_dir.mkdir(parents=True, exist_ok=True)

        engine = PromptEngine()
        prompt = engine.generate_scene_prompt(
            scene_description=scene_description,
            characters=characters,
            environment=environment,
            lighting=lighting,
            time_of_day=time_of_day,
            universe=universe,
            composition=composition,
        )

        if seed is None:
            seed = _random.randint(0, 2**32)

        workflow = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {"unet_name": "flux1-dev-fp8.safetensors", "weight_dtype": "default"},
            },
            "2": {
                "class_type": "DualCLIPLoader",
                "inputs": {
                    "clip_name1": "clip_l.safetensors",
                    "clip_name2": "t5xxl_fp8_e4m3fn.safetensors",
                    "type": "flux",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": "ae.safetensors"},
            },
            "4": {
                "class_type": "CLIPTextEncodeFlux",
                "inputs": {
                    "clip": ["2", 0],
                    "clip_l": prompt,
                    "t5xxl": prompt,
                    "guidance": guidance,
                },
            },
            "5": {
                "class_type": "FluxGuidance",
                "inputs": {"conditioning": ["4", 0], "guidance": guidance},
            },
            "6": {
                "class_type": "EmptyLatentImage",
                "inputs": {"width": width, "height": height, "batch_size": 1},
            },
            "7": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["1", 0],
                    "positive": ["5", 0],
                    "negative": ["5", 0],
                    "latent_image": ["6", 0],
                    "seed": seed,
                    "steps": steps,
                    "cfg": 1.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                },
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["7", 0], "vae": ["3", 0]},
            },
            "9": {
                "class_type": "SaveImage",
                "inputs": {"images": ["8", 0], "filename_prefix": filename_prefix},
            },
        }

        return self._execute_workflow(workflow, filename_prefix, output_dir)

    # ── Qwen-Image 2.1 Integration ───────────────────────────────────────────

    @staticmethod
    def build_qwen_workflow(
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 576,
        steps: int = 50,
        cfg: float = 4.0,
        shift: float = 3.1,
        seed: int | None = None,
        filename_prefix: str = "qwen_still",
    ) -> dict:
        """Build ComfyUI API workflow for Qwen-Image 2.1 int8 T2I.

        Models: qwen_image_2.1_int8_convrot DiT + qwen3vl_8b_int8_convrot TE
        + qwen_image_2.1_vae_bf16 VAE (all pre-downloaded in ComfyUI models dir).
        """
        import random

        if seed is None:
            seed = random.randint(0, 2**32)
        return {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": "qwen_image_2.1_int8_convrot.safetensors",
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": "qwen3vl_8b_int8_convrot.safetensors",
                    "type": "qwen_image",
                    "device": "default",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"},
            },
            "4": {
                "class_type": "CLIPTextEncode",
                "inputs": {"clip": ["2", 0], "text": prompt},
            },
            "5": {
                "class_type": "CLIPTextEncode",
                "inputs": {"clip": ["2", 0], "text": negative_prompt},
            },
            "6": {
                "class_type": "ModelSamplingAuraFlow",
                "inputs": {"model": ["1", 0], "shift": shift},
            },
            "7": {
                "class_type": "EmptySD3LatentImage",
                "inputs": {"width": width, "height": height, "batch_size": 1},
            },
            "8": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["6", 0],
                    "positive": ["4", 0],
                    "negative": ["5", 0],
                    "latent_image": ["7", 0],
                    "seed": seed,
                    "steps": steps,
                    "cfg": cfg,
                    "sampler_name": "euler",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "9": {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["8", 0], "vae": ["3", 0]},
            },
            "10": {
                "class_type": "SaveImage",
                "inputs": {"images": ["9", 0], "filename_prefix": filename_prefix},
            },
        }

    def generate_qwen_image(
        self,
        prompt: str,
        negative_prompt: str | None = None,
        width: int = 1024,
        height: int = 576,
        steps: int = 50,
        cfg: float = 4.0,
        seed: int | None = None,
        output_dir: Path | None = None,
        filename_prefix: str = "qwen_still",
        use_style_lock: bool = True,
    ) -> VisualResult:
        """Generate an image with Qwen-Image 2.1 (Arabic-native, hero quality).

        Applies the QWEN_IMAGE_21 style lock by default.
        """
        from kora.engines.model_profiles import QWEN_IMAGE_21

        if negative_prompt is None:
            negative_prompt = QWEN_IMAGE_21.negative_prompt
        if use_style_lock:
            prompt = f"{QWEN_IMAGE_21.style_lock}, {prompt}"

        workflow = self.build_qwen_workflow(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            steps=steps,
            cfg=cfg,
            seed=seed,
            filename_prefix=filename_prefix,
        )

        if output_dir is None:
            output_dir = Path("output/assets/scenes")
        output_dir.mkdir(parents=True, exist_ok=True)
        return self._execute_workflow(workflow, filename_prefix, output_dir)

    def _execute_workflow(
        self, workflow: dict, filename_prefix: str, output_dir: Path
    ) -> VisualResult:
        """Execute a ComfyUI workflow and return result."""
        import time

        import httpx

        if not self._check_health():
            return VisualResult(
                request_id=filename_prefix,
                success=False,
                error="ComfyUI not reachable at " + self._base_url,
            )

        try:
            start = time.time()
            r = httpx.post(
                f"{self._base_url}/prompt",
                json={"prompt": workflow},
                timeout=300.0,
            )

            if r.status_code == 200:
                data = r.json()
                prompt_id = data.get("prompt_id")

                if prompt_id:
                    result = self._wait_for_completion(prompt_id, timeout=300.0)
                    if result:
                        output_path = output_dir / f"{filename_prefix}.png"
                        output_dir.mkdir(parents=True, exist_ok=True)
                        if not self._download_image(result, output_path):
                            return VisualResult(
                                request_id=filename_prefix,
                                success=False,
                                error="Generation completed but image download failed",
                            )
                        return VisualResult(
                            request_id=filename_prefix,
                            output_path=str(output_path),
                            seed_used=workflow.get("7", {}).get("inputs", {}).get("seed", 0),
                            generation_time=time.time() - start,
                            success=True,
                        )

            return VisualResult(
                request_id=filename_prefix,
                success=False,
                error=f"ComfyUI API error: {r.status_code}",
            )
        except Exception as e:
            return VisualResult(
                request_id=filename_prefix,
                success=False,
                error=str(e),
            )


class PlaceholderVisualEngine(BaseVisualEngine):
    """Placeholder visual engine for testing."""

    def generate_image(self, request: VisualRequest, output_dir: Path) -> VisualResult:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"{request.id}.png"
        path.write_bytes(b"")
        return VisualResult(request_id=request.id, output_path=str(path), success=True)

    def generate_scene_images(
        self, requests: list[VisualRequest], output_dir: Path
    ) -> list[VisualResult]:
        return [self.generate_image(r, output_dir) for r in requests]

    def run_workflow(self, request: WorkflowRunRequest) -> WorkflowRunResult:
        return WorkflowRunResult(workflow_id=request.workflow_id, success=True)
