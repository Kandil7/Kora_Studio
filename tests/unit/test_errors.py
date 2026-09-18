"""Tests for structured error handling (kora/core/errors.py)."""

from __future__ import annotations

import httpx

from kora.core.errors import (
    ErrorCode,
    KoraError,
    classify_exception,
    classify_http_error,
)


class TestErrorCode:
    def test_all_codes_exist(self) -> None:
        codes = list(ErrorCode)
        assert len(codes) >= 15
        assert ErrorCode.PROVIDER_UNAVAILABLE in codes
        assert ErrorCode.UNEXPECTED_ERROR in codes


class TestKoraError:
    def test_str_with_engine(self) -> None:
        err = KoraError(code=ErrorCode.PROVIDER_TIMEOUT, message="too slow", engine="tts")
        s = str(err)
        assert "[PROVIDER_TIMEOUT]" in s
        assert "tts:" in s
        assert "too slow" in s

    def test_str_without_engine(self) -> None:
        err = KoraError(code=ErrorCode.OOM, message="ran out")
        s = str(err)
        assert "[OOM]" in s
        assert "ran out" in s
        # Should not have an engine prefix with colon
        assert ":" not in s.split("]")[0]

    def test_defaults(self) -> None:
        err = KoraError(code=ErrorCode.QC_FAILED, message="bad")
        assert err.engine == ""
        assert err.details == {}
        assert err.retryable is False
        assert err.original_error == ""


class TestClassifyHttpError:
    def test_404(self) -> None:
        assert classify_http_error(404) == ErrorCode.PROVIDER_UNAVAILABLE

    def test_408(self) -> None:
        assert classify_http_error(408) == ErrorCode.PROVIDER_TIMEOUT

    def test_503(self) -> None:
        assert classify_http_error(503) == ErrorCode.PROVIDER_UNAVAILABLE

    def test_400_client_error(self) -> None:
        assert classify_http_error(400) == ErrorCode.PROVIDER_HTTP_ERROR

    def test_422_client_error(self) -> None:
        assert classify_http_error(422) == ErrorCode.PROVIDER_HTTP_ERROR

    def test_500_server_error(self) -> None:
        assert classify_http_error(500) == ErrorCode.PROVIDER_HTTP_ERROR

    def test_502_server_error(self) -> None:
        assert classify_http_error(502) == ErrorCode.PROVIDER_HTTP_ERROR

    def test_unknown_code(self) -> None:
        assert classify_http_error(999) == ErrorCode.UNEXPECTED_ERROR


class TestClassifyException:
    def test_timeout(self) -> None:
        exc = httpx.TimeoutException("request timed out")
        err = classify_exception(exc, engine="ollama")
        assert err.code == ErrorCode.PROVIDER_TIMEOUT
        assert err.engine == "ollama"
        assert err.retryable is True

    def test_connect_error(self) -> None:
        exc = httpx.ConnectError("connection refused")
        err = classify_exception(exc, engine="comfyui")
        assert err.code == ErrorCode.PROVIDER_UNAVAILABLE
        assert err.engine == "comfyui"
        assert err.retryable is True

    def test_file_not_found(self) -> None:
        exc = FileNotFoundError("/tmp/missing.mp3")
        err = classify_exception(exc, engine="tts")
        assert err.code == ErrorCode.FILE_NOT_FOUND
        assert err.retryable is False

    def test_memory_error(self) -> None:
        exc = MemoryError("out of memory")
        err = classify_exception(exc, engine="visual")
        assert err.code == ErrorCode.OOM
        assert err.retryable is False

    def test_generic_exception(self) -> None:
        exc = ValueError("something wrong")
        err = classify_exception(exc, engine="script")
        assert err.code == ErrorCode.UNEXPECTED_ERROR
        assert err.retryable is False
        assert "something wrong" in err.original_error
