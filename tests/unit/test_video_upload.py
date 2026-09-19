"""Tests for video_upload engine."""

import os
from pathlib import Path

from kora.engines.video_upload import (
    TikTokUploader,
    UploadResult,
    UploadStatus,
    VideoUploadEngine,
    YouTubeUploader,
)


class TestUploadStatus:
    def test_statuses(self):
        assert UploadStatus.PENDING == "pending"
        assert UploadStatus.UPLOADING == "uploading"
        assert UploadStatus.PUBLISHED == "published"
        assert UploadStatus.FAILED == "failed"


class TestUploadResult:
    def test_default_result(self):
        result = UploadResult(platform="youtube")
        assert result.platform == "youtube"
        assert result.status == UploadStatus.PENDING
        assert result.video_id == ""


class TestYouTubeUploader:
    def setup_method(self):
        self.uploader = YouTubeUploader()

    def test_validate_missing_file(self):
        errors = self.uploader.validate_video("nonexistent.mp4")
        assert len(errors) == 1
        assert "not found" in errors[0].lower()

    def test_validate_unsupported_format(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("data")
        errors = self.uploader.validate_video(f)
        assert any("format" in e.lower() for e in errors)

    def test_validate_valid_format(self, tmp_path):
        f = tmp_path / "test.mp4"
        f.write_bytes(b"\x00" * 100)
        errors = self.uploader.validate_video(f)
        assert len(errors) == 0

    def test_prepare_metadata(self):
        meta = self.uploader.prepare_upload_metadata(
            title="Test",
            description="Desc",
            tags=["tag1"],
        )
        assert meta["snippet"]["title"] == "Test"
        assert meta["status"]["privacyStatus"] == "public"

    def test_upload_url(self):
        url = self.uploader.generate_upload_url("abc123")
        assert "abc123" in url
        assert "youtube.com" in url

    def test_max_file_size(self):
        assert self.uploader.MAX_FILE_SIZE == 5 * 1024 * 1024 * 1024


class TestTikTokUploader:
    def setup_method(self):
        self.uploader = TikTokUploader()

    def test_validate_missing_file(self):
        errors = self.uploader.validate_video("nonexistent.mp4")
        assert len(errors) == 1

    def test_validate_valid_format(self, tmp_path):
        f = tmp_path / "test.mp4"
        f.write_bytes(b"\x00" * 100)
        errors = self.uploader.validate_video(f)
        assert len(errors) == 0

    def test_prepare_metadata(self):
        meta = self.uploader.prepare_upload_metadata(
            title="Test",
            description="Desc",
            hashtags=["#fyp"],
        )
        assert meta["title"] == "Test"
        assert meta["privacy_level"] == "PUBLIC_TO_EVERYONE"


class TestVideoUploadEngine:
    def setup_method(self):
        self.engine = VideoUploadEngine()

    def test_validate_youtube(self, tmp_path):
        f = tmp_path / "test.mp4"
        f.write_bytes(b"\x00" * 100)
        errors = self.engine.validate_video(f, "youtube")
        assert len(errors) == 0

    def test_validate_tiktok(self, tmp_path):
        f = tmp_path / "test.mp4"
        f.write_bytes(b"\x00" * 100)
        errors = self.engine.validate_video(f, "tiktok")
        assert len(errors) == 0

    def test_validate_unknown_platform(self, tmp_path):
        f = tmp_path / "test.mp4"
        f.write_bytes(b"\x00" * 100)
        errors = self.engine.validate_video(f, "unknown")
        assert len(errors) == 1

    def test_upload_missing_file(self):
        result = self.engine.upload("nonexistent.mp4", "youtube", {})
        assert result.status == UploadStatus.FAILED

    def test_upload_history(self):
        self.engine._upload_history.append(UploadResult(platform="youtube"))
        self.engine._upload_history.append(UploadResult(platform="tiktok"))
        assert len(self.engine.get_upload_history()) == 2
        assert len(self.engine.get_upload_history("youtube")) == 1

    def test_optimal_upload_time_youtube(self):
        times = self.engine.calculate_optimal_upload_time("youtube")
        assert "Thursday" in times["best_days"]
        assert "14:00" in times["best_times"]

    def test_optimal_upload_time_tiktok(self):
        times = self.engine.calculate_optimal_upload_time("tiktok")
        assert "19:00" in times["best_times"]

    def test_optimal_upload_time_unknown(self):
        times = self.engine.calculate_optimal_upload_time("facebook")
        assert times["best_days"] == []
