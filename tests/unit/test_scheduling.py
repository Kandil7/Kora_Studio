"""Tests for episode scheduling engine.

Covers:
- EpisodeSchedule model
- PlatformSchedule model
- EpisodeScheduler CRUD
- Platform scheduling
- Status updates
- Publishing marks
- Conflict detection
- Season views
- Stats
"""

from kora.engines.scheduling import (
    EpisodeScheduler,
    EpisodeSchedule,
    EpisodeStatus,
    PlatformSchedule,
    PublishPlatform,
)


class TestPlatformSchedule:
    def test_defaults(self):
        ps = PlatformSchedule(
            platform=PublishPlatform.YOUTUBE,
            scheduled_datetime="2026-02-01T18:00:00",
        )
        assert ps.status == EpisodeStatus.PLANNED
        assert ps.platform_video_id is None


class TestEpisodeSchedule:
    def test_primary_platform(self):
        schedule = EpisodeSchedule(
            episode_id="ep01",
            title="Test",
            platforms=[
                PlatformSchedule(
                    platform=PublishPlatform.TIKTOK,
                    scheduled_datetime="2026-02-01T18:00:00",
                ),
                PlatformSchedule(
                    platform=PublishPlatform.YOUTUBE,
                    scheduled_datetime="2026-02-01T18:00:00",
                ),
            ],
        )
        assert schedule.primary_platform is not None
        assert schedule.primary_platform.platform == PublishPlatform.YOUTUBE

    def test_primary_platform_none(self):
        schedule = EpisodeSchedule(episode_id="ep01", title="Test")
        assert schedule.primary_platform is None

    def test_is_published(self):
        schedule = EpisodeSchedule(
            episode_id="ep01",
            title="Test",
            platforms=[
                PlatformSchedule(
                    platform=PublishPlatform.YOUTUBE,
                    scheduled_datetime="",
                    status=EpisodeStatus.PUBLISHED,
                ),
            ],
        )
        assert schedule.is_published is True

    def test_is_not_published(self):
        schedule = EpisodeSchedule(
            episode_id="ep01",
            title="Test",
            platforms=[
                PlatformSchedule(
                    platform=PublishPlatform.YOUTUBE,
                    scheduled_datetime="",
                    status=EpisodeStatus.SCHEDULED,
                ),
            ],
        )
        assert schedule.is_published is False

    def test_next_platform(self):
        schedule = EpisodeSchedule(
            episode_id="ep01",
            title="Test",
            platforms=[
                PlatformSchedule(
                    platform=PublishPlatform.YOUTUBE,
                    scheduled_datetime="",
                    status=EpisodeStatus.PUBLISHED,
                ),
                PlatformSchedule(
                    platform=PublishPlatform.TIKTOK,
                    scheduled_datetime="",
                    status=EpisodeStatus.SCHEDULED,
                ),
            ],
        )
        assert schedule.next_platform is not None
        assert schedule.next_platform.platform == PublishPlatform.TIKTOK


