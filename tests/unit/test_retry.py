"""Tests for retry module.

Reference: docs/30-error-taxonomy.md
"""

from __future__ import annotations

from kora.core.retry import (
    ErrorCategory,
    KoraError,
    RetryClass,
    RetryPolicy,
    classify_error,
    with_retry,
)


class TestErrorCategory:
    """Error categories."""

    def test_all_categories(self) -> None:
        cats = [c.value for c in ErrorCategory]
        assert "ENV" in cats
        assert "MODEL" in cats
        assert "RESOURCE" in cats
        assert "PROVIDER" in cats


class TestRetryClass:
    """Retry classifications."""

    def test_all_classes(self) -> None:
        classes = [c.value for c in RetryClass]
        assert "TRANSIENT" in classes
        assert "DEGRADED_RETRY" in classes
        assert "NON_RETRYABLE" in classes


class TestKoraError:
    """KoraError model."""

    def test_create(self) -> None:
        err = KoraError(
            code="TEST_001",
            category=ErrorCategory.ENV,
            retry_class=RetryClass.TRANSIENT,
            message="Test error",
        )
        assert err.code == "TEST_001"
        assert err.recoverable is False


class TestClassifyError:
    """classify_error function."""

    def test_oom(self) -> None:
        err = classify_error(Exception("CUDA OOM"))
        assert err.category == ErrorCategory.RESOURCE
        assert err.retry_class == RetryClass.DEGRADED_RETRY

    def test_timeout(self) -> None:
        err = classify_error(Exception("Connection timeout"))
        assert err.category == ErrorCategory.PROVIDER
        assert err.retry_class == RetryClass.TRANSIENT

    def test_unknown(self) -> None:
        err = classify_error(Exception("Something weird"))
        assert err.retry_class == RetryClass.NON_RETRYABLE


class TestWithRetry:
    """with_retry function."""

    def test_success_first_try(self) -> None:
        result = with_retry(lambda: "ok")
        assert result.success is True
        assert result.result == "ok"
        assert result.attempts == 1

    def test_success_after_retries(self) -> None:
        counter = {"n": 0}

        def flaky() -> str:
            counter["n"] += 1
            if counter["n"] < 3:
                raise Exception("Connection error")
            return "ok"

        result = with_retry(flaky, policy=RetryPolicy(max_retries=3, base_delay=0.01))
        assert result.success is True
        assert result.attempts == 3

    def test_failure_after_max_retries(self) -> None:
        def always_fail() -> None:
            raise Exception("Always fails")

        result = with_retry(
            always_fail,
            policy=RetryPolicy(max_retries=2, base_delay=0.01),
        )
        assert result.success is False
        assert result.attempts == 2


class TestRetryPolicy:
    """RetryPolicy model."""

    def test_defaults(self) -> None:
        p = RetryPolicy()
        assert p.max_retries == 3
        assert p.base_delay == 1.0

    def test_custom(self) -> None:
        p = RetryPolicy(max_retries=5, base_delay=0.5)
        assert p.max_retries == 5
