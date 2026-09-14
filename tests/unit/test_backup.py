"""Tests for backup module.

Reference: docs/32-backup-disaster-recovery.md
"""

from __future__ import annotations

from tempfile import TemporaryDirectory

from kora.core.backup import BackupConfig, BackupManager, BackupResult


class TestBackupResult:
    """BackupResult model."""

    def test_defaults(self) -> None:
        r = BackupResult(success=False)
        assert r.success is False
        assert r.error == ""


class TestBackupManager:
    """BackupManager operations."""

    def test_backup_no_database(self) -> None:
        with TemporaryDirectory() as tmpdir:
            config = BackupConfig(backup_dir=f"{tmpdir}/backups")
            manager = BackupManager(config)
            result = manager.backup(db_path=f"{tmpdir}/nonexistent.db")
            assert result.success is False

    def test_backup_and_verify(self) -> None:
        with TemporaryDirectory() as tmpdir:
            from kora.core.database import Database, DatabaseConfig

            db_path = f"{tmpdir}/test.db"
            db = Database(DatabaseConfig(path=db_path))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test"))
            db.commit()
            db.close()

            config = BackupConfig(backup_dir=f"{tmpdir}/backups")
            manager = BackupManager(config)
            result = manager.backup(db_path=db_path)
            assert result.success is True
            assert result.size_bytes > 0

    def test_list_backups(self) -> None:
        with TemporaryDirectory() as tmpdir:
            config = BackupConfig(backup_dir=f"{tmpdir}/backups")
            manager = BackupManager(config)
            backups = manager.list_backups()
            assert backups == []

    def test_export_episodes(self) -> None:
        with TemporaryDirectory() as tmpdir:
            from kora.core.database import Database, DatabaseConfig

            db_path = f"{tmpdir}/test.db"
            db = Database(DatabaseConfig(path=db_path))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test"))
            db.commit()
            db.close()

            manager = BackupManager()
            export = manager.export_episodes(db_path=db_path)
            assert len(export["episodes"]) == 1
            assert export["episodes"][0]["id"] == "ep01"

    def test_restore(self) -> None:
        with TemporaryDirectory() as tmpdir:
            from kora.core.database import Database, DatabaseConfig

            db_path = f"{tmpdir}/test.db"
            db = Database(DatabaseConfig(path=db_path))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test"))
            db.commit()
            db.close()

            config = BackupConfig(backup_dir=f"{tmpdir}/backups")
            manager = BackupManager(config)
            result = manager.backup(db_path=db_path)
            assert result.success is True

            restored = manager.restore(result.backup_path, db_path=f"{tmpdir}/restored.db")
            assert restored is True

            db2 = Database(DatabaseConfig(path=f"{tmpdir}/restored.db"))
            row = db2.fetchone("SELECT * FROM episodes WHERE id = ?", ("ep01",))
            assert row is not None
            assert row["title"] == "Test"
            db2.close()
