"""GPU encoding profiles — NVENC/HEVC/QSV presets for Kora Studio.

Detects available hardware encoders and applies optimized settings.
Supports: h264_nvenc, hevc_nvenc, av1_nvenc, qsv_h264, qsv_hevc.
"""

from __future__ import annotations

import logging
import subprocess
from enum import StrEnum

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class EncoderType(StrEnum):
    H264_NVENC = "h264_nvenc"
    HEVC_NVENC = "hevc_nvenc"
    AV1_NVENC = "av1_nvenc"
    H264_QSV = "h264_qsv"
    HEVC_QSV = "hevc_qsv"
    H264_AMF = "h264_amf"
    HEVC_AMF = "hevc_amf"
    LIBX264 = "libx264"
    LIBX265 = "libx265"


class QualityProfile(BaseModel):
    name: str
    encoder: EncoderType
    preset: str
    crf: int
    pixel_format: str
    extra_args: list[str] = []


PROFILES = {
    "fast_1080p": QualityProfile(
        name="fast_1080p",
        encoder=EncoderType.H264_NVENC,
        preset="fast",
        crf=23,
        pixel_format="yuv420p",
        extra_args=["-b:v", "4M", "-maxrate", "5M", "-bufsize", "8M"],
    ),
    "quality_1080p": QualityProfile(
        name="quality_1080p",
        encoder=EncoderType.H264_NVENC,
        preset="medium",
        crf=18,
        pixel_format="yuv420p",
        extra_args=["-b:v", "6M", "-maxrate", "8M", "-bufsize", "12M"],
    ),
    "broadcast_1080p": QualityProfile(
        name="broadcast_1080p",
        encoder=EncoderType.H264_NVENC,
        preset="slow",
        crf=15,
        pixel_format="yuv420p",
        extra_args=["-b:v", "8M", "-maxrate", "10M", "-bufsize", "16M"],
    ),
    "hevc_1080p": QualityProfile(
        name="hevc_1080p",
        encoder=EncoderType.HEVC_NVENC,
        preset="medium",
        crf=20,
        pixel_format="yuv420p10le",
        extra_args=["-b:v", "4M", "-maxrate", "6M", "-bufsize", "12M"],
    ),
    "broadcast_hevc": QualityProfile(
        name="broadcast_hevc",
        encoder=EncoderType.HEVC_NVENC,
        preset="slow",
        crf=16,
        pixel_format="yuv420p10le",
        extra_args=["-b:v", "8M", "-maxrate", "12M", "-bufsize", "24M"],
    ),
}


class GPUEncoder:
    """Hardware encoder detection and profile selection."""

    def __init__(self) -> None:
        self._encoders = self._detect_encoders()

    def _detect_encoders(self) -> set[str]:
        try:
            result = subprocess.run(
                ["ffmpeg", "-encoders"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            encoders = set()
            for name in EncoderType:
                if name.value in result.stdout:
                    encoders.add(name.value)
            return encoders
        except Exception:
            return set()

    def has_nvenc(self) -> bool:
        return "h264_nvenc" in self._encoders

    def has_hevc_nvenc(self) -> bool:
        return "hevc_nvenc" in self._encoders

    def has_av1_nvenc(self) -> bool:
        return "av1_nvenc" in self._encoders

    def available_encoders(self) -> list[str]:
        return sorted(self._encoders)

    def best_encoder(self) -> EncoderType:
        if "av1_nvenc" in self._encoders:
            return EncoderType.AV1_NVENC
        if "hevc_nvenc" in self._encoders:
            return EncoderType.HEVC_NVENC
        if "h264_nvenc" in self._encoders:
            return EncoderType.H264_NVENC
        if "libx265" in self._encoders:
            return EncoderType.LIBX265
        return EncoderType.LIBX264

    def get_profile(self, name: str) -> QualityProfile | None:
        if name in PROFILES:
            profile = PROFILES[name]
            if profile.encoder.value in self._encoders:
                return profile
            # Fallback to software
            return QualityProfile(
                name=profile.name,
                encoder=EncoderType.LIBX264,
                preset=profile.preset,
                crf=profile.crf,
                pixel_format=profile.pixel_format,
                extra_args=profile.extra_args,
            )
        return None

    def build_encode_args(self, profile: QualityProfile) -> list[str]:
        args = ["-c:v", profile.encoder.value, "-preset", profile.preset]
        if profile.encoder.value in ("libx264", "libx265"):
            args.extend(["-crf", str(profile.crf)])
        args.extend(profile.extra_args)
        args.extend(["-pix_fmt", profile.pixel_format])
        return args
