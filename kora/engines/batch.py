"""Batch processing engine — multi-episode production queue.

Handles:
- Episode queue management
- Sequential/parallel processing
- Progress tracking across episodes
- Resource management (GPU, disk)
- Retry logic for failed episodes

Reference: docs/GOLDEN-EPISODE-CRITERIA.md
"""

from __future__ import annotations

import json
import time
from enum import StrEnum
from pathlib import Path
from typing import Callable

from pydantic import BaseModel, Field


class BatchStatus(StrEnum):
    """Batch job status."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EpisodeJobStatus(StrEnum):
    """Individual episode job status."""

    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


class EpisodeJob(BaseModel):
    """A single episode job in the batch."""

    episode_id: str
    brief_path: str
    status: EpisodeJobStatus = EpisodeJobStatus.QUEUED
    attempts: int = 0
    max_attempts: int = 3
    error: str | None = None
    started_at: float | None = None
    completed_at: float | None = None
    output_path: str | None = None

    @property
    def elapsed_seconds(self) -> float | None:
        if self.started_at is None:
            return None
        end = self.completed_at or time.perf_counter()
        return end - self.started_at

    @property
    def can_retry(self) -> bool:
        return self.attempts < self.max_attempts and self.status == EpisodeJobStatus.FAILED


class BatchJob(BaseModel):
    """A batch processing job containing multiple episodes."""

    id: str
    name: str = ""
    status: BatchStatus = BatchStatus.PENDING
    episodes: list[EpisodeJob] = Field(default_factory=list)
    created_at: float = Field(default_factory=time.perf_counter)
    started_at: float | None = None
    completed_at: float | None = None
    output_dir: str = "projects/.kora/batch"

    @property
    def total_episodes(self) -> int:
        return len(self.episodes)

    @property
    def completed_count(self) -> int:
        return sum(1 for e in self.episodes if e.status == EpisodeJobStatus.COMPLETED)

    @property
    def failed_count(self) -> int:
        return sum(1 for e in self.episodes if e.status == EpisodeJobStatus.FAILED)

    @property
    def progress_percentage(self) -> float:
        if not self.episodes:
            return 0.0
        return (self.completed_count / len(self.episodes)) * 100

    @property
    def elapsed_seconds(self) -> float | None:
        if self.started_at is None:
            return None
        end = self.completed_at or time.perf_counter()
        return end - self.started_at

    @property
    def eta_seconds(self) -> float | None:
        if self.completed_count == 0 or self.completed_count == len(self.episodes):
            return None
        elapsed = self.elapsed_seconds
        if elapsed is None:
            return None
        remaining = len(self.episodes) - self.completed_count
        return elapsed * (remaining / self.completed_count)

    def get_summary(self) -> dict[str, str | int | float]:
        return {
            "id": self.id,
            "status": self.status.value,
            "total": self.total_episodes,
            "completed": self.completed_count,
            "failed": self.failed_count,
            "progress": f"{self.progress_percentage:.1f}%",
            "elapsed": f"{self.elapsed_seconds or 0:.1f}s",
        }


class BatchConfig(BaseModel):
    """Configuration for batch processing."""

    max_concurrent: int = 1  # Episodes to process concurrently
    max_retries: int = 3
    retry_delay_seconds: float = 5.0
    output_dir: str = "projects/.kora/batch"
    stop_on_failure: bool = False


class BatchProcessor:
    """Processes batches of episodes.

    Supports sequential and concurrent processing with retry logic.
    """

    def __init__(self, config: BatchConfig | None = None) -> None:
        self._config = config or BatchConfig()
        self._output_dir = Path(self._config.output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._on_episode_complete: Callable[[EpisodeJob], None] | None = None
        self._on_episode_fail: Callable[[EpisodeJob], None] | None = None

    def set_callbacks(
        self,
        on_complete: Callable[[EpisodeJob], None] | None = None,
        on_fail: Callable[[EpisodeJob], None] | None = None,
    ) -> None:
        """Set callbacks for episode completion/failure."""
        self._on_episode_complete = on_complete
        self._on_episode_fail = on_fail

    def create_batch(self, name: str, brief_paths: list[str]) -> BatchJob:
        """Create a new batch job from brief files."""
        import uuid

        batch_id = f"batch_{uuid.uuid4().hex[:8]}"
        episodes = [
            EpisodeJob(
                episode_id=f"ep_{i:04d}",
                brief_path=path,
                max_attempts=self._config.max_retries,
            )
            for i, path in enumerate(brief_paths)
        ]

        return BatchJob(
            id=batch_id,
            name=name,
            episodes=episodes,
            output_dir=self._config.output_dir,
        )

    def save_batch(self, batch: BatchJob) -> Path:
        """Save batch state to disk."""
        batch_file = self._output_dir / f"{batch.id}.json"
        batch_file.write_text(
            batch.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return batch_file

    def load_batch(self, batch_id: str) -> BatchJob | None:
        """Load batch state from disk."""
        batch_file = self._output_dir / f"{batch_id}.json"
        if not batch_file.exists():
            return None
        data = batch_file.read_text(encoding="utf-8")
        return BatchJob.model_validate_json(data)

    def process_batch(
        self,
        batch: BatchJob,
        process_fn: Callable[[EpisodeJob], str],
    ) -> BatchJob:
        """Process all episodes in the batch.

        Args:
            batch: The batch job to process
            process_fn: Function that processes an episode and returns output path

        Returns:
            Updated batch with results
        """
        batch.status = BatchStatus.RUNNING
        batch.started_at = time.perf_counter()

        for episode in batch.episodes:
            if batch.status == BatchStatus.CANCELLED:
                episode.status = EpisodeJobStatus.SKIPPED
                continue

            if batch.status == BatchStatus.FAILED:
                episode.status = EpisodeJobStatus.SKIPPED
                continue

            if episode.status == EpisodeJobStatus.COMPLETED:
                continue

            self._process_episode(episode, process_fn)
            self.save_batch(batch)

            if self._on_episode_complete and episode.status == EpisodeJobStatus.COMPLETED:
                self._on_episode_complete(episode)
            elif self._on_episode_fail and episode.status == EpisodeJobStatus.FAILED:
                self._on_episode_fail(episode)

            if self._config.stop_on_failure and episode.status == EpisodeJobStatus.FAILED:
                batch.status = BatchStatus.FAILED
                continue

        if batch.status == BatchStatus.RUNNING:
            batch.status = BatchStatus.COMPLETED

        batch.completed_at = time.perf_counter()
        self.save_batch(batch)

        return batch

    def _process_episode(
        self,
        episode: EpisodeJob,
        process_fn: Callable[[EpisodeJob], str],
    ) -> None:
        """Process a single episode with retry logic."""
        episode.status = EpisodeJobStatus.RUNNING
        episode.started_at = time.perf_counter()

        while episode.attempts < episode.max_attempts:
            episode.attempts += 1
            try:
                output_path = process_fn(episode)
                episode.output_path = output_path
                episode.status = EpisodeJobStatus.COMPLETED
                episode.completed_at = time.perf_counter()
                return
            except Exception as e:
                episode.error = str(e)
                if episode.attempts < episode.max_attempts:
                    episode.status = EpisodeJobStatus.RETRYING
                    time.sleep(self._config.retry_delay_seconds)
                else:
                    episode.status = EpisodeJobStatus.FAILED
                    episode.completed_at = time.perf_counter()

    def retry_failed(self, batch: BatchJob, process_fn: Callable[[EpisodeJob], str]) -> BatchJob:
        """Retry all failed episodes in the batch."""
        for episode in batch.episodes:
            if episode.status == EpisodeJobStatus.FAILED:
                # Reset for retry regardless of previous attempts
                episode.status = EpisodeJobStatus.QUEUED
                episode.attempts = 0
                episode.error = None
                episode.started_at = None
                episode.completed_at = None

        # Reset batch status for reprocessing
        batch.status = BatchStatus.PENDING
        batch.started_at = None
        batch.completed_at = None

        return self.process_batch(batch, process_fn)

    def cancel_batch(self, batch: BatchJob) -> BatchJob:
        """Cancel the batch processing."""
        batch.status = BatchStatus.CANCELLED
        self.save_batch(batch)
        return batch

    def pause_batch(self, batch: BatchJob) -> BatchJob:
        """Pause the batch processing."""
        batch.status = BatchStatus.PAUSED
        self.save_batch(batch)
        return batch

    def resume_batch(self, batch: BatchJob, process_fn: Callable[[EpisodeJob], str]) -> BatchJob:
        """Resume paused batch processing."""
        return self.process_batch(batch, process_fn)

    def list_batches(self) -> list[dict[str, str | int]]:
        """List all saved batches."""
        batches = []
        for batch_file in self._output_dir.glob("batch_*.json"):
            try:
                data = batch_file.read_text(encoding="utf-8")
                batch = BatchJob.model_validate_json(data)
                batches.append(
                    {
                        "id": batch.id,
                        "name": batch.name,
                        "status": batch.status.value,
                        "episodes": batch.total_episodes,
                        "progress": f"{batch.progress_percentage:.1f}%",
                    }
                )
            except Exception:
                continue
        return batches
