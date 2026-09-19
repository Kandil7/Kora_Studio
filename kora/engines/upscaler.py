"""Upscaler engine — video/image upscaling from 480p to 1080p.

Supports two modes:
1. FFmpeg lanczos upscaling (fast, no model needed)
2. Real-ESRGAN via ComfyUI (high quality, needs model download)

Reference: workflows/MANIFEST.yaml (832x480 -> 1920x1080)
"""

from __future__ import annotations

import logging
import subprocess
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class UpscaleMode(StrEnum):
    LANCZOS = "lanczos"
    BICUBIC = "bicubic"
    ESRGAN = "esrgan"


class UpscaleRequest(BaseModel):
    input_path: str
    output_path: str | None = None
    target_resolution: tuple[int, int] = (1920, 1080)
    mode: UpscaleMode = UpscaleMode.LANCZOS
    model_name: str = "4x-UltraSharp.pth"
    comfyui_url: str = "http://localhost:8188"


class UpscaleResult(BaseModel):
    success: bool = False
    input_path: str = ""
    output_path: str = ""
    input_resolution: tuple[int, int] = (0, 0)
    output_resolution: tuple[int, int] = (0, 0)
    mode: str = ""
    duration_seconds: float = 0.0
    error: str = ""


class UpscalerEngine:
    """Video/image upscaler engine.

    Data flow: input (832x480) -> upscale -> output (1920x1080)
    """

    SUPPORTED_FORMATS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".png", ".jpg", ".jpeg"}

    def __init__(self, model_dir: str = "D:/AI/ComfyUI/models/upscale_models") -> None:
        self._model_dir = Path(model_dir)

    def is_model_available(self, model_name: str = "4x-UltraSharp.pth") -> bool:
        return (self._model_dir / model_name).exists()

    def upscale(self, request: UpscaleRequest) -> UpscaleResult:
        input_path = Path(request.input_path)
        if not input_path.exists():
            return UpscaleResult(success=False, error=f"Input not found: {input_path}")

        if input_path.suffix.lower() not in self.SUPPORTED_FORMATS:
            return UpscaleResult(success=False, error=f"Unsupported: {input_path.suffix}")

        output_path = (
            Path(request.output_path)
            if request.output_path
            else input_path.with_stem(f"{input_path.stem}_upscaled")
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)

        tw, th = request.target_resolution

        if request.mode == UpscaleMode.ESRGAN:
            success = self._upscale_esrgan(request, input_path, output_path, tw, th)
        else:
            success = self._upscale_ffmpeg(input_path, output_path, tw, th, request.mode)

        if success and output_path.exists():
            return UpscaleResult(
                success=True,
                input_path=str(input_path),
                output_path=str(output_path),
                input_resolution=self._get_resolution(input_path),
                output_resolution=(tw, th),
                mode=request.mode.value,
            )
        return UpscaleResult(success=False, error="Upscale failed")

    def upscale_frame(
        self,
        input_path: str,
        output_path: str,
        target_width: int = 1920,
        target_height: int = 1080,
        mode: UpscaleMode = UpscaleMode.LANCZOS,
    ) -> UpscaleResult:
        request = UpscaleRequest(
            input_path=input_path,
            output_path=output_path,
            target_resolution=(target_width, target_height),
            mode=mode,
        )
        return self.upscale(request)

    def upscale_video(
        self,
        input_path: str,
        output_path: str,
        target_width: int = 1920,
        target_height: int = 1080,
    ) -> UpscaleResult:
        return self.upscale_frame(input_path, output_path, target_width, target_height)

    def _upscale_ffmpeg(
        self,
        input_path: Path,
        output_path: Path,
        tw: int,
        th: int,
        mode: UpscaleMode,
    ) -> bool:
        scale_filter = f"scale={tw}:{th}:flags={mode.value}"
        is_video = input_path.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv", ".webm"}

        if is_video:
            vf = (
                f"{scale_filter}:force_original_aspect_ratio=decrease,"
                f"pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=black"
            )
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(input_path),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(output_path),
            ]
        else:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(input_path),
                "-vf",
                scale_filter,
                str(output_path),
            ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            return result.returncode == 0
        except Exception as e:
            logger.error("FFmpeg upscale failed: %s", e)
            return False

    def _upscale_esrgan(
        self,
        request: UpscaleRequest,
        input_path: Path,
        output_path: Path,
        tw: int,
        th: int,
    ) -> bool:
        try:
            import json
            import urllib.request

            workflow = {
                "1": {"class_type": "LoadImage", "inputs": {"image": str(input_path)}},
                "2": {
                    "class_type": "UpscaleModelLoader",
                    "inputs": {"model_name": request.model_name},
                },
                "3": {
                    "class_type": "ImageUpscaleWithModel",
                    "inputs": {"upscale_model": ["2", 0], "image": ["1", 0]},
                },
                "4": {
                    "class_type": "ImageScale",
                    "inputs": {
                        "image": ["3", 0],
                        "upscale_method": "lanczos",
                        "width": tw,
                        "height": th,
                    },
                },
                "5": {
                    "class_type": "SaveImage",
                    "inputs": {"images": ["4", 0], "filename_prefix": str(output_path.stem)},
                },
            }

            data = json.dumps({"prompt": workflow}).encode("utf-8")
            req = urllib.request.Request(
                f"{request.comfyui_url}/prompt",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
                return bool(result.get("prompt_id"))

        except Exception as e:
            logger.warning("ESRGAN upscale failed, falling back to FFmpeg: %s", e)
            return self._upscale_ffmpeg(input_path, output_path, tw, th, UpscaleMode.LANCZOS)

    def _get_resolution(self, path: Path) -> tuple[int, int]:
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "quiet",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=width,height",
                    "-of",
                    "csv=p=0",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0 and result.stdout.strip():
                parts = result.stdout.strip().split(",")
                return int(parts[0]), int(parts[1])
        except Exception:
            pass
        return (0, 0)
