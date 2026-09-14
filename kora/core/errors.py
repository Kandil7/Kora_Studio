"""Structured error handling for Kora Studio engines.

Reference: docs/30-error-taxonomy.md
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class ErrorCode(StrEnum):
    """Structured error codes for all engines."""

    # Provider errors
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    PROVIDER_TIMEOUT = "PROVIDER_TIMEOUT"
    PROVIDER_HTTP_ERROR = "PROVIDER_HTTP_ERROR"

    # LLM errors
    LLM_GENERATION_FAILED = "LLM_GENERATION_FAILED"
    LLM_INVALID_OUTPUT = "LLM_INVALID_OUTPUT"
    LLM_JSON_PARSE_ERROR = "LLM_JSON_PARSE_ERROR"

    # TTS errors
    TTS_SYNTHESIS_FAILED = "TTS_SYNTHESIS_FAILED"
    TTS_AUDIO_TOO_SHORT = "TTS_AUDIO_TOO_SHORT"

    # Visual errors
    VISUAL_GENERATION_FAILED = "VISUAL_GENERATION_FAILED"
    VISUAL_INSUFFICIENT_VRAM = "VISUAL_INSUFFICIENT_VRAM"

    # QC errors
    QC_FAILED = "QC_FAILED"
    QC_BLOCKER_FOUND = "QC_BLOCKER_FOUND"

    # Pipeline errors
    PIPELINE_STEP_FAILED = "PIPELINE_STEP_FAILED"
    PIPELINE_INVALID_STATE = "PIPELINE_INVALID_STATE"

    # System errors
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    DISK_FULL = "DISK_FULL"
    OOM = "OOM"

    # Unexpected
    UNEXPECTED_ERROR = "UNEXPECTED_ERROR"


class KoraError(BaseModel):
    """Structured error with context."""

    code: ErrorCode
    message: str
    engine: str = ""
    details: dict[str, Any] = {}
    retryable: bool = False
    original_error: str = ""

    def __str__(self) -> str:
        parts = [f"[{self.code.value}]"]
        if self.engine:
            parts.append(f"{self.engine}:")
        parts.append(self.message)
        return " ".join(parts)


def classify_http_error(status_code: int) -> ErrorCode:
    """Classify HTTP status codes to error codes."""
    if status_code == 404:
        return ErrorCode.PROVIDER_UNAVAILABLE
    elif status_code == 408:
        return ErrorCode.PROVIDER_TIMEOUT
    elif status_code == 503:
        return ErrorCode.PROVIDER_UNAVAILABLE
    elif 400 <= status_code < 500:
        return ErrorCode.PROVIDER_HTTP_ERROR
    elif 500 <= status_code < 600:
        return ErrorCode.PROVIDER_HTTP_ERROR
    return ErrorCode.UNEXPECTED_ERROR


def classify_exception(exc: Exception, engine: str = "") -> KoraError:
    """Classify Python exceptions to KoraError."""
    import httpx

    if isinstance(exc, httpx.TimeoutException):
        return KoraError(
            code=ErrorCode.PROVIDER_TIMEOUT,
            message=f"Request timed out: {exc}",
            engine=engine,
            retryable=True,
            original_error=str(exc),
        )
    elif isinstance(exc, httpx.ConnectError):
        return KoraError(
            code=ErrorCode.PROVIDER_UNAVAILABLE,
            message=f"Connection refused: {exc}",
            engine=engine,
            retryable=True,
            original_error=str(exc),
        )
    elif isinstance(exc, FileNotFoundError):
        return KoraError(
            code=ErrorCode.FILE_NOT_FOUND,
            message=f"File not found: {exc}",
            engine=engine,
            retryable=False,
            original_error=str(exc),
        )
    elif isinstance(exc, MemoryError):
        return KoraError(
            code=ErrorCode.OOM,
            message=f"Out of memory: {exc}",
            engine=engine,
            retryable=False,
            original_error=str(exc),
        )
    else:
        return KoraError(
            code=ErrorCode.UNEXPECTED_ERROR,
            message=f"Unexpected error: {exc}",
            engine=engine,
            retryable=False,
            original_error=str(exc),
        )
