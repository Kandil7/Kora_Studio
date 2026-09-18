"""Tests for batch processing engine (P15).

Covers:
- BatchJob creation and status tracking
- EpisodeJob lifecycle
- Batch processing with retry logic
- Pause/resume/cancel operations
- Progress and ETA calculation
- Callbacks for completion/failure
- Save/load batch state
"""

import time

import pytest

from kora.engines.batch import (
    BatchConfig,
    BatchJob,
    BatchProcessor,
    BatchStatus,
    EpisodeJob,
    EpisodeJobStatus,
)


class TestEpisodeJob:
    def test_defaults(self):
        job = EpisodeJob(episode_id="ep01", brief_path="brief.md")
        assert job.status == EpisodeJobStatus.QUEUED
        assert job.attempts == 0
        # can_retry is True only when FAILED and attempts < max
        assert job.can_retry is False  # Not failed yet

    def test_can_retry_when_failed(self):
        job = EpisodeJob(
            episode_id="ep01",
            brief_path="brief.md",
            status=EpisodeJobStatus.FAILED,
            attempts=1,
            max_attempts=3,
        )
        assert job.can_retry is True

    def test_can_retry_exceeded(self):
        job = EpisodeJob(
            episode_id="ep01",
            brief_path="brief.md",
            status=EpisodeJobStatus.FAILED,
            attempts=3,
            max_attempts=3,
        )
        assert job.can_retry is False

    def test_can_retry_not_failed(self):
        job = EpisodeJob(
            episode_id="ep01",
            brief_path="brief.md",
            status=EpisodeJobStatus.COMPLETED,
            attempts=1,
            max_attempts=3,
        )
        assert job.can_retry is False

    def test_elapsed_seconds(self):
        job = EpisodeJob(
            episode_id="ep01",
            brief_path="brief.md",
            started_at=time.perf_counter() - 1.0,
        )
        elapsed = job.elapsed_seconds
        assert elapsed is not None
        assert elapsed >= 0.9


class TestBatchJob:
    def test_defaults(self):
        batch = BatchJob(id="batch_001")
        assert batch.status == BatchStatus.PENDING
        assert batch.total_episodes == 0

    def test_progress(self):
        batch = BatchJob(
            id="batch_001",
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md", status=EpisodeJobStatus.COMPLETED),
                EpisodeJob(episode_id="ep2", brief_path="b.md", status=EpisodeJobStatus.COMPLETED),
                EpisodeJob(episode_id="ep3", brief_path="c.md", status=EpisodeJobStatus.QUEUED),
            ],
        )
        assert batch.progress_percentage == pytest.approx(66.67, abs=0.1)
        assert batch.completed_count == 2
        assert batch.failed_count == 0

    def test_get_summary(self):
        batch = BatchJob(
            id="batch_001",
            name="Test Batch",
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md", status=EpisodeJobStatus.COMPLETED),
            ],
        )
        summary = batch.get_summary()
        assert summary["id"] == "batch_001"
        assert summary["completed"] == 1


