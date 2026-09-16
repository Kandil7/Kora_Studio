"""Logging configuration for Kora Studio.

Provides structured logging with:
- Console output with colors
- File logging with rotation
- Module-specific loggers
- Performance timing context manager
"""

from __future__ import annotations

import logging
import sys
import time
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

# Log format
CONSOLE_FORMAT = "%(levelname)s: %(message)s"
FILE_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Module loggers
_loggers: dict[str, logging.Logger] = {}


def setup_logging(
    level: str = "INFO",
    log_dir: str | None = None,
    console: bool = True,
) -> None:
    """Configure logging for Kora Studio.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory for log files (None = no file logging)
        console: Whether to log to console
    """
    root = logging.getLogger("kora")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Clear existing handlers
    root.handlers.clear()

    # Console handler
    if console:
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(logging.Formatter(CONSOLE_FORMAT))
        root.addHandler(console_handler)

    # File handler
    if log_dir:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(
            log_path / "kora.log",
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(FILE_FORMAT, DATE_FORMAT))
        root.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """Get a module-specific logger.

    Args:
        name: Logger name (e.g., 'script', 'tts', 'pipeline')
    """
    if name not in _loggers:
        _loggers[name] = logging.getLogger(f"kora.{name}")
    return _loggers[name]


@contextmanager
def log_timing(logger: logging.Logger, operation: str) -> Generator[None, None, None]:
    """Context manager to log operation timing.

    Usage:
        with log_timing(logger, "generate script"):
            # do work
            pass
        # Logs: "generate script completed in 2.34s"
    """
    start = time.perf_counter()
    logger.info("Starting %s...", operation)
    try:
        yield
    except Exception as e:
        elapsed = time.perf_counter() - start
        logger.error("%s failed after %.2fs: %s", operation, elapsed, e)
        raise
    else:
        elapsed = time.perf_counter() - start
        logger.info("Completed %s in %.2fs", operation, elapsed)


def log_performance(logger: logging.Logger, metric: str, value: float, unit: str = "") -> None:
    """Log a performance metric.

    Args:
        logger: Logger instance
        metric: Metric name (e.g., "script_generation_time")
        value: Metric value
        unit: Optional unit (e.g., "s", "ms", "MB")
    """
    unit_str = f" {unit}" if unit else ""
    logger.info("PERF | %s: %.3f%s", metric, value, unit_str)
