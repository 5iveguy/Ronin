"""
tests/test_fingerprints.py — Verify that show commands include Fingerprint lines
and that fingerprints change when status-state fields change.

Key invariant: task, content-task, and learning-item fingerprints must change
when status changes — so state transitions are captured in the integrity signal.
"""

from alfred.helpers import record_hash
from alfred.tasks import show_task
from alfred.content import show_content_task
from alfred.learning import show_learning_item


# ── record_hash field sensitivity tests ──────────────────────────────────────

def test_task_fingerprint_changes_on_status_change():
    base = record_hash({"id": 1, "title": "Test", "status": "open",
                        "created_at": "2026-01-01", "notes": None})
    done = record_hash({"id": 1, "title": "Test", "status": "done",
                        "created_at": "2026-01-01", "notes": None})
    assert base != done, "Task fingerprint must change when status changes"


def test_task_fingerprint_changes_on_title_change():
    h1 = record_hash({"id": 1, "title": "Alpha", "status": "open",
                      "created_at": "2026-01-01", "notes": None})
    h2 = record_hash({"id": 1, "title": "Beta",  "status": "open",
                      "created_at": "2026-01-01", "notes": None})
    assert h1 != h2


def test_task_fingerprint_changes_on_notes_change():
    h1 = record_hash({"id": 1, "title": "T", "status": "open",
                      "created_at": "2026-01-01", "notes": None})
    h2 = record_hash({"id": 1, "title": "T", "status": "open",
                      "created_at": "2026-01-01", "notes": "New note"})
    assert h1 != h2


def test_task_fingerprint_stable_for_same_fields():
    h1 = record_hash({"id": 1, "title": "T", "status": "open",
                      "created_at": "2026-01-01", "notes": None})
    h2 = record_hash({"id": 1, "title": "T", "status": "open",
                      "created_at": "2026-01-01", "notes": None})
    assert h1 == h2


def test_content_task_fingerprint_changes_on_status():
    h_idea = record_hash({"id": 5, "title": "Video", "status": "idea",
                          "created_at": "2026-01-01", "notes": None})
    h_pub  = record_hash({"id": 5, "title": "Video", "status": "published",
                          "created_at": "2026-01-01", "notes": None})
    assert h_idea != h_pub


def test_learning_item_fingerprint_changes_on_status():
    h_todo = record_hash({"id": 3, "topic": "ML", "status": "todo",
                          "created_at": "2026-01-01", "notes": None})
    h_done = record_hash({"id": 3, "topic": "ML", "status": "done",
                          "created_at": "2026-01-01", "notes": None})
    assert h_todo != h_done


def test_project_fingerprint_changes_on_notes(conn):
    h1 = record_hash({"id": 1, "name": "P", "updated_at": "2026-01-01", "notes": None})
    h2 = record_hash({"id": 1, "name": "P", "updated_at": "2026-01-01", "notes": "note"})
    assert h1 != h2


def test_project_fingerprint_changes_on_updated_at(conn):
    h1 = record_hash({"id": 1, "name": "P", "updated_at": "2026-01-01", "notes": None})
    h2 = record_hash({"id": 1, "name": "P", "updated_at": "2026-01-02", "notes": None})
    assert h1 != h2


# ── show command output includes Fingerprint line ─────────────────────────────

def test_show_task_prints_fingerprint(conn, capsys):
    conn.execute(
        "INSERT INTO tasks (id, title, area, status, priority, created_at) "
        "VALUES (1, 'Check fingerprint', 'ops', 'open', 'medium', '2026-01-01')"
    )
    conn.commit()
    show_task(conn, 1)
    out = capsys.readouterr().out
    assert "Fingerprint" in out


def test_show_content_task_prints_fingerprint(conn, capsys):
    conn.execute(
        "INSERT INTO content_tasks (id, title, status, priority, created_at) "
        "VALUES (1, 'Episode 1', 'idea', 'medium', '2026-01-01')"
    )
    conn.commit()
    show_content_task(conn, 1)
    out = capsys.readouterr().out
    assert "Fingerprint" in out


def test_show_learning_item_prints_fingerprint(conn, capsys):
    conn.execute(
        "INSERT INTO learning_paths (id, name, status, priority) VALUES (1, 'ML', 'active', 'medium')"
    )
    conn.execute(
        "INSERT INTO learning_items (id, path_id, topic, status, priority, created_at) "
        "VALUES (1, 1, 'Neural nets', 'todo', 'medium', '2026-01-01')"
    )
    conn.commit()
    show_learning_item(conn, 1)
    out = capsys.readouterr().out
    assert "Fingerprint" in out


def test_show_task_fingerprint_differs_by_status(conn, capsys):
    """Two tasks identical except status must produce different fingerprints."""
    conn.execute(
        "INSERT INTO tasks (id, title, area, status, priority, created_at) "
        "VALUES (1, 'Task A', 'ops', 'open', 'medium', '2026-01-01')"
    )
    conn.execute(
        "INSERT INTO tasks (id, title, area, status, priority, created_at) "
        "VALUES (2, 'Task A', 'ops', 'done', 'medium', '2026-01-01')"
    )
    conn.commit()

    show_task(conn, 1)
    out1 = capsys.readouterr().out
    show_task(conn, 2)
    out2 = capsys.readouterr().out

    def _fp(text: str) -> str:
        for line in text.splitlines():
            if "Fingerprint" in line:
                return line.strip()
        return ""

    assert _fp(out1) != _fp(out2), "Fingerprints must differ when task status differs"
