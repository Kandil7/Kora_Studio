"""Installation and configuration management.

Reference: docs/34-setup-walkthrough.md
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class KoraConfig(BaseModel):
    """Kora Studio configuration."""

    ollama_url: str = "http://localhost:11434"
    comfyui_url: str = "http://localhost:8188"
    default_model: str = "qwen3.5:9b"
    default_tts_speaker: str = "ar-EG-ShakirNeural"
    default_fps: int = 30
    default_resolution: tuple[int, int] = (1920, 1080)
    output_dir: str = "projects/.kora/outputs"
    backup_dir: str = "projects/.kora/backups"
    database_path: str = "projects/.kora/kora.db"

    @classmethod
    def load(cls, path: str = "kora.json") -> KoraConfig:
        """Load config from file."""
        config_file = Path(path)
        if config_file.exists():
            with open(config_file) as f:
                data = json.load(f)
            return cls(**data)
        return cls()

    def save(self, path: str = "kora.json") -> None:
        """Save config to file."""
        with open(path, "w") as f:
            json.dump(self.model_dump(), f, indent=2)


class InstallResult(BaseModel):
    """Result of installation check."""

    success: bool = False
    checks: list[dict[str, Any]] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


def check_prerequisites() -> InstallResult:
    """Check system prerequisites for Kora Studio."""
    checks = []
    errors = []

    # Python version
    import sys

    py_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    py_ok = sys.version_info >= (3, 10)
    checks.append(
        {
            "name": "Python",
            "version": py_version,
            "status": "ok" if py_ok else "error",
            "required": ">=3.10",
        }
    )
    if not py_ok:
        errors.append(f"Python {py_version} is too old (need >=3.10)")

    # FFmpeg
    import subprocess

    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        ffmpeg_version = result.stdout.split("\n")[0] if result.returncode == 0 else "unknown"
        checks.append(
            {
                "name": "FFmpeg",
                "version": ffmpeg_version[:50],
                "status": "ok",
            }
        )
    except FileNotFoundError:
        checks.append({"name": "FFmpeg", "version": "not found", "status": "error"})
        errors.append("FFmpeg not found in PATH")
    except Exception as e:
        checks.append({"name": "FFmpeg", "version": str(e)[:50], "status": "error"})
        errors.append(f"FFmpeg check failed: {e}")

    # Ollama
    try:
        import httpx

        r = httpx.get("http://localhost:11434/api/tags", timeout=5.0)
        if r.status_code == 200:
            models = r.json().get("models", [])
            checks.append(
                {
                    "name": "Ollama",
                    "version": f"{len(models)} models",
                    "status": "ok",
                }
            )
        else:
            checks.append(
                {"name": "Ollama", "version": f"HTTP {r.status_code}", "status": "warning"}
            )
    except Exception:
        checks.append({"name": "Ollama", "version": "not running", "status": "warning"})

    # edge-tts
    try:
        import edge_tts  # noqa: F401

        checks.append({"name": "edge-tts", "version": "installed", "status": "ok"})
    except ImportError:
        checks.append({"name": "edge-tts", "version": "not installed", "status": "error"})
        errors.append("edge-tts not installed (pip install edge-tts)")

    # Disk space
    import shutil

    disk = shutil.disk_usage(".")
    free_gb = disk.free / (1024**3)
    disk_ok = free_gb > 10
    checks.append(
        {
            "name": "Disk Space",
            "version": f"{free_gb:.1f} GB free",
            "status": "ok" if disk_ok else "warning",
        }
    )

    return InstallResult(
        success=len(errors) == 0,
        checks=checks,
        errors=errors,
    )
