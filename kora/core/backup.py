"""Backup and disaster recovery — database backup, export, restore.

Reference: docs/32-backup-disaster-recovery.md
"""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from kora.core.database import Database, DatabaseConfig


class BackupConfig(BaseModel):
    """Backup configuration."""

    backup_dir: str = "projects/.kora/backups"
    max_backups: int = 10
    verify_after_backup: bool = True


class BackupResult(BaseModel):
    """Result of a backup operation."""

    success: bool
    backup_path: str = ""
    size_bytes: int = 0
    timestamp: str = ""
    error: str = ""


class BackupManager:
    """Database backup and restore operations.

    Strategy: Maintain working local copy plus off-machine backup.
    Recovery order: repo → config → database → assets → workflows → artifacts.
    """

    def __init__(self, config: BackupConfig | None = None) -> None:
        self._config = config or BackupConfig()

    def backup(self, db_path: str = "projects/.kora/kora.db") -> BackupResult:
        """Create a timestamped backup of the database."""
        source = Path(db_path)
        if not source.exists():
            return BackupResult(success=False, error=f"Database not found: {db_path}")

        backup_dir = Path(self._config.backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"kora_{timestamp}.db"
        backup_path = backup_dir / backup_name

        try:
            # Use SQLite backup API for safe copy
            src_conn = sqlite3.connect(str(source))
            dst_conn = sqlite3.connect(str(backup_path))
            src_conn.backup(dst_conn)
            dst_conn.close()
            src_conn.close()

            # Verify if configured
            if self._config.verify_after_backup:
                if not self._verify(backup_path):
                    return BackupResult(success=False, error="Backup verification failed")

            size = backup_path.stat().st_size

            # Cleanup old backups
            self._cleanup_old_backups(backup_dir)

            return BackupResult(
                success=True,
                backup_path=str(backup_path),
                size_bytes=size,
                timestamp=timestamp,
            )

        except Exception as e:
            return BackupResult(success=False, error=str(e))

    def restore(self, backup_path: str, db_path: str = "projects/.kora/kora.db") -> bool:
        """Restore database from a backup."""
        source = Path(backup_path)
        if not source.exists():
            return False

        dest = Path(db_path)
        dest.parent.mkdir(parents=True, exist_ok=True)

        try:
            shutil.copy2(str(source), str(dest))
            return True
        except Exception:
            return False

    def list_backups(self) -> list[dict]:
        """List available backups."""
        backup_dir = Path(self._config.backup_dir)
        if not backup_dir.exists():
            return []

        backups = []
        for f in sorted(backup_dir.glob("kora_*.db"), reverse=True):
            backups.append(
                {
                    "path": str(f),
                    "name": f.name,
                    "size_bytes": f.stat().st_size,
                    "created_at": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                }
            )

        return backups

    def export_episodes(self, db_path: str = "projects/.kora/kora.db") -> dict:
        """Export all episodes as JSON-serializable dict."""
        if not Path(db_path).exists():
            return {"episodes": [], "assets": [], "qc_reports": []}

        db = Database(DatabaseConfig(path=db_path))

        episodes = [dict(r) for r in db.fetchall("SELECT * FROM episodes")]
        assets = [dict(r) for r in db.fetchall("SELECT * FROM assets")]
        qc = [dict(r) for r in db.fetchall("SELECT * FROM qc_reports")]

        db.close()

        return {
            "episodes": episodes,
            "assets": assets,
            "qc_reports": qc,
            "exported_at": datetime.now().isoformat(),
        }

    def _verify(self, backup_path: Path) -> bool:
        """Verify backup is a valid SQLite database."""
        try:
            conn = sqlite3.connect(str(backup_path))
            result = conn.execute("PRAGMA integrity_check").fetchone()
            conn.close()
            return result[0] == "ok"
        except Exception:
            return False

    def _cleanup_old_backups(self, backup_dir: Path) -> None:
        """Remove old backups beyond max_backups limit."""
        backups = sorted(backup_dir.glob("kora_*.db"), key=lambda f: f.stat().st_mtime)
        while len(backups) > self._config.max_backups:
            oldest = backups.pop(0)
            oldest.unlink()
