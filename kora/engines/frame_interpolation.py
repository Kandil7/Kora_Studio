"""Frame interpolation engine — increases frame rate via RIFE.

Wraps ComfyUI's built-in FrameInterpolate node with RIFE model.
Supports 2x, 4x, 8x frame multipliers for smooth animation.

Reference: workflows/MANIFEST.yaml (fps: 24 target)
"""

from __future__ import annotations

import logging
import subprocess
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class InterpolationMode(StrEnum):
    """Interpolation multiplier modes."""

    X2 = "2x"
    X4 = "4x"
    X8 = "8x"


class InterpolationRequest(BaseModel):
    """Request for frame interpolation."""

    input_path: str
    output_path: str | None = None
    multiplier: InterpolationMode = InterpolationMode.X2
    model_name: str = "rife49.pth"
    comfyui_url: str = "http://localhost:8188"


class InterpolationResult(BaseModel):
    """Result of frame interpolation."""

    success: bool = False
    input_path: str = ""
    output_path: str = ""
    input_fps: int = 0
    output_fps: int = 0
    input_frames: int = 0
    output_frames: int = 0
    multiplier: int = 2
    duration_seconds: float = 0.0
    error: str = ""


class FrameInterpolationEngine:
    """Frame interpolation engine using RIFE via FFmpeg or ComfyUI.

    Data flow: input video -> extract frames -> RIFE interpolate -> reassemble
    """

    SUPPORTED_FORMATS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}

    def __init__(self, model_dir: str = "D:/AI/ComfyUI/models/frame_interpolation") -> None:
        self._model_dir = Path(model_dir)
        self._model_path = self._model_dir / "rife49.pth"

    def is_model_available(self) -> bool:
        """Check if RIFE model is downloaded."""
        return self._model_path.exists()

    def get_model_info(self) -> dict:
        """Get information about the RIFE model."""
        if not self.is_model_available():
            return {"available": False, "path": str(self._model_path)}
        size_mb = self._model_path.stat().st_size / (1024 * 1024)
        return {
            "available": True,
            "path": str(self._model_path),
            "size_mb": round(size_mb, 2),
            "version": "v4.9",
        }

    def interpolate(self, request: InterpolationRequest) -> InterpolationResult:
        """Interpolate frames in a video using RIFE via FFmpeg.

        Uses FFmpeg's minterpolate filter for frame interpolation when
        ComfyUI is not available, falling back to motion-compensated interpolation.
        """
        input_path = Path(request.input_path)
        if not input_path.exists():
            return InterpolationResult(
                success=False,
                error=f"Input file not found: {input_path}",
            )

        if input_path.suffix.lower() not in self.SUPPORTED_FORMATS:
            return InterpolationResult(
                success=False,
                error=f"Unsupported format: {input_path.suffix}",
            )

        multiplier = int(request.multiplier.value.replace("x", ""))

        # Determine output path
        if request.output_path:
            output_path = Path(request.output_path)
        else:
            output_path = input_path.with_stem(f"{input_path.stem}_{multiplier}x")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Get input video info
        info = self._get_video_info(input_path)
        if not info:
            return InterpolationResult(
                success=False,
                error="Could not read video info",
            )

        input_fps = info.get("fps", 24)
        output_fps = input_fps * multiplier
        duration = info.get("duration", 0.0)

        # Try ComfyUI first, fall back to FFmpeg
        success = False
        if request.comfyui_url:
            success = self._interpolate_comfyui(request, input_path, output_path, multiplier)

        if not success:
            success = self._interpolate_ffmpeg(input_path, output_path, input_fps, output_fps)

        if success and output_path.exists():
            output_info = self._get_video_info(output_path)
            output_frames = output_info.get("frames", 0) if output_info else 0
            return InterpolationResult(
                success=True,
                input_path=str(input_path),
                output_path=str(output_path),
                input_fps=input_fps,
                output_fps=output_fps,
                input_frames=info.get("frames", 0),
                output_frames=output_frames,
                multiplier=multiplier,
                duration_seconds=duration,
            )
        else:
            return InterpolationResult(
                success=False,
                error="Frame interpolation failed",
            )

    def interpolate_clip(
        self,
        input_path: str,
        output_path: str,
        multiplier: int = 2,
    ) -> InterpolationResult:
        """Simplified API for pipeline integration."""
        mode = InterpolationMode.X2
        if multiplier == 4:
            mode = InterpolationMode.X4
        elif multiplier == 8:
            mode = InterpolationMode.X8

        request = InterpolationRequest(
            input_path=input_path,
            output_path=output_path,
            multiplier=mode,
        )
        return self.interpolate(request)

    def _interpolate_comfyui(
        self,
        request: InterpolationRequest,
        input_path: Path,
        output_path: Path,
        multiplier: int,
    ) -> bool:
        """Try interpolation via ComfyUI API."""
        try:
            import json
            import urllib.request

            # Build ComfyUI workflow for frame interpolation
            workflow = {
                "1": {
                    "class_type": "LoadVideo",
                    "inputs": {"video": str(input_path)},
                },
                "2": {
                    "class_type": "FrameInterpolationModelLoader",
                    "inputs": {"model_name": request.model_name},
                },
                "3": {
                    "class_type": "FrameInterpolate",
                    "inputs": {
                        "frames": ["1", 0],
                        "model": ["2", 0],
                        "multiplier": multiplier,
                    },
                },
                "4": {
                    "class_type": "SaveVideo",
                    "inputs": {
                        "images": ["3", 0],
                        "filename_prefix": str(output_path.stem),
                        "output_dir": str(output_path.parent),
                    },
                },
            }

            # Queue prompt
            data = json.dumps({"prompt": workflow}).encode("utf-8")
            req = urllib.request.Request(
                f"{request.comfyui_url}/prompt",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
                prompt_id = result.get("prompt_id")
                if not prompt_id:
                    return False

            # Poll for completion
            import time

            for _ in range(300):  # 5 min timeout
                time.sleep(1)
                history_url = f"{request.comfyui_url}/history/{prompt_id}"
                with urllib.request.urlopen(history_url, timeout=10) as resp:
                    history = json.loads(resp.read())
                    if prompt_id in history:
                        outputs = history[prompt_id].get("outputs", {})
                        # Check if output was generated
                        if any("gifs" in v for v in outputs.values()):
                            return True
                        return False
            return False

        except Exception as e:
            logger.warning("ComfyUI interpolation failed: %s", e)
            return False

    def _interpolate_ffmpeg(
        self,
        input_path: Path,
        output_path: Path,
        input_fps: int,
        output_fps: int,
    ) -> bool:
        """Fallback: FFmpeg motion-interpolated frame blending."""
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-vf",
            f"minterpolate=fps={output_fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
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

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            return result.returncode == 0
        except Exception as e:
            logger.error("FFmpeg interpolation failed: %s", e)
            return False

    def _get_video_info(self, path: Path) -> dict | None:
        """Get video metadata using ffprobe."""
        cmd = [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode != 0:
                return None

            import json

            data = json.loads(result.stdout)

            video_stream = None
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_stream = stream
                    break

            if not video_stream:
                return None

            fps_str = video_stream.get("r_frame_rate", "24/1")
            if "/" in fps_str:
                num, den = fps_str.split("/")
                fps = int(num) // int(den) if int(den) > 0 else 24
            else:
                fps = int(float(fps_str))

            duration = float(data.get("format", {}).get("duration", 0))
            nb_frames = int(video_stream.get("nb_frames", 0))
            if nb_frames == 0 and duration > 0 and fps > 0:
                nb_frames = int(duration * fps)

            return {
                "fps": fps,
                "duration": duration,
                "frames": nb_frames,
                "width": int(video_stream.get("width", 0)),
                "height": int(video_stream.get("height", 0)),
            }
        except Exception as e:
            logger.error("ffprobe failed: %s", e)
            return None
