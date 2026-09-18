"""Conftest for integration tests — registers --run-live flag."""

from __future__ import annotations


def pytest_addoption(parser) -> None:
    parser.addoption(
        "--run-live",
        action="store_true",
        default=False,
        help="Run live integration tests (requires Ollama + edge-tts + FFmpeg)",
    )


def pytest_configure(config) -> None:
    config.addinivalue_line(
        "markers",
        "live: marks tests as live (deselect with '-m not live')",
    )
