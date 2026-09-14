"""Tests for database persistence module.

Reference: docs/12-artifact-registry.md
"""

from __future__ import annotations

from tempfile import TemporaryDirectory

from kora.core.database import Database, DatabaseConfig


class TestDatabaseConfig:
    """DatabaseConfig model."""

    def test_defaults(self) -> None:
        cfg = DatabaseConfig()
        assert cfg.wal_mode is True

    def test_custom(self) -> None:
        cfg = DatabaseConfig(path="custom/db.sqlite", wal_mode=False)
        assert cfg.path == "custom/db.sqlite"


class TestDatabase:
    """Database operations."""

    def test_connect_creates_db(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            conn = db.connect()
            assert conn is not None
            db.close()

    def test_wal_mode(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.connect()
            result = db.execute("PRAGMA journal_mode").fetchone()
            assert result[0] == "wal"
            db.close()

    def test_execute_and_fetch(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test Episode"))
            db.commit()

            row = db.fetchone("SELECT * FROM episodes WHERE id = ?", ("ep01",))
            assert row is not None
            assert row["id"] == "ep01"
            assert row["title"] == "Test Episode"
            db.close()

    def test_fetchall(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Episode 1"))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep02", "Episode 2"))
            db.commit()

            rows = db.fetchall("SELECT * FROM episodes ORDER BY id")
            assert len(rows) == 2
            db.close()

    def test_episodes_table(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.execute(
                "INSERT INTO episodes (id, title, status) VALUES (?, ?, ?)",
                ("ep01", "Test", "draft"),
            )
            db.commit()

            row = db.fetchone("SELECT * FROM episodes WHERE id = ?", ("ep01",))
            assert row is not None
            assert row["status"] == "draft"
            db.close()

    def test_assets_table(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.execute(
                "INSERT INTO assets (id, type, path) VALUES (?, ?, ?)",
                ("asset01", "image", "/path/to/image.png"),
            )
            db.commit()

            row = db.fetchone("SELECT * FROM assets WHERE id = ?", ("asset01",))
            assert row is not None
            assert row["type"] == "image"
            db.close()

    def test_qc_reports_table(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.execute(
                "INSERT INTO qc_reports (artifact_path, artifact_type, status) VALUES (?, ?, ?)",
                ("/path/to/file.mp4", "video", "PASS"),
            )
            db.commit()

            row = db.fetchone(
                "SELECT * FROM qc_reports WHERE artifact_path = ?", ("/path/to/file.mp4",)
            )
            assert row is not None
            assert row["status"] == "PASS"
            db.close()

    def test_foreign_key(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db = Database(DatabaseConfig(path=f"{tmpdir}/test.db"))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test"))
            db.execute(
                "INSERT INTO assets (id, type, path, episode_id) VALUES (?, ?, ?, ?)",
                ("asset01", "image", "/path", "ep01"),
            )
            db.commit()

            row = db.fetchone(
                "SELECT a.id, e.title FROM assets a "
                "JOIN episodes e ON a.episode_id = e.id WHERE a.id = ?",
                ("asset01",),
            )
            assert row is not None
            assert row["title"] == "Test"
            db.close()
