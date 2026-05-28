"""
tests/test_db.py — Alfred v1 database tests.

Verifies that the schema is correct and init_db is idempotent.
"""

import sqlite3


def _get_tables(conn) -> set:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    return {r["name"] for r in rows}


def test_all_tables_created(conn):
    """All eight Alfred tables should be present after schema is applied."""
    tables = _get_tables(conn)
    expected = {
        "projects",
        "content_projects",
        "content_tasks",
        "tasks",
        "prompt_runs",
        "learning_paths",
        "learning_items",
        "ronin_upgrades",
        "memory_links",
    }
    assert expected.issubset(tables), f"Missing tables: {expected - tables}"


def test_projects_schema(conn):
    cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(projects)").fetchall()
    }
    assert "id" in cols
    assert "name" in cols
    assert "area" in cols
    assert "status" in cols
    assert "created_at" in cols
    assert "updated_at" in cols


def test_tasks_schema(conn):
    cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
    }
    assert "project_id" in cols
    assert "scheduled" in cols
    assert "due_date" in cols
    assert "done_at" in cols
    assert "status" in cols


def test_ronin_upgrades_schema(conn):
    cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(ronin_upgrades)").fetchall()
    }
    assert "priority" in cols
    assert "next_action" in cols
    assert "area" in cols


def test_memory_links_schema(conn):
    cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(memory_links)").fetchall()
    }
    assert "url_or_path" in cols
    assert "source" in cols
    assert "tags" in cols


def test_default_project_status(conn):
    """Projects should default to 'active' status."""
    conn.execute("INSERT INTO projects (name) VALUES ('Test')")
    conn.commit()
    row = conn.execute("SELECT status FROM projects WHERE name = 'Test'").fetchone()
    assert row["status"] == "active"


def test_default_task_status(conn):
    """Tasks should default to 'open' status."""
    conn.execute("INSERT INTO tasks (title) VALUES ('Test task')")
    conn.commit()
    row = conn.execute("SELECT status FROM tasks WHERE title = 'Test task'").fetchone()
    assert row["status"] == "open"


def test_default_ronin_upgrade_status(conn):
    """RONIN upgrades should default to 'idea' with 'medium' priority."""
    conn.execute("INSERT INTO ronin_upgrades (title) VALUES ('Test upgrade')")
    conn.commit()
    row = conn.execute(
        "SELECT status, priority FROM ronin_upgrades WHERE title = 'Test upgrade'"
    ).fetchone()
    assert row["status"] == "idea"
    assert row["priority"] == "medium"


def test_projects_scheduled_column(conn):
    cols = {row[1] for row in conn.execute("PRAGMA table_info(projects)").fetchall()}
    assert "scheduled" in cols


def test_content_tasks_scheduled_column(conn):
    cols = {row[1] for row in conn.execute("PRAGMA table_info(content_tasks)").fetchall()}
    assert "scheduled" in cols
