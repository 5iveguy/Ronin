"""
conftest.py — shared fixtures for Alfred v1 tests.

All tests use an in-memory SQLite database. No file I/O.
"""

import sqlite3
import pytest

from alfred.db import init_db, get_connection


@pytest.fixture
def conn():
    """
    Return an in-memory SQLite connection with the full Alfred schema applied.
    Closed automatically after each test.
    """
    # Patch DB_PATH temporarily so init_db() uses :memory:
    import alfred.db as db_module
    original_path = db_module.DB_PATH

    # Build the schema directly on an in-memory connection
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    # Apply the same DDL as init_db()
    _apply_schema(connection)

    yield connection
    connection.close()

    db_module.DB_PATH = original_path


def _apply_schema(conn: sqlite3.Connection) -> None:
    """Apply the full Alfred v1 schema to an arbitrary connection."""
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            area TEXT,
            status TEXT DEFAULT 'active',
            description TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS content_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            area TEXT,
            platform TEXT,
            status TEXT DEFAULT 'active',
            description TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS content_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_project_id INTEGER,
            title TEXT NOT NULL,
            type TEXT,
            status TEXT DEFAULT 'idea',
            due_date TEXT,
            published_date TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (content_project_id) REFERENCES content_projects(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            title TEXT NOT NULL,
            area TEXT,
            status TEXT DEFAULT 'open',
            due_date TEXT,
            done_at TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prompt_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT,
            area TEXT,
            prompt_text TEXT,
            output_notes TEXT,
            tool TEXT DEFAULT 'claude',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_paths (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path_id INTEGER,
            topic TEXT NOT NULL,
            resource_url TEXT,
            status TEXT DEFAULT 'todo',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT,
            FOREIGN KEY (path_id) REFERENCES learning_paths(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ronin_upgrades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT,
            title TEXT NOT NULL,
            priority TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'idea',
            next_action TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            url_or_path TEXT NOT NULL,
            source TEXT DEFAULT 'other',
            area TEXT,
            tags TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