class TestBatchProcessor:
    def test_init(self, tmp_path):
        BatchProcessor(BatchConfig(output_dir=str(tmp_path / "batch")))
        assert (tmp_path / "batch").exists()

    def test_create_batch(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md", "b.md", "c.md"])
        assert batch.total_episodes == 3
        assert batch.episodes[0].episode_id == "ep_0000"
        assert batch.episodes[1].episode_id == "ep_0001"

    def test_save_load_batch(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md"])
        processor.save_batch(batch)

        loaded = processor.load_batch(batch.id)
        assert loaded is not None
        assert loaded.id == batch.id

    def test_load_missing_batch(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        loaded = processor.load_batch("nonexistent")
        assert loaded is None

    def test_process_batch_success(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md", "b.md"])

        def process_fn(job: EpisodeJob) -> str:
            return f"/output/{job.episode_id}.mp4"

        result = processor.process_batch(batch, process_fn)
        assert result.status == BatchStatus.COMPLETED
        assert result.completed_count == 2
        assert result.episodes[0].output_path == "/output/ep_0000.mp4"

    def test_process_batch_with_failure(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path), max_retries=2))
        batch = processor.create_batch("Test", ["a.md"])

        def process_fn(job: EpisodeJob) -> str:
            raise RuntimeError("Processing failed")

        result = processor.process_batch(batch, process_fn)
        assert result.status == BatchStatus.COMPLETED  # Continues even with failures
        assert result.episodes[0].status == EpisodeJobStatus.FAILED
        assert result.episodes[0].attempts == 2

    def test_process_batch_stop_on_failure(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path), stop_on_failure=True))
        batch = processor.create_batch("Test", ["a.md", "b.md"])

        def process_fn(job: EpisodeJob) -> str:
            raise RuntimeError("Failed")

        result = processor.process_batch(batch, process_fn)
        assert result.status == BatchStatus.FAILED
        assert result.episodes[0].status == EpisodeJobStatus.FAILED
        assert result.episodes[1].status == EpisodeJobStatus.SKIPPED

    def test_retry_failed(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path), max_retries=1))
        batch = processor.create_batch("Test", ["a.md"])

        # First run fails
        def fail_fn(job: EpisodeJob) -> str:
            raise RuntimeError("Failed")

        processor.process_batch(batch, fail_fn)
        assert batch.episodes[0].status == EpisodeJobStatus.FAILED

        # Retry succeeds
        def success_fn(job: EpisodeJob) -> str:
            return "/output/success.mp4"

        result = processor.retry_failed(batch, success_fn)
        assert result.episodes[0].status == EpisodeJobStatus.COMPLETED

    def test_cancel_batch(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md", "b.md"])

        # Cancel before processing
        result = processor.cancel_batch(batch)
        assert result.status == BatchStatus.CANCELLED

    def test_callbacks(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        completed: list[EpisodeJob] = []
        processor.set_callbacks(on_complete=completed.append)

        batch = processor.create_batch("Test", ["a.md"])

        def process_fn(job: EpisodeJob) -> str:
            return "/output/success.mp4"

        processor.process_batch(batch, process_fn)
        assert len(completed) == 1
        assert completed[0].episode_id == "ep_0000"

    def test_list_batches(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch1 = processor.create_batch("Batch 1", ["a.md"])
        processor.save_batch(batch1)
        time.sleep(0.01)  # Ensure different timestamps
        batch2 = processor.create_batch("Batch 2", ["b.md"])
        processor.save_batch(batch2)

        batches = processor.list_batches()
        assert len(batches) == 2


class TestEpisodeJobEdgeCases:
    def test_elapsed_seconds_with_completed_at(self):
        job = EpisodeJob(
            episode_id="ep01",
            brief_path="brief.md",
            started_at=time.perf_counter() - 2.0,
            completed_at=time.perf_counter() - 1.0,
        )
        elapsed = job.elapsed_seconds
        assert elapsed is not None
        assert elapsed >= 0.9

    def test_elapsed_seconds_none_when_no_start(self):
        job = EpisodeJob(episode_id="ep01", brief_path="brief.md")
        assert job.elapsed_seconds is None


class TestBatchJobEdgeCases:
    def test_progress_percentage_empty_episodes(self):
        batch = BatchJob(id="batch_empty")
        assert batch.progress_percentage == 0.0

    def test_elapsed_seconds_with_completed_at(self):
        batch = BatchJob(
            id="batch_001",
            started_at=time.perf_counter() - 2.0,
            completed_at=time.perf_counter() - 1.0,
        )
        elapsed = batch.elapsed_seconds
        assert elapsed is not None
        assert elapsed >= 0.9

    def test_elapsed_seconds_none_when_no_start(self):
        batch = BatchJob(id="batch_001")
        assert batch.elapsed_seconds is None

    def test_eta_seconds_zero_completed(self):
        batch = BatchJob(
            id="batch_001",
            started_at=time.perf_counter() - 1.0,
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md"),
            ],
        )
        assert batch.eta_seconds is None

    def test_eta_seconds_all_completed(self):
        batch = BatchJob(
            id="batch_001",
            started_at=time.perf_counter() - 1.0,
            completed_at=time.perf_counter(),
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md", status=EpisodeJobStatus.COMPLETED),
            ],
        )
        assert batch.eta_seconds is None

    def test_eta_seconds_partial(self):
        batch = BatchJob(
            id="batch_001",
            started_at=time.perf_counter() - 4.0,
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md", status=EpisodeJobStatus.COMPLETED),
                EpisodeJob(episode_id="ep2", brief_path="b.md"),
            ],
        )
        eta = batch.eta_seconds
        assert eta is not None
        assert eta > 0

    def test_eta_seconds_no_started_at(self):
        batch = BatchJob(
            id="batch_001",
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md", status=EpisodeJobStatus.COMPLETED),
                EpisodeJob(episode_id="ep2", brief_path="b.md"),
            ],
        )
        assert batch.eta_seconds is None

    def test_failed_count(self):
        batch = BatchJob(
            id="batch_001",
            episodes=[
                EpisodeJob(episode_id="ep1", brief_path="a.md", status=EpisodeJobStatus.FAILED),
                EpisodeJob(episode_id="ep2", brief_path="b.md"),
            ],
        )
        assert batch.failed_count == 1


