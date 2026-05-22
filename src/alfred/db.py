"""
db.py — Alfred v1 database connection and schema.

All tables are defined here. All other modules use get_connection().
Never open a raw sqlite3.connect() outside this file.
"""

import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "alfred.db"


def get_connection() -> sqlite3.Connection:
    """Return an open connection to the Alfred database."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """
    Create all Alfred v1 tables if they don't exist.
    Safe to run more than once.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        cursor = conn.cursor()

        # --- projects ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                area        TEXT,
                status      TEXT DEFAULT 'active',
                description TEXT,
                notes       TEXT,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --- content_projects ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS content_projects (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                area        TEXT,
                platform    TEXT,
                status      TEXT DEFAULT 'active',
                description TEXT,
                notes       TEXT,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --- content_tasks ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS content_tasks (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                content_project_id  INTEGER,
                title               TEXT NOT NULL,
                type                TEXT,
                status              TEXT DEFAULT 'idea',
                due_date            TEXT,
                published_date      TEXT,
                notes               TEXT,
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (content_project_id) REFERENCES content_projects(id)
            )
        """)

        # --- tasks ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id  INTEGER,
                title       TEXT NOT NULL,
                area        TEXT,
                status      TEXT DEFAULT 'open',
                due_date    TEXT,
                done_at     TEXT,
                notes       TEXT,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        """)

        # --- prompt_runs ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS prompt_runs (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                label        TEXT,
                area         TEXT,
                prompt_text  TEXT,
                output_notes TEXT,
                tool         TEXT DEFAULT 'claude',
                created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --- learning_paths ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_paths (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                description TEXT,
                status      TEXT DEFAULT 'active',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --- learning_items ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_items (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                path_id      INTEGER,
                topic        TEXT NOT NULL,
                resource_url TEXT,
                status       TEXT DEFAULT 'todo',
                notes        TEXT,
                created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT,
                FOREIGN KEY (path_id) REFERENCES learning_paths(id)
            )
        """)

        # --- ronin_upgrades ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ronin_upgrades (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                area        TEXT,
                title       TEXT NOT NULL,
                priority    TEXT DEFAULT 'medium',
                status      TEXT DEFAULT 'idea',
                next_action TEXT,
                notes       TEXT,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --- memory_links ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memory_links (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                label        TEXT NOT NULL,
                url_or_path  TEXT NOT NULL,
                source       TEXT DEFAULT 'other',
                area         TEXT,
                tags         TEXT,
                notes        TEXT,
                created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
