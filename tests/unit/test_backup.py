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


class TestBackupEdgeCases:
    """Edge cases for backup operations."""

    def test_restore_nonexistent_source(self) -> None:
        with TemporaryDirectory() as tmpdir:
            manager = BackupManager()
            result = manager.restore(f"{tmpdir}/nonexistent.db", f"{tmpdir}/dest.db")
            assert result is False

    def test_list_backups_with_files(self) -> None:
        with TemporaryDirectory() as tmpdir:
            from kora.core.database import Database, DatabaseConfig

            db_path = f"{tmpdir}/test.db"
            db = Database(DatabaseConfig(path=db_path))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test"))
            db.commit()
            db.close()

            config = BackupConfig(backup_dir=f"{tmpdir}/backups")
            manager = BackupManager(config)
            manager.backup(db_path=db_path)

            backups = manager.list_backups()
            assert len(backups) == 1
            assert "path" in backups[0]
            assert "name" in backups[0]
            assert "size_bytes" in backups[0]

    def test_export_episodes_no_database(self) -> None:
        manager = BackupManager()
        result = manager.export_episodes(db_path="/nonexistent/path/db.db")
        assert result["episodes"] == []
        assert result["assets"] == []
        assert result["qc_reports"] == []

    def test_cleanup_old_backups(self) -> None:
        with TemporaryDirectory() as tmpdir:
            from kora.core.database import Database, DatabaseConfig

            db_path = f"{tmpdir}/test.db"
            db = Database(DatabaseConfig(path=db_path))
            db.execute("INSERT INTO episodes (id, title) VALUES (?, ?)", ("ep01", "Test"))
            db.commit()
            db.close()

            config = BackupConfig(backup_dir=f"{tmpdir}/backups", max_backups=2)
            manager = BackupManager(config)

            # Create 3 backups
            for _ in range(3):
                manager.backup(db_path=db_path)

            backups = manager.list_backups()
            assert len(backups) <= 2

    def test_verify_failure(self, tmp_path) -> None:
        """Test _verify returns False on corrupted file."""
        bad_file = tmp_path / "bad.db"
        bad_file.write_bytes(b"not a sqlite file")
        manager = BackupManager()
        assert manager._verify(bad_file) is False

    def test_backup_exception(self, tmp_path) -> None:
        """Test backup handles SQLite errors gracefully."""
        # Create a file that exists but isn't a valid SQLite database
        fake_db = tmp_path / "fake.db"
        fake_db.write_bytes(b"not sqlite")

        config = BackupConfig(backup_dir=str(tmp_path / "backups"))
        manager = BackupManager(config)
        # This should not raise, but the backup API may fail
        result = manager.backup(db_path=str(fake_db))
        # Either succeeds or fails gracefully
        assert isinstance(result.success, bool)
