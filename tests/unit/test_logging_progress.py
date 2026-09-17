"""Tests for logging and progress tracking (P14).

Covers:
- Logger creation and configuration
- Timing context manager
- Performance logging
- ProgressTracker step management
- ETA calculation
- Summary generation
"""

import logging
import time

import pytest

from kora.core.logging import get_logger, log_performance, log_timing, setup_logging
from kora.core.progress import ProgressStep, ProgressTracker


class TestLogging:
    def test_setup_logging(self):
        setup_logging(level="DEBUG", console=False)
        logger = logging.getLogger("kora")
        assert logger.level == logging.DEBUG

    def test_get_logger(self):
        logger = get_logger("test_module")
        assert logger.name == "kora.test_module"
        assert isinstance(logger, logging.Logger)

    def test_get_logger_singleton(self):
        logger1 = get_logger("singleton_test")
        logger2 = get_logger("singleton_test")
        assert logger1 is logger2

    def test_log_timing_success(self):
        logger = get_logger("timing_test")
        with log_timing(logger, "test_operation"):
            time.sleep(0.01)
        # No exception = success

    def test_log_timing_failure(self):
        logger = get_logger("timing_fail_test")
        with pytest.raises(ValueError):
            with log_timing(logger, "failing_operation"):
                raise ValueError("test error")

    def test_log_performance(self, caplog):
        logger = get_logger("perf_test")
        with caplog.at_level(logging.INFO):
            log_performance(logger, "test_metric", 1.234, "s")
        assert "test_metric" in caplog.text
        assert "1.234" in caplog.text

    def test_setup_logging_with_console(self):
        setup_logging(level="WARNING", console=True)
        logger = logging.getLogger("kora")
        # Verify console handler was added
        has_stream_handler = any(
            isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
            for h in logger.handlers
        )
        assert has_stream_handler

    def test_setup_logging_with_file(self, tmp_path):
        log_dir = str(tmp_path / "logs")
        setup_logging(level="DEBUG", log_dir=log_dir, console=False)
        logger = logging.getLogger("kora")
        # Verify file handler was added
        has_file_handler = any(isinstance(h, logging.FileHandler) for h in logger.handlers)
        assert has_file_handler
        # Verify log file was created
        from pathlib import Path

        assert (Path(log_dir) / "kora.log").exists()


class TestProgressStep:
    def test_defaults(self):
        step = ProgressStep(name="test")
        assert step.name == "test"
        assert step.status == "pending"
        assert step.progress == 0.0

    def test_elapsed_seconds_not_started(self):
        step = ProgressStep(name="test")
        assert step.elapsed_seconds is None

    def test_elapsed_seconds_running(self):
        step = ProgressStep(name="test", started_at=time.perf_counter() - 1.0)
        elapsed = step.elapsed_seconds
        assert elapsed is not None
        assert elapsed >= 0.9

    def test_eta_no_progress(self):
        step = ProgressStep(name="test", progress=0.0)
        assert step.eta_seconds is None

    def test_eta_with_progress(self):
        step = ProgressStep(
            name="test",
            progress=0.5,
            started_at=time.perf_counter() - 1.0,
        )
        eta = step.eta_seconds
        assert eta is not None
        assert eta >= 0.9  # ~1s remaining


class TestProgressTracker:
    def test_init(self):
        tracker = ProgressTracker("Test Pipeline")
        assert tracker.name == "Test Pipeline"
        assert len(tracker.steps) == 0

    def test_add_step(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("step1")
        tracker.add_step("step2")
        assert len(tracker.steps) == 2

    def test_start(self):
        tracker = ProgressTracker("Test")
        tracker.start()
        assert tracker.started_at is not None

    def test_start_step(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("script")
        tracker.start_step("script")
        assert tracker.steps[0].status == "running"
        assert tracker.steps[0].started_at is not None

    def test_update_step(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("script")
        tracker.start_step("script")
        tracker.update_step("script", 0.5, "halfway")
        assert tracker.steps[0].progress == 0.5
        assert tracker.steps[0].message == "halfway"

    def test_complete_step(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("script")
        tracker.start_step("script")
        tracker.complete_step("script")
        assert tracker.steps[0].status == "completed"
        assert tracker.steps[0].progress == 1.0

    def test_fail_step(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("script")
        tracker.start_step("script")
        tracker.fail_step("script", "Ollama timeout")
        assert tracker.steps[0].status == "failed"
        assert tracker.steps[0].message == "Ollama timeout"

    def test_total_progress(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("a")
        tracker.add_step("b")
        tracker.start()
        tracker.update_step("a", 1.0)
        tracker.update_step("b", 0.5)
        assert tracker.total_progress == 0.75

    def test_completed_count(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("a")
        tracker.add_step("b")
        tracker.add_step("c")
        tracker.complete_step("a")
        tracker.complete_step("b")
        assert tracker.completed_count == 2

    def test_failed_count(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("a")
        tracker.add_step("b")
        tracker.complete_step("a")
        tracker.fail_step("b")
        assert tracker.failed_count == 1

    def test_eta(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("a")
        tracker.start()
        tracker.update_step("a", 0.5)
        eta = tracker.eta_seconds
        # Should be approximately equal to elapsed time
        assert eta is not None

    def test_get_summary(self):
        tracker = ProgressTracker("Test")
        tracker.add_step("a")
        tracker.add_step("b")
        tracker.start()
        tracker.complete_step("a")
        summary = tracker.get_summary()
        assert summary["name"] == "Test"
        assert summary["total_steps"] == 2
        assert summary["completed"] == 1

    def test_callback(self):
        tracker = ProgressTracker("Test")
        updates: list[ProgressStep] = []
        tracker.set_update_callback(updates.append)
        tracker.add_step("a")
        tracker.start_step("a")
        assert len(updates) == 1
        assert updates[0].name == "a"
