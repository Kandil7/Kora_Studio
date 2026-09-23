"""Episode scheduling engine — release scheduling and platform coordination.

Manages episode release scheduling:
- Schedule episodes across platforms
- Coordinate release timing
- Track publish status
- Handle scheduling conflicts

Reference: ALAM_EL_KORA/CONTENT/weekly_workflow.md
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class PublishPlatform(StrEnum):
    """Publishing platforms."""

    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    SPOTIFY = "spotify"


class EpisodeStatus(StrEnum):
    """Episode production status."""

    PLANNED = "planned"
    IN_SCRIPT = "in_script"
    IN_TTS = "in_tts"
    IN_VISUAL = "in_visual"
    IN_COMPOSITING = "in_compositing"
    IN_QC = "in_qc"
    READY = "ready"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


class PlatformSchedule(BaseModel):
    """Schedule for a specific platform."""

    platform: PublishPlatform
    scheduled_datetime: str  # ISO datetime
    published_datetime: str | None = None
    status: EpisodeStatus = EpisodeStatus.PLANNED
    platform_video_id: str | None = None
    url: str | None = None
    notes: str = ""


class EpisodeSchedule(BaseModel):
    """Complete schedule for an episode across all platforms."""

    episode_id: str
    title: str
    title_arabic: str = ""
    universe: str = "PRIME"
    season: int = 1
    episode_number: int = 0
    status: EpisodeStatus = EpisodeStatus.PLANNED
    platforms: list[PlatformSchedule] = Field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    notes: str = ""

    @property
    def primary_platform(self) -> PlatformSchedule | None:
        """Get the primary (YouTube) platform schedule."""
        for p in self.platforms:
            if p.platform == PublishPlatform.YOUTUBE:
                return p
        return self.platforms[0] if self.platforms else None

    @property
    def is_published(self) -> bool:
        """Check if published on all platforms."""
        return all(p.status == EpisodeStatus.PUBLISHED for p in self.platforms)

    @property
    def next_platform(self) -> PlatformSchedule | None:
        """Get the next platform to publish on."""
        for p in self.platforms:
            if p.status not in (EpisodeStatus.PUBLISHED, EpisodeStatus.FAILED):
                return p
        return None


class SchedulingConflict(BaseModel):
    """A scheduling conflict."""

    episode_id_1: str
    episode_id_2: str
    platform: PublishPlatform
    conflicting_datetime: str
    resolution: str = ""


class EpisodeScheduler:
    """Episode scheduling manager.

    Data flow: plan episode → schedule platforms → track status → publish
    """

    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._schedules: dict[str, EpisodeSchedule] = {}
        self._schedules_file = self.data_dir / "episode_schedules.json"
        self._load()

    def _load(self) -> None:
        """Load schedules from disk."""
        if self._schedules_file.exists():
            data = json.loads(self._schedules_file.read_text(encoding="utf-8"))
            for s in data.get("schedules", []):
                schedule = EpisodeSchedule(**s)
                self._schedules[schedule.episode_id] = schedule
            logger.info("Loaded %d episode schedules", len(self._schedules))

    def _save(self) -> None:
        """Save schedules to disk."""
        data = {"schedules": [s.model_dump() for s in self._schedules.values()]}
        self._schedules_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def create_schedule(
        self,
        episode_id: str,
        title: str,
        title_arabic: str = "",
        universe: str = "PRIME",
        season: int = 1,
        episode_number: int = 0,
        platforms: list[dict] | None = None,
    ) -> EpisodeSchedule:
        """Create a new episode schedule."""
        now = datetime.now().isoformat()
        platform_schedules = []
        for p in platforms or []:
            platform_schedules.append(
                PlatformSchedule(
                    platform=PublishPlatform(p.get("platform", "youtube")),
                    scheduled_datetime=p.get("scheduled_datetime", ""),
                )
            )

        schedule = EpisodeSchedule(
            episode_id=episode_id,
            title=title,
            title_arabic=title_arabic,
            universe=universe,
            season=season,
            episode_number=episode_number,
            platforms=platform_schedules,
            created_at=now,
            updated_at=now,
        )
        self._schedules[episode_id] = schedule
        self._save()
        logger.info("Created schedule: %s (%s)", title, episode_id)
        return schedule

    def schedule_platform(
        self,
        episode_id: str,
        platform: PublishPlatform,
        scheduled_datetime: str,
    ) -> bool:
        """Schedule an episode on a specific platform."""
        if episode_id not in self._schedules:
            return False

        schedule = self._schedules[episode_id]
        # Update existing or add new
        for p in schedule.platforms:
            if p.platform == platform:
                p.scheduled_datetime = scheduled_datetime
                p.status = EpisodeStatus.SCHEDULED
                schedule.updated_at = datetime.now().isoformat()
                self._save()
                return True

        # Add new platform
        schedule.platforms.append(
            PlatformSchedule(
                platform=platform,
                scheduled_datetime=scheduled_datetime,
                status=EpisodeStatus.SCHEDULED,
            )
        )
        schedule.status = EpisodeStatus.SCHEDULED
        schedule.updated_at = datetime.now().isoformat()
        self._save()
        logger.info("Scheduled %s on %s for %s", episode_id, platform.value, scheduled_datetime)
        return True

    def update_status(self, episode_id: str, status: EpisodeStatus) -> bool:
        """Update episode production status."""
        if episode_id not in self._schedules:
            return False
        self._schedules[episode_id].status = status
        self._schedules[episode_id].updated_at = datetime.now().isoformat()
        self._save()
        logger.info("Updated %s status to %s", episode_id, status.value)
        return True

    def mark_published(
        self,
        episode_id: str,
        platform: PublishPlatform,
        video_id: str = "",
        url: str = "",
    ) -> bool:
        """Mark an episode as published on a platform."""
        if episode_id not in self._schedules:
            return False

        schedule = self._schedules[episode_id]
        for p in schedule.platforms:
            if p.platform == platform:
                p.status = EpisodeStatus.PUBLISHED
                p.published_datetime = datetime.now().isoformat()
                p.platform_video_id = video_id
                p.url = url
                schedule.updated_at = datetime.now().isoformat()
                self._save()
                logger.info("Marked %s published on %s", episode_id, platform.value)
                return True
        return False

    def get_schedule(self, episode_id: str) -> EpisodeSchedule | None:
        """Get an episode schedule by ID."""
        return self._schedules.get(episode_id)

    def remove_schedule(self, episode_id: str) -> bool:
        """Remove an episode schedule."""
        if episode_id not in self._schedules:
            return False
        del self._schedules[episode_id]
        self._save()
        logger.info("Removed schedule: %s", episode_id)
        return True

    def get_upcoming(self, days: int = 7) -> list[EpisodeSchedule]:
        """Get episodes scheduled in the next N days."""
        now = datetime.now()
        end = now + timedelta(days=days)
        upcoming = []
        for schedule in self._schedules.values():
            for platform in schedule.platforms:
                if platform.scheduled_datetime:
                    sched_dt = datetime.fromisoformat(platform.scheduled_datetime)
                    if now <= sched_dt <= end:
                        upcoming.append(schedule)
                        break
        return sorted(
            upcoming,
            key=lambda s: s.primary_platform.scheduled_datetime if s.primary_platform else "",
        )

    def detect_conflicts(self) -> list[SchedulingConflict]:
        """Detect scheduling conflicts (same platform, same time)."""
        conflicts = []
        by_platform: dict[PublishPlatform, list[EpisodeSchedule]] = {}

        for schedule in self._schedules.values():
            for platform in schedule.platforms:
                if platform.platform not in by_platform:
                    by_platform[platform.platform] = []
                by_platform[platform.platform].append(schedule)

        for platform, schedules in by_platform.items():
            for i in range(len(schedules)):
                for j in range(i + 1, len(schedules)):
                    s1 = schedules[i]
                    s2 = schedules[j]
                    p1 = next((p for p in s1.platforms if p.platform == platform), None)
                    p2 = next((p for p in s2.platforms if p.platform == platform), None)
                    if (
                        p1
                        and p2
                        and p1.scheduled_datetime
                        and p2.scheduled_datetime
                        and p1.scheduled_datetime == p2.scheduled_datetime
                    ):
                        conflicts.append(
                            SchedulingConflict(
                                episode_id_1=s1.episode_id,
                                episode_id_2=s2.episode_id,
                                platform=platform,
                                conflicting_datetime=p1.scheduled_datetime,
                            )
                        )
        return conflicts

    def get_season_schedule(self, season: int = 1) -> list[EpisodeSchedule]:
        """Get all schedules for a season."""
        return sorted(
            [s for s in self._schedules.values() if s.season == season],
            key=lambda s: s.episode_number,
        )

    def get_stats(self) -> dict:
        """Get scheduling statistics."""
        total = len(self._schedules)
        by_status = {}
        for schedule in self._schedules.values():
            by_status[schedule.status.value] = by_status.get(schedule.status.value, 0) + 1
        return {
            "total": total,
            "by_status": by_status,
        }

    @property
    def schedule_count(self) -> int:
        """Total number of schedules."""
        return len(self._schedules)

    @property
    def all_schedules(self) -> list[EpisodeSchedule]:
        """All episode schedules."""
        return list(self._schedules.values())
