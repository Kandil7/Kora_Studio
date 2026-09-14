"""Stable contracts — API schemas and provider interfaces.

Reference: docs/07-system-architecture.md, docs/10-engine-boundaries.md
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ProviderStatus(StrEnum):
    """Provider health status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ProviderCapability(StrEnum):
    """Provider capabilities."""

    LLM = "llm"
    TTS = "tts"
    STT = "stt"
    IMAGE = "image"
    VIDEO = "video"
    WORKFLOW = "workflow"


class ProviderInfo(BaseModel):
    """Provider information contract."""

    name: str
    status: ProviderStatus = ProviderStatus.UNKNOWN
    version: str = ""
    capabilities: list[ProviderCapability] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    details: str = ""
    latency_ms: float = 0.0


class EpisodeContract(BaseModel):
    """Episode data contract — stable schema for persistence."""

    id: str
    title: str
    status: str = "draft"
    current_revision: int = 1
    hook: str = ""
    punchline: str = ""
    afterbeat: str = ""
    script_json: str = ""
    timeline_json: str = ""
    created_at: str = ""
    updated_at: str = ""


class AssetContract(BaseModel):
    """Asset data contract."""

    id: str
    type: str
    episode_id: str = ""
    character_id: str = ""
    path: str
    status: str = "active"
    checksum: str = ""
    metadata_json: str = ""


class QCContract(BaseModel):
    """QC report contract."""

    artifact_path: str = ""
    artifact_type: str = ""
    status: str = "PENDING"
    findings: list[dict[str, Any]] = Field(default_factory=list)


class PipelineRequest(BaseModel):
    """Pipeline execution request contract."""

    episode_id: str
    brief: str = ""
    script_json: str = ""
    tts_speaker: str = "ar-EG-ShakirNeural"
    fps: int = 30
    resolution: tuple[int, int] = (1920, 1080)
    output_dir: str = "projects/.kora/outputs"


class PipelineResponse(BaseModel):
    """Pipeline execution response contract."""

    episode_id: str
    success: bool = False
    steps_completed: list[str] = Field(default_factory=list)
    error: str = ""
    script_scenes: int = 0
    tts_segments: int = 0
    timeline_tracks: int = 0
    qc_status: str = "PENDING"


class DashboardResponse(BaseModel):
    """Dashboard response contract."""

    gpu_name: str = ""
    gpu_vram_gb: float = 0.0
    ram_gb: float = 0.0
    disk_free_gb: float = 0.0
    ollama_status: str = "unknown"
    comfyui_status: str = "unknown"
    total_episodes: int = 0
    total_tests: int = 0
