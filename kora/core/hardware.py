"""Hardware detection — GPU, driver, CUDA, RAM, disk.

Reference: docs/13-hardware-vram-profile.md, docs/31-hardware-benchmark-protocol.md
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass, field


@dataclass
class GPUInfo:
    """NVIDIA GPU information from nvidia-smi."""

    name: str = "unknown"
    driver_version: str = "unknown"
    vram_total_mb: int = 0
    vram_free_mb: int = 0
    vram_used_mb: int = 0
    temperature_c: int = 0
    utilization_pct: int = 0
    compute_capability: str = "unknown"

    @property
    def vram_total_gb(self) -> float:
        return self.vram_total_mb / 1024

    @property
    def vram_free_gb(self) -> float:
        return self.vram_free_mb / 1024

    @property
    def vram_used_gb(self) -> float:
        return self.vram_used_mb / 1024


@dataclass
class SystemInfo:
    """System-level hardware information."""

    python_version: str = ""
    pytorch_version: str = ""
    cuda_available: bool = False
    cuda_version: str = ""
    ffmpeg_version: str = ""
    total_ram_gb: float = 0
    available_ram_gb: float = 0
    disk_free_gb: float = 0
    gpu: GPUInfo = field(default_factory=GPUInfo)


def detect_gpu() -> GPUInfo:
    """Detect NVIDIA GPU via nvidia-smi."""
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.total,memory.free,memory.used,"
                "temperature.gpu,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return GPUInfo()

        line = result.stdout.strip().split("\n")[0]
        parts = [p.strip() for p in line.split(",")]

        if len(parts) < 7:
            return GPUInfo()

        return GPUInfo(
            name=parts[0],
            driver_version=parts[1],
            vram_total_mb=int(parts[2]),
            vram_free_mb=int(parts[3]),
            vram_used_mb=int(parts[4]),
            temperature_c=int(parts[5]),
            utilization_pct=int(parts[6]),
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError, IndexError):
        return GPUInfo()


def detect_compute_capability() -> str:
    """Get GPU compute capability via nvidia-smi."""
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=compute_cap", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip().split("\n")[0].strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return "unknown"


def detect_pytorch() -> tuple[str, bool, str]:
    """Detect PyTorch version and CUDA availability.

    Returns (version, cuda_available, cuda_version).
    """
    try:
        import torch

        version = torch.__version__
        cuda_available = torch.cuda.is_available()
        cuda_version = torch.version.cuda or ""
        return version, cuda_available, cuda_version
    except ImportError:
        return "", False, ""


def detect_ffmpeg() -> str:
    """Detect FFmpeg version string."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            first_line = result.stdout.split("\n")[0]
            return first_line.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return ""


def detect_system_info() -> SystemInfo:
    """Gather full system hardware information."""
    import psutil

    gpu = detect_gpu()
    gpu.compute_capability = detect_compute_capability()
    pytorch_ver, cuda_ok, cuda_ver = detect_pytorch()
    ffmpeg_ver = detect_ffmpeg()

    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return SystemInfo(
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        pytorch_version=pytorch_ver,
        cuda_available=cuda_ok,
        cuda_version=cuda_ver,
        ffmpeg_version=ffmpeg_ver,
        total_ram_gb=round(mem.total / (1024**3), 1),
        available_ram_gb=round(mem.available / (1024**3), 1),
        disk_free_gb=round(disk.free / (1024**3), 1),
        gpu=gpu,
    )
