"""Content calendar engine — production scheduling and planning.

Manages content production calendar:
- Schedule content by date
- Track production status
- View weekly/monthly plans
- Detect scheduling conflicts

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


class ContentStatus(StrEnum):
    """Production status of a content piece."""

    IDEA = "idea"
    SCRIPTED = "scripted"
    VOICED = "voiced"
    VISUAL_GENERATED = "visual_generated"
    COMPOSITED = "composited"
    QC_PASSED = "qc_passed"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


class ContentFormat(StrEnum):
    """Content format types."""

    SHORT = "short"
    SKETCH = "sketch"
    EPISODE = "episode"
    MOCKUMENTARY = "mockumentary"
    TREND = "trend"
    MEME = "meme"
    SPECIAL = "special"


class ContentPiece(BaseModel):
    """A single content piece in the calendar."""

    id: str
    title: str
    title_arabic: str = ""
    universe: str = "PRIME"
    format: ContentFormat = ContentFormat.SHORT
    status: ContentStatus = ContentStatus.IDEA
    scheduled_date: str | None = None  # ISO date
    published_date: str | None = None
    platform: str = "youtube"
    episode_id: str | None = None
    characters: list[str] = Field(default_factory=list)
    priority: int = 5  # 1=highest, 10=lowest
    notes: str = ""
    estimated_duration_seconds: int = 60
    created_at: str = ""
    updated_at: str = ""


class CalendarDay(BaseModel):
    """Content scheduled for a specific day."""

    date: str
    pieces: list[ContentPiece] = Field(default_factory=list)

    @property
    def piece_count(self) -> int:
        return len(self.pieces)

    @property
    def published_count(self) -> int:
        return len([p for p in self.pieces if p.status == ContentStatus.PUBLISHED])


class CalendarWeek(BaseModel):
    """A week view of the content calendar."""

    week_start: str  # ISO date (Monday)
    week_end: str
    days: list[CalendarDay] = Field(default_factory=list)
    total_pieces: int = 0
    published_pieces: int = 0


class ContentCalendar:
    """Content calendar manager.

    Data flow: create piece → schedule date → track status → view calendar
    """

    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._pieces: dict[str, ContentPiece] = {}
        self._calendar_file = self.data_dir / "content_calendar.json"
        self._load()

    def _load(self) -> None:
        """Load calendar from disk."""
        if self._calendar_file.exists():
            data = json.loads(self._calendar_file.read_text(encoding="utf-8"))
            for p in data.get("pieces", []):
                piece = ContentPiece(**p)
                self._pieces[piece.id] = piece
            logger.info("Loaded %d content pieces from calendar", len(self._pieces))

    def _save(self) -> None:
        """Save calendar to disk."""
        data = {"pieces": [p.model_dump() for p in self._pieces.values()]}
        self._calendar_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def add_piece(
        self,
        content_id: str,
        title: str,
        title_arabic: str = "",
        universe: str = "PRIME",
        format: ContentFormat = ContentFormat.SHORT,
        scheduled_date: str | None = None,
        platform: str = "youtube",
        characters: list[str] | None = None,
        priority: int = 5,
    ) -> ContentPiece:
        """Add a content piece to the calendar."""
        now = datetime.now().isoformat()
        piece = ContentPiece(
            id=content_id,
            title=title,
            title_arabic=title_arabic,
            universe=universe,
            format=format,
            scheduled_date=scheduled_date,
            platform=platform,
            characters=characters or [],
            priority=priority,
            created_at=now,
            updated_at=now,
        )
        self._pieces[content_id] = piece
        self._save()
        logger.info("Added content piece: %s (%s)", title, content_id)
        return piece

    def update_status(self, content_id: str, status: ContentStatus) -> bool:
        """Update the status of a content piece."""
        if content_id not in self._pieces:
            return False
        self._pieces[content_id].status = status
        self._pieces[content_id].updated_at = datetime.now().isoformat()
        if status == ContentStatus.PUBLISHED:
            self._pieces[content_id].published_date = datetime.now().isoformat()
        self._save()
        logger.info("Updated %s status to %s", content_id, status.value)
        return True

    def schedule_piece(self, content_id: str, date: str) -> bool:
        """Schedule a content piece for a specific date."""
        if content_id not in self._pieces:
            return False
        self._pieces[content_id].scheduled_date = date
        self._pieces[content_id].status = ContentStatus.SCHEDULED
        self._pieces[content_id].updated_at = datetime.now().isoformat()
        self._save()
        logger.info("Scheduled %s for %s", content_id, date)
        return True

    def get_piece(self, content_id: str) -> ContentPiece | None:
        """Get a content piece by ID."""
        return self._pieces.get(content_id)

    def remove_piece(self, content_id: str) -> bool:
        """Remove a content piece from the calendar."""
        if content_id not in self._pieces:
            return False
        del self._pieces[content_id]
        self._save()
        logger.info("Removed content piece: %s", content_id)
        return True

    def get_day(self, date: str) -> CalendarDay:
        """Get all content scheduled for a specific date."""
        pieces = [p for p in self._pieces.values() if p.scheduled_date == date]
        return CalendarDay(date=date, pieces=pieces)

    def get_week(self, start_date: str | None = None) -> CalendarWeek:
        """Get a week view of the calendar."""
        if start_date:
            week_start = datetime.fromisoformat(start_date)
        else:
            today = datetime.now()
            week_start = today - timedelta(days=today.weekday())

        week_end = week_start + timedelta(days=6)
        days = []
        total = 0
        published = 0

        for i in range(7):
            day_date = (week_start + timedelta(days=i)).strftime("%Y-%m-%d")
            day = self.get_day(day_date)
            days.append(day)
            total += day.piece_count
            published += day.published_count

        return CalendarWeek(
            week_start=week_start.strftime("%Y-%m-%d"),
            week_end=week_end.strftime("%Y-%m-%d"),
            days=days,
            total_pieces=total,
            published_pieces=published,
        )

    def get_month(self, year: int, month: int) -> list[CalendarDay]:
        """Get all days in a month with scheduled content."""
        days = []
        date = datetime(year, month, 1)
        while date.month == month:
            day_date = date.strftime("%Y-%m-%d")
            days.append(self.get_day(day_date))
            date += timedelta(days=1)
        return days

    def get_upcoming(self, days: int = 7) -> list[ContentPiece]:
        """Get content pieces scheduled in the next N days."""
        now = datetime.now()
        end = now + timedelta(days=days)
        upcoming = []
        for piece in self._pieces.values():
            if piece.scheduled_date:
                sched = datetime.fromisoformat(piece.scheduled_date)
                if now <= sched <= end:
                    upcoming.append(piece)
        return sorted(upcoming, key=lambda p: p.scheduled_date or "")

    def get_backlog(self) -> list[ContentPiece]:
        """Get all content pieces not yet published."""
        return [
            p
            for p in self._pieces.values()
            if p.status not in (ContentStatus.PUBLISHED, ContentStatus.FAILED)
        ]

    def get_stats(self) -> dict:
        """Get calendar statistics."""
        total = len(self._pieces)
        by_status = {}
        by_format = {}
        by_universe = {}
        for piece in self._pieces.values():
            by_status[piece.status.value] = by_status.get(piece.status.value, 0) + 1
            by_format[piece.format.value] = by_format.get(piece.format.value, 0) + 1
            by_universe[piece.universe] = by_universe.get(piece.universe, 0) + 1
        return {
            "total": total,
            "by_status": by_status,
            "by_format": by_format,
            "by_universe": by_universe,
        }

    @property
    def piece_count(self) -> int:
        """Total number of content pieces."""
        return len(self._pieces)

    @property
    def all_pieces(self) -> list[ContentPiece]:
        """All content pieces."""
        return list(self._pieces.values())