class TestBatchProcessorAdvanced:
    def test_pause_batch(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md"])
        result = processor.pause_batch(batch)
        assert result.status == BatchStatus.PAUSED

    def test_resume_batch(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md"])
        batch.status = BatchStatus.PAUSED

        def process_fn(job: EpisodeJob) -> str:
            return "/output/resumed.mp4"

        result = processor.resume_batch(batch, process_fn)
        assert result.status == BatchStatus.COMPLETED
        assert result.episodes[0].output_path == "/output/resumed.mp4"

    def test_on_fail_callback(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path), max_retries=1))
        failed: list[EpisodeJob] = []
        processor.set_callbacks(on_fail=failed.append)

        batch = processor.create_batch("Test", ["a.md"])

        def fail_fn(job: EpisodeJob) -> str:
            raise RuntimeError("boom")

        processor.process_batch(batch, fail_fn)
        assert len(failed) == 1
        assert failed[0].episode_id == "ep_0000"

    def test_cancelled_batch_skips_episodes(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md", "b.md"])

        def process_fn_with_cancel(job: EpisodeJob) -> str:
            batch.status = BatchStatus.CANCELLED
            return "/output/out.mp4"

        result = processor.process_batch(batch, process_fn_with_cancel)
        assert result.episodes[0].status == EpisodeJobStatus.COMPLETED
        assert result.episodes[1].status == EpisodeJobStatus.SKIPPED

    def test_already_completed_episode_skipped(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md", "b.md"])
        batch.episodes[0].status = EpisodeJobStatus.COMPLETED

        def process_fn(job: EpisodeJob) -> str:
            return "/output/out.mp4"

        result = processor.process_batch(batch, process_fn)
        assert result.episodes[0].status == EpisodeJobStatus.COMPLETED
        assert result.episodes[1].status == EpisodeJobStatus.COMPLETED

    def test_list_batches_with_corrupted_file(self, tmp_path):
        processor = BatchProcessor(BatchConfig(output_dir=str(tmp_path)))
        batch = processor.create_batch("Test", ["a.md"])
        processor.save_batch(batch)

        corrupted = tmp_path / f"{batch.id}.json"
        corrupted.write_text("NOT VALID JSON {{{", encoding="utf-8")

        batches = processor.list_batches()
        assert len(batches) == 0


class TestBatchConfig:
    def test_defaults(self):
        config = BatchConfig()
        assert config.max_concurrent == 1
        assert config.max_retries == 3
        assert config.stop_on_failure is False

    def test_custom(self):
        config = BatchConfig(max_concurrent=2, max_retries=5, stop_on_failure=True)
        assert config.max_concurrent == 2
        assert config.max_retries == 5
        assert config.stop_on_failure is True
