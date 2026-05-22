"""
tests/test_ronin.py — Alfred v1 RONIN upgrade tracking tests.
"""

from alfred.ronin import done_ronin_upgrade, update_ronin_upgrade


def _insert_upgrade(
    conn,
    title="Add anomaly detection",
    area="detection",
    priority="high",
    status="idea",
):
    conn.execute(
        """
        INSERT INTO ronin_upgrades (area, title, priority, status)
        VALUES (?, ?, ?, ?)
        """,
        (area, title, priority, status),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_upgrade(conn):
    uid = _insert_upgrade(conn, title="Improve baseline scoring")
    row = conn.execute(
        "SELECT * FROM ronin_upgrades WHERE id = ?", (uid,)
    ).fetchone()
    assert row["title"] == "Improve baseline scoring"
    assert row["priority"] == "high"
    assert row["status"] == "idea"


def test_done_upgrade(conn, capsys):
    uid = _insert_upgrade(conn, title="Log rotation fix")
    done_ronin_upgrade(conn, uid)
    row = conn.execute(
        "SELECT status FROM ronin_upgrades WHERE id = ?", (uid,)
    ).fetchone()
    assert row["status"] == "done"
    out = capsys.readouterr().out
    assert "Log rotation fix" in out


def test_done_upgrade_not_found(conn, capsys):
    done_ronin_upgrade(conn, 9999)
    out = capsys.readouterr().out
    assert "not found" in out


def test_list_excludes_done(conn):
    uid_open = _insert_upgrade(conn, title="Open upgrade", status="idea")
    uid_done = _insert_upgrade(conn, title="Finished upgrade", status="done")

    rows = conn.execute(
        "SELECT id FROM ronin_upgrades WHERE status != 'done'"
    ).fetchall()
    ids = [r["id"] for r in rows]
    assert uid_open in ids
    assert uid_done not in ids


def test_priority_filter(conn):
    _insert_upgrade(conn, title="High priority fix", priority="high")
    _insert_upgrade(conn, title="Low priority idea", priority="low")

    rows = conn.execute(
        "SELECT title FROM ronin_upgrades WHERE priority = 'high'"
    ).fetchall()
    titles = [r["title"] for r in rows]
    assert "High priority fix" in titles
    assert "Low priority idea" not in titles


def test_area_filter(conn):
    _insert_upgrade(conn, title="Detection upgrade", area="detection")
    _insert_upgrade(conn, title="Scoring upgrade", area="scoring")

    rows = conn.execute(
        "SELECT title FROM ronin_upgrades WHERE area = 'detection'"
    ).fetchall()
    titles = [r["title"] for r in rows]
    assert "Detection upgrade" in titles
    assert "Scoring upgrade" not in titles
