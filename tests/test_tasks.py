"""
tests/test_tasks.py — Alfred v1 task module tests.
"""

from alfred.tasks import done_task


def _insert_task(conn, title="Test Task", area="ops", status="open", due_date=None):
    conn.execute(
        "INSERT INTO tasks (title, area, status, due_date) VALUES (?, ?, ?, ?)",
        (title, area, status, due_date),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_task(conn):
    tid = _insert_task(conn, title="Write tests")
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (tid,)).fetchone()
    assert row["title"] == "Write tests"
    assert row["status"] == "open"


def test_done_task(conn, capsys):
    tid = _insert_task(conn, title="Finish schema")
    done_task(conn, tid)
    row = conn.execute("SELECT status, done_at FROM tasks WHERE id = ?", (tid,)).fetchone()
    assert row["status"] == "done"
    assert row["done_at"] is not None
    out = capsys.readouterr().out
    assert "Finish schema" in out


def test_done_task_not_found(conn, capsys):
    done_task(conn, 9999)
    out = capsys.readouterr().out
    assert "not found" in out


def test_task_with_due_date(conn):
    tid = _insert_task(conn, title="Due task", due_date="2025-12-31")
    row = conn.execute("SELECT due_date FROM tasks WHERE id = ?", (tid,)).fetchone()
    assert row["due_date"] == "2025-12-31"


def test_open_tasks_only(conn):
    tid_open = _insert_task(conn, title="Open Task", status="open")
    tid_done = _insert_task(conn, title="Done Task", status="done")

    rows = conn.execute(
        "SELECT id FROM tasks WHERE status = 'open'"
    ).fetchall()
    ids = [r["id"] for r in rows]
    assert tid_open in ids
    assert tid_done not in ids


def test_task_area_filter(conn):
    _insert_task(conn, title="Alfred task", area="alfred")
    _insert_task(conn, title="Basketball task", area="basketball")

    rows = conn.execute(
        "SELECT title FROM tasks WHERE area = ?", ("alfred",)
    ).fetchall()
    titles = [r["title"] for r in rows]
    assert "Alfred task" in titles
    assert "Basketball task" not in titles


def test_task_scheduled_column_exists(conn):
    tid = _insert_task(conn, title="Scheduled column test")
    row = conn.execute("SELECT scheduled FROM tasks WHERE id = ?", (tid,)).fetchone()
    assert row["scheduled"] is None


def test_task_with_scheduled_date(conn):
    conn.execute(
        "INSERT INTO tasks (title, scheduled) VALUES (?, ?)",
        ("Planned task", "2026-06-01"),
    )
    conn.commit()
    row = conn.execute("SELECT scheduled FROM tasks WHERE title = 'Planned task'").fetchone()
    assert row["scheduled"] == "2026-06-01"


def test_task_scheduled_independent_of_due_date(conn):
    conn.execute(
        "INSERT INTO tasks (title, scheduled, due_date) VALUES (?, ?, ?)",
        ("Both dates", "2026-06-01", "2026-06-30"),
    )
    conn.commit()
    row = conn.execute("SELECT scheduled, due_date FROM tasks WHERE title = 'Both dates'").fetchone()
    assert row["scheduled"] == "2026-06-01"
    assert row["due_date"]   == "2026-06-30"
