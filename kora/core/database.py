"""SQLite database layer — persistence for episodes, assets, models.

Reference: docs/12-artifact-registry.md, docs/22-repo-structure.md
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from pydantic import BaseModel


class DatabaseConfig(BaseModel):
    """Database configuration."""

    path: str = "projects/.kora/kora.db"
    wal_mode: bool = True


class Database:
    """SQLite database with WAL mode and migrations."""

    def __init__(self, config: DatabaseConfig | None = None) -> None:
        self._config = config or DatabaseConfig()
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        """Open database connection."""
        if self._conn is not None:
            return self._conn

        db_path = Path(self._config.path)
        db_path.parent.mkdir(parents=True, exist_ok=True)

        self._conn = sqlite3.connect(str(db_path))
        self._conn.row_factory = sqlite3.Row

        if self._config.wal_mode:
            self._conn.execute("PRAGMA journal_mode=WAL")

        self._conn.execute("PRAGMA foreign_keys=ON")
        self._migrate()
        return self._conn

    def close(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        """Execute a query."""
        conn = self.connect()
        return conn.execute(query, params)

    def executemany(self, query: str, params: list[tuple[Any, ...]]) -> sqlite3.Cursor:
        """Execute a query with many parameter sets."""
        conn = self.connect()
        return conn.executemany(query, params)

    def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Fetch all rows."""
        conn = self.connect()
        return conn.execute(query, params).fetchall()

    def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        """Fetch one row."""
        conn = self.connect()
        return conn.execute(query, params).fetchone()

    def commit(self) -> None:
        """Commit current transaction."""
        if self._conn:
            self._conn.commit()

    def _migrate(self) -> None:
        """Run database migrations."""
        conn = self.connect()

        # Episodes table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS episodes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                current_revision INTEGER NOT NULL DEFAULT 1,
                hook TEXT,
                punchline TEXT,
                afterbeat TEXT,
                script_json TEXT,
                timeline_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Assets table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                episode_id TEXT,
                character_id TEXT,
                path TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                checksum TEXT,
                metadata_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (episode_id) REFERENCES episodes(id)
            )
        """)

        # Models table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS models (
                id TEXT PRIMARY KEY,
                provider TEXT NOT NULL,
                source TEXT,
                benchmark_status TEXT NOT NULL DEFAULT 'untested',
                peak_vram_mb INTEGER,
                quality_score REAL,
                validated_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Workflows table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                id TEXT PRIMARY KEY,
                capability TEXT NOT NULL,
                backend TEXT NOT NULL,
                revision TEXT,
                benchmark_status TEXT NOT NULL DEFAULT 'untested',
                target_hardware TEXT,
                validated_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # QC reports table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS qc_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                artifact_path TEXT,
                artifact_type TEXT,
                status TEXT NOT NULL,
                findings_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
