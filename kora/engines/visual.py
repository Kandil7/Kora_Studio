"""Visual engine — image/video generation for episode scenes.

Reference: docs/09-runtime-flows.md, docs/08-domain-model.md
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from pathlib import Path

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
                        self._download_image(result, output_path)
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
                            self._download_image(img_info, output_path)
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
        """Build ComfyUI API workflow for Flux FP8 image generation.

        Uses Flux-specific nodes: BasicGuider + BasicScheduler + SamplerCustomAdvanced.
        The FP8 checkpoint has CLIP+VAE merged, so FluxGuidance replaces negative prompt.
        """
        import random

        seed = request.seed if request.seed is not None else random.randint(0, 2**32)
        return {
            "1": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": {"ckpt_name": "flux1-dev-fp8.safetensors"},
            },
            "2": {
                "class_type": "CLIPTextEncode",
                "inputs": {"text": request.prompt, "clip": ["1", 1]},
            },
            "3": {
                "class_type": "FluxGuidance",
                "inputs": {"conditioning": ["2", 0], "guidance": request.cfg_scale},
            },
            "4": {
                "class_type": "EmptyLatentImage",
                "inputs": {"width": request.width, "height": request.height, "batch_size": 1},
            },
            "5": {
                "class_type": "BasicGuider",
                "inputs": {"model": ["1", 0], "conditioning": ["3", 0]},
            },
            "6": {
                "class_type": "KSamplerSelect",
                "inputs": {"sampler_name": "euler"},
            },
            "7": {
                "class_type": "BasicScheduler",
                "inputs": {
                    "model": ["1", 0],
                    "scheduler": "normal",
                    "steps": request.steps,
                    "denoise": 1,
                },
            },
            "8": {
                "class_type": "SamplerCustomAdvanced",
                "inputs": {
                    "noise": ["9", 0],
                    "guider": ["5", 0],
                    "sampler": ["6", 0],
                    "sigmas": ["7", 0],
                    "latent_image": ["4", 0],
                },
            },
            "9": {
                "class_type": "RandomNoise",
                "inputs": {"noise_seed": seed},
            },
            "10": {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["8", 0], "vae": ["1", 2]},
            },
            "11": {
                "class_type": "SaveImage",
                "inputs": {"images": ["10", 0], "filename_prefix": request.id},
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
        """Download image from ComfyUI."""
        import httpx

        filename = image_info.get("filename", "")
        subfolder = image_info.get("subfolder", "")
        img_type = image_info.get("type", "output")

        params = {"filename": filename, "subfolder": subfolder, "type": img_type}
        try:
            r = httpx.get(f"{self._base_url}/view", params=params, timeout=30.0)
            if r.status_code == 200:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(r.content)
                return True
        except Exception:
            pass
        return False

    def _load_workflow(self, workflow_id: str) -> dict:
        """Load workflow from file."""
        import json

        workflow_path = Path(f"examples/workflows/{workflow_id}.json")
        if workflow_path.exists():
            with open(workflow_path) as f:
                return json.load(f)
        return {}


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
