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

    def __init__(self, base_url: str = "http://127.0.0.1:8188") -> None:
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
        if not self._check_health():
            return VisualResult(
                request_id=request.id,
                success=False,
                error="ComfyUI not reachable at " + self._base_url,
            )
        # TODO: Wire to ComfyUI /prompt API with FLUX.1 FP8 workflow
        return VisualResult(
            request_id=request.id,
            success=False,
            error="ComfyUI image generation not yet wired",
        )

    def generate_scene_images(
        self, requests: list[VisualRequest], output_dir: Path
    ) -> list[VisualResult]:
        return [self.generate_image(r, output_dir) for r in requests]

    def run_workflow(self, request: WorkflowRunRequest) -> WorkflowRunResult:
        if not self._check_health():
            return WorkflowRunResult(
                workflow_id=request.workflow_id,
                success=False,
                error="ComfyUI not reachable",
            )
        # TODO: Wire to ComfyUI workflow execution
        return WorkflowRunResult(
            workflow_id=request.workflow_id,
            success=False,
            error="ComfyUI workflow execution not yet wired",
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
