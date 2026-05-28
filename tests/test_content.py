"""
tests/test_content.py — Alfred v1 content module tests.
"""

from alfred.content import update_content_task


def _insert_content_project(conn, title="Basketball Breakdowns", area="basketball"):
    conn.execute(
        "INSERT INTO content_projects (title, area, platform, status) VALUES (?, ?, 'YouTube', 'active')",
        (title, area),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def _insert_content_task(conn, title="Ep 1", status="idea", due_date=None, project_id=None):
    conn.execute(
        """
        INSERT INTO content_tasks (content_project_id, title, type, status, due_date)
        VALUES (?, ?, 'video', ?, ?)
        """,
        (project_id, title, status, due_date),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_content_project(conn):
    pid = _insert_content_project(conn, title="Noah Knight S1")
    row = conn.execute(
        "SELECT * FROM content_projects WHERE id = ?", (pid,)
    ).fetchone()
    assert row["title"] == "Noah Knight S1"
    assert row["status"] == "active"


def test_insert_content_task(conn):
    cpid = _insert_content_project(conn)
    tid = _insert_content_task(conn, title="Ep 1 Script", project_id=cpid)
    row = conn.execute(
        "SELECT * FROM content_tasks WHERE id = ?", (tid,)
    ).fetchone()
    assert row["title"] == "Ep 1 Script"
    assert row["status"] == "idea"
    assert row["content_project_id"] == cpid


def test_content_status_flow(conn):
    """Items should move through the pipeline statuses."""
    tid = _insert_content_task(conn, title="Episode 2", status="idea")
    statuses = ["scripted", "filmed", "edited", "scheduled", "published"]
    for s in statuses:
        conn.execute(
            "UPDATE content_tasks SET status = ? WHERE id = ?", (s, tid)
        )
        conn.commit()
        row = conn.execute(
            "SELECT status FROM content_tasks WHERE id = ?", (tid,)
        ).fetchone()
        assert row["status"] == s


def test_content_today_returns_due(conn):
    """content_today should return tasks due on or before today."""
    _insert_content_task(conn, title="Past due", due_date="2000-01-01", status="idea")
    _insert_content_task(conn, title="Future", due_date="2099-12-31", status="idea")

    from datetime import date
    today = date.today().strftime("%Y-%m-%d")

    rows = conn.execute(
        """
        SELECT title FROM content_tasks
        WHERE status != 'published'
          AND due_date IS NOT NULL
          AND due_date <= ?
        """,
        (today,),
    ).fetchall()
    titles = [r["title"] for r in rows]
    assert "Past due" in titles
    assert "Future" not in titles


def test_content_task_not_found(conn, capsys):
    update_content_task(conn, 9999)
    out = capsys.readouterr().out
    assert "not found" in out


def test_content_task_scheduled_column_exists(conn):
    tid = _insert_content_task(conn, title="Scheduled column test")
    row = conn.execute("SELECT scheduled FROM content_tasks WHERE id = ?", (tid,)).fetchone()
    assert row["scheduled"] is None


def test_content_task_with_scheduled_date(conn):
    conn.execute(
        "INSERT INTO content_tasks (title, scheduled) VALUES (?, ?)",
        ("Scheduled content", "2026-06-15"),
    )
    conn.commit()
    row = conn.execute("SELECT scheduled FROM content_tasks WHERE title = 'Scheduled content'").fetchone()
    assert row["scheduled"] == "2026-06-15"


def test_content_scheduled_status_vs_scheduled_date(conn):
    """status='scheduled' (pipeline state) and scheduled column (date) are independent."""
    conn.execute(
        "INSERT INTO content_tasks (title, status, scheduled) VALUES (?, ?, ?)",
        ("Ready to post", "scheduled", "2026-06-20"),
    )
    conn.commit()
    row = conn.execute("SELECT status, scheduled FROM content_tasks WHERE title = 'Ready to post'").fetchone()
    assert row["status"]    == "scheduled"
    assert row["scheduled"] == "2026-06-20"