class TestEpisodeScheduler:
    def test_init_creates_dir(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        assert (tmp_path / "schedules").exists()
        assert scheduler.schedule_count == 0

    def test_create_schedule(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        schedule = scheduler.create_schedule("ep01", "First Episode", title_arabic="الحلقة الأولى")
        assert schedule.title == "First Episode"
        assert schedule.title_arabic == "الحلقة الأولى"
        assert scheduler.schedule_count == 1

    def test_create_schedule_with_platforms(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        schedule = scheduler.create_schedule(
            "ep01",
            "Test",
            platforms=[
                {"platform": "youtube", "scheduled_datetime": "2026-02-01T18:00:00"},
                {"platform": "tiktok", "scheduled_datetime": "2026-02-02T12:00:00"},
            ],
        )
        assert len(schedule.platforms) == 2

    def test_schedule_platform(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule("ep01", "Test")
        assert scheduler.schedule_platform("ep01", PublishPlatform.YOUTUBE, "2026-02-01T18:00:00")
        schedule = scheduler.get_schedule("ep01")
        assert schedule is not None
        assert schedule.status == EpisodeStatus.SCHEDULED

    def test_schedule_platform_nonexistent(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        assert not scheduler.schedule_platform(
            "nonexistent", PublishPlatform.YOUTUBE, "2026-02-01T18:00:00"
        )

    def test_update_status(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule("ep01", "Test")
        assert scheduler.update_status("ep01", EpisodeStatus.IN_SCRIPT)
        schedule = scheduler.get_schedule("ep01")
        assert schedule is not None
        assert schedule.status == EpisodeStatus.IN_SCRIPT

    def test_update_status_nonexistent(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        assert not scheduler.update_status("nonexistent", EpisodeStatus.IN_SCRIPT)

    def test_mark_published(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule(
            "ep01",
            "Test",
            platforms=[{"platform": "youtube", "scheduled_datetime": ""}],
        )
        assert scheduler.mark_published(
            "ep01", PublishPlatform.YOUTUBE, video_id="abc123", url="https://youtu.be/abc123"
        )
        schedule = scheduler.get_schedule("ep01")
        assert schedule is not None
        yt = next(p for p in schedule.platforms if p.platform == PublishPlatform.YOUTUBE)
        assert yt.status == EpisodeStatus.PUBLISHED
        assert yt.platform_video_id == "abc123"

    def test_mark_published_nonexistent(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        assert not scheduler.mark_published("nonexistent", PublishPlatform.YOUTUBE)

    def test_remove_schedule(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule("ep01", "Test")
        assert scheduler.remove_schedule("ep01")
        assert scheduler.schedule_count == 0

    def test_remove_nonexistent(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        assert not scheduler.remove_schedule("nonexistent")

    def test_get_upcoming(self, tmp_path):
        from datetime import datetime, timedelta

        scheduler = EpisodeScheduler(tmp_path / "schedules")
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT18:00:00")
        scheduler.create_schedule(
            "ep01",
            "Test",
            platforms=[{"platform": "youtube", "scheduled_datetime": tomorrow}],
        )
        upcoming = scheduler.get_upcoming(days=7)
        assert len(upcoming) == 1

    def test_detect_conflicts(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule(
            "ep01",
            "E1",
            platforms=[{"platform": "youtube", "scheduled_datetime": "2026-02-01T18:00:00"}],
        )
        scheduler.create_schedule(
            "ep02",
            "E2",
            platforms=[{"platform": "youtube", "scheduled_datetime": "2026-02-01T18:00:00"}],
        )
        conflicts = scheduler.detect_conflicts()
        assert len(conflicts) == 1
        assert conflicts[0].platform == PublishPlatform.YOUTUBE

    def test_no_conflicts(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule(
            "ep01",
            "E1",
            platforms=[{"platform": "youtube", "scheduled_datetime": "2026-02-01T18:00:00"}],
        )
        scheduler.create_schedule(
            "ep02",
            "E2",
            platforms=[{"platform": "youtube", "scheduled_datetime": "2026-02-02T18:00:00"}],
        )
        conflicts = scheduler.detect_conflicts()
        assert len(conflicts) == 0

    def test_get_season_schedule(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule("ep01", "E1", season=1, episode_number=1)
        scheduler.create_schedule("ep02", "E2", season=1, episode_number=2)
        scheduler.create_schedule("ep03", "E3", season=2, episode_number=1)

        s1 = scheduler.get_season_schedule(season=1)
        assert len(s1) == 2
        assert s1[0].episode_number < s1[1].episode_number

    def test_get_stats(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        scheduler.create_schedule("ep01", "E1")
        scheduler.create_schedule("ep02", "E2")
        scheduler.update_status("ep01", EpisodeStatus.READY)

        stats = scheduler.get_stats()
        assert stats["total"] == 2
        assert stats["by_status"]["planned"] == 1
        assert stats["by_status"]["ready"] == 1

    def test_persistence(self, tmp_path):
        s1 = EpisodeScheduler(tmp_path / "schedules")
        s1.create_schedule("ep01", "Persistent")

        s2 = EpisodeScheduler(tmp_path / "schedules")
        assert s2.schedule_count == 1
        assert s2.get_schedule("ep01") is not None

    def test_all_schedules(self, tmp_path):
        scheduler = EpisodeScheduler(tmp_path / "schedules")
        for i in range(5):
            scheduler.create_schedule(f"ep{i:02d}", f"Episode {i}")
        assert len(scheduler.all_schedules) == 5
