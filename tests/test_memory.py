"""
tests/test_memory.py — Alfred v1 memory links tests.
"""


def _insert_link(
    conn,
    label="Basketball content plan",
    url_or_path="https://notion.so/abc123",
    source="notion",
    area="basketball",
    tags="",
):
    conn.execute(
        """
        INSERT INTO memory_links (label, url_or_path, source, area, tags)
        VALUES (?, ?, ?, ?, ?)
        """,
        (label, url_or_path, source, area, tags or None),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_memory_link(conn):
    mid = _insert_link(conn)
    row = conn.execute(
        "SELECT * FROM memory_links WHERE id = ?", (mid,)
    ).fetchone()
    assert row["label"] == "Basketball content plan"
    assert row["source"] == "notion"
    assert row["area"] == "basketball"


def test_filter_by_source(conn):
    _insert_link(conn, label="Notion page", source="notion")
    _insert_link(
        conn,
        label="Obsidian note",
        url_or_path="/vault/ronin.md",
        source="obsidian",
        area="ronin",
    )

    rows = conn.execute(
        "SELECT label FROM memory_links WHERE source = 'notion'"
    ).fetchall()
    labels = [r["label"] for r in rows]
    assert "Notion page" in labels
    assert "Obsidian note" not in labels


def test_filter_by_area(conn):
    _insert_link(conn, label="Basketball plan", area="basketball")
    _insert_link(
        conn,
        label="RONIN notes",
        url_or_path="/vault/ronin.md",
        source="obsidian",
        area="ronin",
    )

    rows = conn.execute(
        "SELECT label FROM memory_links WHERE area = 'ronin'"
    ).fetchall()
    labels = [r["label"] for r in rows]
    assert "RONIN notes" in labels
    assert "Basketball plan" not in labels


def test_filter_by_tag(conn):
    _insert_link(conn, label="Tagged page", tags="curriculum,security")
    _insert_link(
        conn,
        label="Untagged page",
        url_or_path="https://notion.so/xyz",
        tags=None,
    )

    rows = conn.execute(
        "SELECT label FROM memory_links WHERE tags LIKE '%curriculum%'"
    ).fetchall()
    labels = [r["label"] for r in rows]
    assert "Tagged page" in labels
    assert "Untagged page" not in labels


def test_obsidian_file_path(conn):
    """Memory links should work for local Obsidian file paths, not just URLs."""
    mid = _insert_link(
        conn,
        label="RONIN architecture note",
        url_or_path="/home/user/obsidian/ronin/architecture.md",
        source="obsidian",
        area="ronin",
    )
    row = conn.execute(
        "SELECT url_or_path FROM memory_links WHERE id = ?", (mid,)
    ).fetchone()
    assert row["url_or_path"].endswith("architecture.md")
