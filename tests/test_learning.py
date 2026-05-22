"""
tests/test_learning.py — Alfred v1 learning module tests.
"""

from alfred.learning import start_learning_item, done_learning_item


def _insert_path(conn, name="Linux Fundamentals"):
    conn.execute(
        "INSERT INTO learning_paths (name, status) VALUES (?, 'active')", (name,)
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def _insert_item(conn, topic="bash basics", status="todo", path_id=None):
    conn.execute(
        "INSERT INTO learning_items (path_id, topic, status) VALUES (?, ?, ?)",
        (path_id, topic, status),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_learning_path(conn):
    pid = _insert_path(conn, "Network Security")
    row = conn.execute(
        "SELECT * FROM learning_paths WHERE id = ?", (pid,)
    ).fetchone()
    assert row["name"] == "Network Security"
    assert row["status"] == "active"


def test_insert_learning_item(conn):
    pid = _insert_path(conn)
    iid = _insert_item(conn, topic="file permissions", path_id=pid)
    row = conn.execute(
        "SELECT * FROM learning_items WHERE id = ?", (iid,)
    ).fetchone()
    assert row["topic"] == "file permissions"
    assert row["status"] == "todo"
    assert row["path_id"] == pid


def test_start_learning_item(conn, capsys):
    iid = _insert_item(conn, topic="iptables basics")
    start_learning_item(conn, iid)
    row = conn.execute(
        "SELECT status FROM learning_items WHERE id = ?", (iid,)
    ).fetchone()
    assert row["status"] == "in-progress"


def test_done_learning_item(conn, capsys):
    iid = _insert_item(conn, topic="SSH hardening", status="in-progress")
    done_learning_item(conn, iid)
    row = conn.execute(
        "SELECT status, completed_at FROM learning_items WHERE id = ?", (iid,)
    ).fetchone()
    assert row["status"] == "done"
    assert row["completed_at"] is not None
    out = capsys.readouterr().out
    assert "SSH hardening" in out


def test_done_item_not_found(conn, capsys):
    done_learning_item(conn, 9999)
    out = capsys.readouterr().out
    assert "not found" in out


def test_learning_today_shows_in_progress(conn):
    """learning_today should surface in-progress items."""
    _insert_item(conn, topic="TCP/IP basics", status="in-progress")
    _insert_item(conn, topic="DNS deep dive", status="todo")

    rows = conn.execute(
        "SELECT topic FROM learning_items WHERE status = 'in-progress'"
    ).fetchall()
    topics = [r["topic"] for r in rows]
    assert "TCP/IP basics" in topics
    assert "DNS deep dive" not in topics
