"""Retry and error recovery — failure taxonomy and retry logic.

Reference: docs/30-error-taxonomy.md
"""

from __future__ import annotations

import time
from collections.abc import Callable
from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class ErrorCategory(StrEnum):
    """Error categories from docs/30-error-taxonomy.md."""

    ENV = "ENV"
    MODEL = "MODEL"
    WORKFLOW = "WORKFLOW"
    RESOURCE = "RESOURCE"
    PROVIDER = "PROVIDER"
    CONTENT = "CONTENT"
    PUBLISH = "PUBLISH"


class RetryClass(StrEnum):
    """Retry classification."""

    TRANSIENT = "TRANSIENT"
    DEGRADED_RETRY = "DEGRADED_RETRY"
    NON_RETRYABLE = "NON_RETRYABLE"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    BLOCKED = "BLOCKED"


class KoraError(BaseModel):
    """Structured error with category and retry class."""

    code: str
    category: ErrorCategory
    retry_class: RetryClass
    message: str
    details: str = ""
    recoverable: bool = False


# Error code definitions
ERROR_CODES: dict[str, KoraError] = {
    # ENV
    "ENV_GPU_UNAVAILABLE": KoraError(
        code="ENV_GPU_UNAVAILABLE",
        category=ErrorCategory.ENV,
        retry_class=RetryClass.NON_RETRYABLE,
        message="GPU not available",
    ),
    "ENV_DRIVER_INCOMPATIBLE": KoraError(
        code="ENV_DRIVER_INCOMPATIBLE",
        category=ErrorCategory.ENV,
        retry_class=RetryClass.BLOCKED,
        message="Driver incompatible",
    ),
    # MODEL
    "MODEL_NOT_FOUND": KoraError(
        code="MODEL_NOT_FOUND",
        category=ErrorCategory.MODEL,
        retry_class=RetryClass.NON_RETRYABLE,
        message="Model not found",
    ),
    "MODEL_INCOMPATIBLE": KoraError(
        code="MODEL_INCOMPATIBLE",
        category=ErrorCategory.MODEL,
        retry_class=RetryClass.BLOCKED,
        message="Model incompatible with hardware",
    ),
    # RESOURCE
    "RESOURCE_VRAM_OOM": KoraError(
        code="RESOURCE_VRAM_OOM",
        category=ErrorCategory.RESOURCE,
        retry_class=RetryClass.DEGRADED_RETRY,
        message="VRAM out of memory",
        recoverable=True,
    ),
    "RESOURCE_DISK_LOW": KoraError(
        code="RESOURCE_DISK_LOW",
        category=ErrorCategory.RESOURCE,
        retry_class=RetryClass.NON_RETRYABLE,
        message="Disk space low",
    ),
    # PROVIDER
    "PROVIDER_UNAVAILABLE": KoraError(
        code="PROVIDER_UNAVAILABLE",
        category=ErrorCategory.PROVIDER,
        retry_class=RetryClass.TRANSIENT,
        message="Provider unavailable",
        recoverable=True,
    ),
    "PROVIDER_TIMEOUT": KoraError(
        code="PROVIDER_TIMEOUT",
        category=ErrorCategory.PROVIDER,
        retry_class=RetryClass.TRANSIENT,
        message="Provider timeout",
        recoverable=True,
    ),
    # CONTENT
    "CONTENT_QC_BLOCKED": KoraError(
        code="CONTENT_QC_BLOCKED",
        category=ErrorCategory.CONTENT,
        retry_class=RetryClass.HUMAN_REVIEW,
        message="QC blocked — requires human review",
    ),
}


class RetryPolicy(BaseModel):
    """Retry policy configuration."""

    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 30.0
    exponential_base: float = 2.0
    retry_on: list[RetryClass] = (
        RetryClass.TRANSIENT,
        RetryClass.DEGRADED_RETRY,
    )


class RetryResult(BaseModel):
    """Result of a retry operation."""

    success: bool
    result: Any = None
    attempts: int = 0
    total_time: float = 0.0
    last_error: str = ""


def with_retry(
    func: Callable[..., Any],
    *args: Any,
    policy: RetryPolicy | None = None,
    **kwargs: Any,
) -> RetryResult:
    """Execute a function with retry logic.

    Retries on TRANSIENT and DEGRADED_RETRY errors.
    Respects max_retries, exponential backoff, and max_delay.
    """
    policy = policy or RetryPolicy()
    last_error = ""
    start_time = time.time()

    for attempt in range(1, policy.max_retries + 1):
        try:
            result = func(*args, **kwargs)
            return RetryResult(
                success=True,
                result=result,
                attempts=attempt,
                total_time=time.time() - start_time,
            )
        except Exception as e:
            last_error = str(e)
            if attempt < policy.max_retries:
                delay = min(
                    policy.base_delay * (policy.exponential_base ** (attempt - 1)),
                    policy.max_delay,
                )
                time.sleep(delay)

    return RetryResult(
        success=False,
        attempts=policy.max_retries,
        total_time=time.time() - start_time,
        last_error=last_error,
    )


def classify_error(error: Exception) -> KoraError:
    """Classify an exception into a KoraError."""
    error_msg = str(error).lower()

    if "oom" in error_msg or "out of memory" in error_msg:
        return ERROR_CODES["RESOURCE_VRAM_OOM"]
    if "timeout" in error_msg:
        return ERROR_CODES["PROVIDER_TIMEOUT"]
    if "connection" in error_msg or "unavailable" in error_msg:
        return ERROR_CODES["PROVIDER_UNAVAILABLE"]
    if "not found" in error_msg:
        return ERROR_CODES["MODEL_NOT_FOUND"]

    # Default: non-retryable
    return KoraError(
        code="UNKNOWN",
        category=ErrorCategory.ENV,
        retry_class=RetryClass.NON_RETRYABLE,
        message=str(error),
    )
