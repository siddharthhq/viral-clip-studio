"""SQLite storage. One connection per operation; sqlite is built into Python."""
import sqlite3
from pathlib import Path
from .core.config import DB_PATH


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS videos (
                id TEXT PRIMARY KEY,
                original_filename TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                duration REAL,
                width INTEGER,
                height INTEGER,
                format TEXT,
                size INTEGER,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                video_id TEXT NOT NULL REFERENCES videos(id),
                start REAL NOT NULL,
                end REAL NOT NULL,
                precise INTEGER NOT NULL DEFAULT 0,
                job_type TEXT NOT NULL DEFAULT 'cut',
                progress INTEGER NOT NULL DEFAULT 0,
                result_json TEXT,
                status TEXT NOT NULL DEFAULT 'queued',
                output_path TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS transcripts (
                id TEXT PRIMARY KEY,
                video_id TEXT NOT NULL REFERENCES videos(id),
                model TEXT NOT NULL,
                language TEXT NOT NULL,
                segments_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS clip_candidates (
                id TEXT PRIMARY KEY,
                video_id TEXT NOT NULL REFERENCES videos(id),
                start REAL NOT NULL,
                end REAL NOT NULL,
                score REAL NOT NULL,
                hook TEXT,
                context TEXT,
                payoff TEXT,
                strengths TEXT,
                weaknesses TEXT,
                evidence TEXT,
                transcript_evidence TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        # Migrations for pre-existing databases.
        _migrate(conn)
        conn.commit()
    finally:
        conn.close()


def _migrate(conn: sqlite3.Connection) -> None:
    """Add new columns to pre-existing tables if missing."""
    # jobs: job_type, progress, result_json
    for col, coltype in (
        ("job_type", "TEXT NOT NULL DEFAULT 'cut'"),
        ("progress", "INTEGER NOT NULL DEFAULT 0"),
        ("result_json", "TEXT"),
    ):
        try:
            conn.execute(f"ALTER TABLE jobs ADD COLUMN {col} {coltype}")
        except sqlite3.OperationalError:
            pass
