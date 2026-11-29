"""SQLite database management, schema migrations, and sync audit log."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from immich_addons.models import SyncLogEntry

MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS sync_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            user_email TEXT NOT NULL,
            asset_id TEXT NOT NULL,
            operation TEXT NOT NULL,
            immich_status TEXT NOT NULL,
            xmp_paths TEXT NOT NULL DEFAULT '[]',
            xmp_status TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_sync_log_created_at ON sync_log(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_sync_log_asset_id ON sync_log(asset_id);

        CREATE TABLE IF NOT EXISTS video_face_appearances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id TEXT NOT NULL,
            person_id TEXT,
            frame_ms INTEGER NOT NULL,
            bbox_x1 REAL NOT NULL,
            bbox_y1 REAL NOT NULL,
            bbox_x2 REAL NOT NULL,
            bbox_y2 REAL NOT NULL,
            confidence REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_vfa_asset_id ON video_face_appearances(asset_id);
        """,
    ),
]


class Database:
    """Thin SQLite wrapper for add-on state and audit logging."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a configured SQLite connection in WAL mode."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def migrate(self) -> list[int]:
        """Apply any pending SQL migrations idempotently and return applied versions."""
        applied_now: list[int] = []
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                );
                """
            )
            existing = {
                int(row["version"])
                for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
            }
            now = datetime.now(UTC).isoformat()
            for version, sql in MIGRATIONS:
                if version in existing:
                    continue
                conn.executescript(sql)
                conn.execute(
                    "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                    (version, now),
                )
                applied_now.append(version)
        return applied_now

    def record_sync_event(
        self,
        *,
        user_email: str,
        asset_id: str,
        operation: str,
        immich_status: str,
        xmp_paths: list[str],
        xmp_status: str,
        detail: str = "",
    ) -> int:
        """Persist an audit row describing an Immich + XMP sync operation."""
        now = datetime.now(UTC).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO sync_log (
                    created_at, user_email, asset_id, operation,
                    immich_status, xmp_paths, xmp_status, detail
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    user_email,
                    asset_id,
                    operation,
                    immich_status,
                    json.dumps(xmp_paths),
                    xmp_status,
                    detail,
                ),
            )
            return int(cur.lastrowid or 0)

    def list_sync_events(self, limit: int = 100) -> list[SyncLogEntry]:
        """Return the most recent sync audit log entries."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, user_email, asset_id, operation,
                       immich_status, xmp_paths, xmp_status, detail
                FROM sync_log
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        entries: list[SyncLogEntry] = []
        for row in rows:
            raw_paths = json.loads(row["xmp_paths"])
            entries.append(
                SyncLogEntry(
                    id=int(row["id"]),
                    created_at=str(row["created_at"]),
                    user_email=str(row["user_email"]),
                    asset_id=str(row["asset_id"]),
                    operation=str(row["operation"]),
                    immich_status=str(row["immich_status"]),
                    xmp_paths=[str(p) for p in raw_paths],
                    xmp_status=str(row["xmp_status"]),
                    detail=str(row["detail"]),
                )
            )
        return entries
