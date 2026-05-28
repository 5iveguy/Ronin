"""
tests/test_projects.py — Alfred v1 project module tests.
"""

import pytest
from alfred.projects import done_project, update_project


def _insert_project(conn, name="Test Project", area="alfred", status="active"):
    conn.execute(
        "INSERT INTO projects (name, area, status) VALUES (?, ?, ?)",
        (name, area, status),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_project(conn):
    pid = _insert_project(conn, name="Alfred Dev")
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (pid,)).fetchone()
    assert row["name"] == "Alfred Dev"
    assert row["status"] == "active"
    assert row["area"] == "alfred"


def test_done_project(conn, capsys):
    pid = _insert_project(conn, name="Finish README")
    done_project(conn, pid)
    row = conn.execute("SELECT status FROM projects WHERE id = ?", (pid,)).fetchone()
    assert row["status"] == "done"
    out = capsys.readouterr().out
    assert "Finish README" in out


def test_done_project_not_found(conn, capsys):
    done_project(conn, 9999)
    out = capsys.readouterr().out
    assert "not found" in out


def test_list_projects_excludes_done(conn):
    pid_active = _insert_project(conn, name="Active Project", status="active")
    pid_done = _insert_project(conn, name="Done Project", status="done")

    rows = conn.execute(
        "SELECT id FROM projects WHERE status NOT IN ('done', 'archived')"
    ).fetchall()
    ids = [r["id"] for r in rows]
    assert pid_active in ids
    assert pid_done not in ids


def test_list_projects_filter_by_area(conn):
    _insert_project(conn, name="Basketball Thing", area="basketball")
    _insert_project(conn, name="Alfred Dev", area="alfred")

    rows = conn.execute(
        "SELECT name FROM projects WHERE area = ?", ("basketball",)
    ).fetchall()
    names = [r["name"] for r in rows]
    assert "Basketball Thing" in names
    assert "Alfred Dev" not in names


def test_multiple_areas(conn):
    for area in ["alfred", "basketball", "noah-knight", "ronin", "learning", "ops"]:
        _insert_project(conn, name=f"Project in {area}", area=area)

    rows = conn.execute("SELECT area FROM projects").fetchall()
    areas = {r["area"] for r in rows}
    assert areas == {"alfred", "basketball", "noah-knight", "ronin", "learning", "ops"}


def test_project_scheduled_column_exists(conn):
    pid = _insert_project(conn, name="Scheduled column test")
    row = conn.execute("SELECT scheduled FROM projects WHERE id = ?", (pid,)).fetchone()
    assert row["scheduled"] is None


def test_project_with_scheduled_date(conn):
    conn.execute(
        "INSERT INTO projects (name, scheduled) VALUES (?, ?)",
        ("Planned Project", "2026-07-01"),
    )
    conn.commit()
    row = conn.execute("SELECT scheduled FROM projects WHERE name = 'Planned Project'").fetchone()
    assert row["scheduled"] == "2026-07-01"
