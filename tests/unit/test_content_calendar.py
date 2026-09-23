"""Tests for content calendar engine.

Covers:
- ContentPiece model
- CalendarDay/CalendarWeek models
- ContentCalendar CRUD
- Status updates
- Scheduling
- Month/week views
- Stats
"""

from kora.engines.content_calendar import (
    CalendarDay,
    CalendarWeek,
    ContentCalendar,
    ContentFormat,
    ContentPiece,
    ContentStatus,
)


class TestContentPiece:
    def test_defaults(self):
        piece = ContentPiece(id="c1", title="Test")
        assert piece.status == ContentStatus.IDEA
        assert piece.priority == 5

    def test_with_status(self):
        piece = ContentPiece(id="c1", title="Test", status=ContentStatus.PUBLISHED)
        assert piece.status == ContentStatus.PUBLISHED


class TestCalendarDay:
    def test_empty_day(self):
        day = CalendarDay(date="2026-01-01")
        assert day.piece_count == 0
        assert day.published_count == 0

    def test_day_with_pieces(self):
        pieces = [
            ContentPiece(id="c1", title="T1", status=ContentStatus.PUBLISHED),
            ContentPiece(id="c2", title="T2", status=ContentStatus.IDEA),
        ]
        day = CalendarDay(date="2026-01-01", pieces=pieces)
        assert day.piece_count == 2
        assert day.published_count == 1


class TestContentCalendar:
    def test_init_creates_dir(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        assert (tmp_path / "calendar").exists()
        assert cal.piece_count == 0

    def test_add_piece(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        piece = cal.add_piece("c1", "Test Content", title_arabic="محتوى تجريبي")
        assert piece.title == "Test Content"
        assert piece.title_arabic == "محتوى تجريبي"
        assert cal.piece_count == 1

    def test_add_piece_with_schedule(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        piece = cal.add_piece("c1", "Scheduled", scheduled_date="2026-01-15")
        assert piece.scheduled_date == "2026-01-15"

    def test_update_status(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "Test")
        assert cal.update_status("c1", ContentStatus.SCRIPTED)
        piece = cal.get_piece("c1")
        assert piece is not None
        assert piece.status == ContentStatus.SCRIPTED

    def test_update_status_published(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "Test")
        cal.update_status("c1", ContentStatus.PUBLISHED)
        piece = cal.get_piece("c1")
        assert piece is not None
        assert piece.published_date is not None

    def test_update_status_nonexistent(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        assert not cal.update_status("nonexistent", ContentStatus.IDEA)

    def test_schedule_piece(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "Test")
        assert cal.schedule_piece("c1", "2026-01-20")
        piece = cal.get_piece("c1")
        assert piece is not None
        assert piece.scheduled_date == "2026-01-20"
        assert piece.status == ContentStatus.SCHEDULED

    def test_schedule_nonexistent(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        assert not cal.schedule_piece("nonexistent", "2026-01-20")

    def test_remove_piece(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "Test")
        assert cal.remove_piece("c1")
        assert cal.piece_count == 0

    def test_remove_nonexistent(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        assert not cal.remove_piece("nonexistent")

    def test_get_day(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "T1", scheduled_date="2026-01-15")
        cal.add_piece("c2", "T2", scheduled_date="2026-01-15")
        cal.add_piece("c3", "T3", scheduled_date="2026-01-16")

        day = cal.get_day("2026-01-15")
        assert day.piece_count == 2

    def test_get_week(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "T1", scheduled_date="2026-01-15")
        cal.add_piece("c2", "T2", scheduled_date="2026-01-16")

        week = cal.get_week("2026-01-12")
        assert week.week_start == "2026-01-12"
        assert week.total_pieces == 2

    def test_get_month(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "T1", scheduled_date="2026-01-15")
        cal.add_piece("c2", "T2", scheduled_date="2026-01-20")

        days = cal.get_month(2026, 1)
        assert len(days) == 31
        total = sum(d.piece_count for d in days)
        assert total == 2

    def test_get_upcoming(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        from datetime import datetime, timedelta

        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        cal.add_piece("c1", "T1", scheduled_date=tomorrow)

        upcoming = cal.get_upcoming(days=7)
        assert len(upcoming) == 1

    def test_get_backlog(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "T1")
        cal.add_piece("c2", "T2")
        cal.update_status("c1", ContentStatus.PUBLISHED)

        backlog = cal.get_backlog()
        assert len(backlog) == 1
        assert backlog[0].id == "c2"

    def test_get_stats(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        cal.add_piece("c1", "T1", universe="PRIME", format=ContentFormat.SHORT)
        cal.add_piece("c2", "T2", universe="CHAOS", format=ContentFormat.SKETCH)

        stats = cal.get_stats()
        assert stats["total"] == 2
        assert stats["by_universe"]["PRIME"] == 1
        assert stats["by_format"]["short"] == 1

    def test_persistence(self, tmp_path):
        cal1 = ContentCalendar(tmp_path / "calendar")
        cal1.add_piece("c1", "Persistent")

        cal2 = ContentCalendar(tmp_path / "calendar")
        assert cal2.piece_count == 1
        assert cal2.get_piece("c1") is not None

    def test_all_pieces(self, tmp_path):
        cal = ContentCalendar(tmp_path / "calendar")
        for i in range(5):
            cal.add_piece(f"c{i}", f"Piece {i}")
        assert len(cal.all_pieces) == 5
