"""Application configuration — loads from environment and .env file.

Reference: docs/07-system-architecture.md, contracts/
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class KoraSettings(BaseSettings):
    """Central configuration for Kora Studio."""

    model_config = {"env_prefix": "KORA_", "env_file": ".env", "env_file_encoding": "utf-8"}

    # Paths
    database_path: Path = Field(default=Path("projects/kora.db"))
    projects_dir: Path = Field(default=Path("projects"))
    outputs_dir: Path = Field(default=Path("outputs"))
    models_dir: Path = Field(default=Path("models"))
    assets_dir: Path = Field(default=Path("assets"))

    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # ComfyUI
    comfyui_base_url: str = "http://localhost:8188"

    # Whisper
    whisper_model_size: str = "base"

    # API (v0.3+)
    api_host: str = "127.0.0.1"
    api_port: int = 8420

    # Logging
    log_level: str = "INFO"

    # GPU
    gpu_concurrency: int = 1
    vram_budget_gb: float = 16.0


def get_settings() -> KoraSettings:
    """Create and return a settings instance."""
    return KoraSettings()
