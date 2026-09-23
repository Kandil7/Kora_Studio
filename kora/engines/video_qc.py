"""Video quality validation — checks final rendered video properties.

Validates: resolution, fps, codec, duration, audio sync, bitrate, etc.
"""

from __future__ import annotations

import json
import logging
import subprocess
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class VideoIssue(BaseModel):
    check: str
    severity: Severity
    message: str
    expected: str = ""
    actual: str = ""


class VideoQCReport(BaseModel):
    video_path: str = ""
    issues: list[VideoIssue] = []
    passed: bool = True
    duration: float = 0.0
    fps: float = 0.0
    width: int = 0
    height: int = 0
    codec: str = ""
    bitrate: str = ""
    audio_codec: str = ""
    audio_sample_rate: int = 0
    total_frames: int = 0

    def add_issue(
        self, check: str, severity: Severity, message: str, expected: str = "", actual: str = ""
    ) -> None:
        self.issues.append(
            VideoIssue(
                check=check,
                severity=severity,
                message=message,
                expected=expected,
                actual=actual,
            )
        )
        if severity == Severity.CRITICAL:
            self.passed = False


class VideoQC:
    """Video quality control — validates rendered output."""

    def __init__(self) -> None:
        pass

    def validate(
        self, video_path: str, expected_fps: int = 24, expected_res: tuple[int, int] = (1920, 1080)
    ) -> VideoQCReport:
        path = Path(video_path)
        report = VideoQCReport(video_path=str(path))

        if not path.exists():
            report.add_issue("file_exists", Severity.CRITICAL, f"File not found: {path}")
            return report

        info = self._probe(path)
        if not info:
            report.add_issue("probe", Severity.CRITICAL, "Could not read video metadata")
            return report

        video_stream = info.get("video_stream", {})
        audio_stream = info.get("audio_stream", {})
        fmt = info.get("format", {})

        # Populate report fields
        report.duration = float(fmt.get("duration", 0))
        report.width = int(video_stream.get("width", 0))
        report.height = int(video_stream.get("height", 0))
        report.codec = video_stream.get("codec_name", "")
        report.fps = self._parse_fps(video_stream.get("r_frame_rate", "0/1"))
        report.bitrate = fmt.get("bit_rate", "0")
        report.audio_codec = audio_stream.get("codec_name", "")
        report.audio_sample_rate = int(audio_stream.get("sample_rate", 0))
        report.total_frames = int(video_stream.get("nb_frames", 0))

        # Checks
        self._check_resolution(report, expected_res)
        self._check_fps(report, expected_fps)
        self._check_codec(report)
        self._check_duration(report)
        self._check_audio(report)
        self._check_bitrate(report)

        return report

    def validate_sync(
        self, video_path: str, audio_duration: float, tolerance: float = 0.5
    ) -> VideoQCReport:
        """Check audio/video duration sync."""
        path = Path(video_path)
        report = VideoQCReport(video_path=str(path))

        info = self._probe(path)
        if not info:
            report.add_issue("probe", Severity.CRITICAL, "Could not read video")
            return report

        fmt = info.get("format", {})
        video_duration = float(fmt.get("duration", 0))
        diff = abs(video_duration - audio_duration)

        if diff > tolerance:
            report.add_issue(
                "av_sync",
                Severity.CRITICAL,
                f"Audio/video desync: {diff:.2f}s",
                expected=f"{audio_duration:.2f}s",
                actual=f"{video_duration:.2f}s",
            )
        else:
            report.add_issue(
                "av_sync",
                Severity.INFO,
                f"Audio/video synced (diff: {diff:.2f}s)",
            )

        return report

    def _check_resolution(self, report: VideoQCReport, expected: tuple[int, int]) -> None:
        ew, eh = expected
        if report.width != ew or report.height != eh:
            report.add_issue(
                "resolution",
                Severity.WARNING,
                "Resolution mismatch",
                expected=f"{ew}x{eh}",
                actual=f"{report.width}x{report.height}",
            )
        else:
            report.add_issue(
                "resolution", Severity.INFO, f"Resolution OK: {report.width}x{report.height}"
            )

    def _check_fps(self, report: VideoQCReport, expected: int) -> None:
        if abs(report.fps - expected) > 1:
            report.add_issue(
                "fps",
                Severity.WARNING,
                "FPS mismatch",
                expected=str(expected),
                actual=str(report.fps),
            )
        else:
            report.add_issue("fps", Severity.INFO, f"FPS OK: {report.fps}")

    def _check_codec(self, report: VideoQCReport) -> None:
        good_codecs = {"h264", "hevc", "h265", "av1"}
        if report.codec not in good_codecs:
            report.add_issue(
                "codec",
                Severity.WARNING,
                f"Unexpected codec: {report.codec}",
                expected=f"one of {good_codecs}",
            )
        else:
            report.add_issue("codec", Severity.INFO, f"Codec OK: {report.codec}")

    def _check_duration(self, report: VideoQCReport) -> None:
        if report.duration <= 0:
            report.add_issue("duration", Severity.CRITICAL, "Duration is zero or negative")
        elif report.duration > 600:
            report.add_issue(
                "duration", Severity.WARNING, f"Duration unusually long: {report.duration:.1f}s"
            )
        else:
            report.add_issue("duration", Severity.INFO, f"Duration OK: {report.duration:.1f}s")

    def _check_audio(self, report: VideoQCReport) -> None:
        if not report.audio_codec:
            report.add_issue("audio", Severity.WARNING, "No audio stream found")
        else:
            report.add_issue("audio", Severity.INFO, f"Audio OK: {report.audio_codec}")

    def _check_bitrate(self, report: VideoQCReport) -> None:
        try:
            br = int(report.bitrate)
            if br < 500000:
                report.add_issue("bitrate", Severity.WARNING, f"Very low bitrate: {br}")
            else:
                report.add_issue("bitrate", Severity.INFO, f"Bitrate OK: {br}")
        except (ValueError, TypeError):
            pass

    def _probe(self, path: Path) -> dict | None:
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "quiet",
                    "-print_format",
                    "json",
                    "-show_streams",
                    "-show_format",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode != 0:
                return None

            data = json.loads(result.stdout)
            video_stream = None
            audio_stream = None
            for s in data.get("streams", []):
                if s.get("codec_type") == "video" and not video_stream:
                    video_stream = s
                elif s.get("codec_type") == "audio" and not audio_stream:
                    audio_stream = s

            return {
                "video_stream": video_stream or {},
                "audio_stream": audio_stream or {},
                "format": data.get("format", {}),
            }
        except Exception as e:
            logger.error("ffprobe failed: %s", e)
            return None

    def _parse_fps(self, fps_str: str) -> float:
        try:
            if "/" in fps_str:
                num, den = fps_str.split("/")
                return float(num) / float(den) if float(den) > 0 else 0
            return float(fps_str)
        except (ValueError, ZeroDivisionError):
            return 0
