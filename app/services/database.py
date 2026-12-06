"""Small SQLite metadata store used to record dataset load snapshots.

The raw CSV remains the source of truth. SQLite stores only a local audit
record, so the dashboard stays reproducible without modifying source values.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "windmetrics.sqlite3"


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS dataset_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                loaded_at TEXT NOT NULL,
                source_file TEXT NOT NULL,
                row_count INTEGER NOT NULL,
                column_count INTEGER NOT NULL
            )
            """
        )
        connection.commit()


def record_snapshot(row_count: int, column_count: int, source_file: str) -> None:
    init_db()
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "INSERT INTO dataset_snapshots (loaded_at, source_file, row_count, column_count) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), source_file, row_count, column_count),
        )
        connection.commit()
