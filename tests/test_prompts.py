"""
tests/test_prompts.py — Alfred v1 prompt tracking tests.
"""

from alfred.prompts import show_prompt


def _insert_prompt(
    conn,
    label="ep-outline-template",
    area="noah-knight",
    tool="claude",
    prompt_text="Write an episode outline for...",
    output_notes="Worked well for Ep 1",
):
    conn.execute(
        """
        INSERT INTO prompt_runs (label, area, tool, prompt_text, output_notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        (label, area, tool, prompt_text, output_notes),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def test_insert_prompt(conn):
    pid = _insert_prompt(conn)
    row = conn.execute(
        "SELECT * FROM prompt_runs WHERE id = ?", (pid,)
    ).fetchone()
    assert row["label"] == "ep-outline-template"
    assert row["tool"] == "claude"
    assert row["area"] == "noah-knight"


def test_prompt_text_stored(conn):
    pid = _insert_prompt(conn, prompt_text="Explain TCP handshake simply")
    row = conn.execute(
        "SELECT prompt_text FROM prompt_runs WHERE id = ?", (pid,)
    ).fetchone()
    assert "TCP handshake" in row["prompt_text"]


def test_filter_by_area(conn):
    _insert_prompt(conn, label="basketball-hook", area="basketball")
    _insert_prompt(conn, label="ronin-scan-summary", area="ronin")

    rows = conn.execute(
        "SELECT label FROM prompt_runs WHERE area = 'basketball'"
    ).fetchall()
    labels = [r["label"] for r in rows]
    assert "basketball-hook" in labels
    assert "ronin-scan-summary" not in labels


def test_show_prompt_not_found(conn, capsys):
    show_prompt(conn, 9999)
    out = capsys.readouterr().out
    assert "not found" in out


def test_multiple_prompt_runs(conn):
    """Should be able to log many runs without conflict."""
    for i in range(10):
        _insert_prompt(conn, label=f"prompt-{i}", area="ops")

    count = conn.execute("SELECT COUNT(*) FROM prompt_runs").fetchone()[0]
    assert count == 10
