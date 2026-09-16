"""Progress tracking for long-running operations.

Provides:
- Progress bar wrapper for CLI
- Step-by-step progress for pipeline stages
- ETA calculation
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class ProgressStep:
    """A single step in a multi-step process."""

    name: str
    status: str = "pending"  # pending, running, completed, failed
    progress: float = 0.0  # 0.0 to 1.0
    message: str = ""
    started_at: float | None = None
    completed_at: float | None = None

    @property
    def elapsed_seconds(self) -> float | None:
        if self.started_at is None:
            return None
        end = self.completed_at or time.perf_counter()
        return end - self.started_at

    @property
    def eta_seconds(self) -> float | None:
        if self.progress <= 0 or self.progress >= 1:
            return None
        elapsed = self.elapsed_seconds
        if elapsed is None:
            return None
        remaining = 1.0 - self.progress
        return elapsed * (remaining / self.progress)


@dataclass
class ProgressTracker:
    """Tracks progress across multiple steps.

    Usage:
        tracker = ProgressTracker("Episode Assembly")
        tracker.add_step("script")
        tracker.add_step("tts")
        tracker.add_step("timeline")
        tracker.add_step("qc")

        tracker.start_step("script")
        # ... do work ...
        tracker.complete_step("script")

        tracker.start_step("tts")
        # ... do work ...
        tracker.complete_step("tts")
    """

    name: str
    steps: list[ProgressStep] = field(default_factory=list)
    started_at: float | None = None
    completed_at: float | None = None
    _on_update: Callable[[ProgressStep], None] | None = None

    def set_update_callback(self, callback: Callable[[ProgressStep], None]) -> None:
        """Set callback for progress updates."""
        self._on_update = callback

    def add_step(self, name: str) -> None:
        """Add a step to track."""
        self.steps.append(ProgressStep(name=name))

    def start(self) -> None:
        """Start tracking."""
        self.started_at = time.perf_counter()

    def start_step(self, name: str) -> None:
        """Mark a step as started."""
        for step in self.steps:
            if step.name == name:
                step.status = "running"
                step.started_at = time.perf_counter()
                self._notify(step)
                break

    def update_step(self, name: str, progress: float, message: str = "") -> None:
        """Update step progress (0.0 to 1.0)."""
        for step in self.steps:
            if step.name == name:
                step.progress = min(1.0, max(0.0, progress))
                step.message = message
                self._notify(step)
                break

    def complete_step(self, name: str) -> None:
        """Mark a step as completed."""
        for step in self.steps:
            if step.name == name:
                step.status = "completed"
                step.progress = 1.0
                step.completed_at = time.perf_counter()
                self._notify(step)
                break

    def fail_step(self, name: str, error: str = "") -> None:
        """Mark a step as failed."""
        for step in self.steps:
            if step.name == name:
                step.status = "failed"
                step.message = error
                step.completed_at = time.perf_counter()
                self._notify(step)
                break

    def complete(self) -> None:
        """Complete tracking."""
        self.completed_at = time.perf_counter()

    def _notify(self, step: ProgressStep) -> None:
        """Notify callback of step update."""
        if self._on_update:
            self._on_update(step)

    @property
    def total_progress(self) -> float:
        """Overall progress (0.0 to 1.0)."""
        if not self.steps:
            return 0.0
        return sum(s.progress for s in self.steps) / len(self.steps)

    @property
    def completed_count(self) -> int:
        """Number of completed steps."""
        return sum(1 for s in self.steps if s.status == "completed")

    @property
    def failed_count(self) -> int:
        """Number of failed steps."""
        return sum(1 for s in self.steps if s.status == "failed")

    @property
    def elapsed_seconds(self) -> float | None:
        if self.started_at is None:
            return None
        end = self.completed_at or time.perf_counter()
        return end - self.started_at

    @property
    def eta_seconds(self) -> float | None:
        progress = self.total_progress
        if progress <= 0 or progress >= 1:
            return None
        elapsed = self.elapsed_seconds
        if elapsed is None:
            return None
        remaining = 1.0 - progress
        return elapsed * (remaining / progress)

    def get_summary(self) -> dict[str, str | float | int]:
        """Get summary of tracking progress."""
        return {
            "name": self.name,
            "total_steps": len(self.steps),
            "completed": self.completed_count,
            "failed": self.failed_count,
            "progress": f"{self.total_progress * 100:.1f}%",
            "elapsed": f"{self.elapsed_seconds or 0:.1f}s",
        }
