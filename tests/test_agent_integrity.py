"""
tests/test_agent_integrity.py — Tests for Ronin scan-history integration in agent-show.

Verifies _ronin_scan_facts() returns correct data from an in-memory Ronin-schema DB,
and that show_agent() surfaces integrity facts correctly.
"""

import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest

from alfred.agents import _ronin_scan_facts


# ── In-memory Ronin scan_history DB ──────────────────────────────────────────

def _scan_db_with_rows(rows: list[tuple]) -> sqlite3.Connection:
    """Create in-memory scan_history DB with given (timestamp, filepath, action, trust_score, trust_level) rows."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE scan_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            filepath TEXT,
            action TEXT,
            trust_score INTEGER,
            trust_level TEXT
        )
    """)
    conn.executemany(
        "INSERT INTO scan_history (timestamp, filepath, action, trust_score, trust_level) VALUES (?,?,?,?,?)",
        rows,
    )
    conn.commit()
    return conn


# ── _ronin_scan_facts tests ───────────────────────────────────────────────────

def test_scan_facts_no_db_returns_empty(tmp_path):
    """When _RONIN_DB does not exist, returns empty dict."""
    with patch("alfred.agents._RONIN_DB", tmp_path / "nonexistent.db"):
        result = _ronin_scan_facts("/home/admin/alfred-v1")
    assert result == {}


def test_scan_facts_returns_total_and_last(tmp_path):
    """Returns scan_total and last_* keys when records exist under path."""
    db_path = tmp_path / "ronin.db"
    conn = _scan_db_with_rows([
        ("2026-01-01T10:00:00", "/home/admin/alfred-v1/a.py", "ALLOW", 90, "HIGH"),
        ("2026-03-30T22:00:00", "/home/admin/alfred-v1/b.py", "ALLOW", 80, "MEDIUM"),
    ])
    # Write to file for sqlite3 to open via path
    import shutil, os
    conn.close()
    # Use actual file path approach via monkey-patch
    with patch("alfred.agents._RONIN_DB", _RONIN_DB_path := tmp_path / "ronin.db"):
        # Re-create using sqlite3 at path
        file_conn = sqlite3.connect(str(_RONIN_DB_path))
        file_conn.execute("""
            CREATE TABLE scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT, filepath TEXT, action TEXT,
                trust_score INTEGER, trust_level TEXT
            )
        """)
        file_conn.executemany(
            "INSERT INTO scan_history (timestamp, filepath, action, trust_score, trust_level) VALUES (?,?,?,?,?)",
            [
                ("2026-01-01T10:00:00", "/home/admin/alfred-v1/a.py", "ALLOW", 90, "HIGH"),
                ("2026-03-30T22:00:00", "/home/admin/alfred-v1/b.py", "ALLOW", 80, "MEDIUM"),
            ],
        )
        file_conn.commit()
        file_conn.close()

        result = _ronin_scan_facts("/home/admin/alfred-v1")

    assert result["scan_total"] == 2
    assert "2026-03-30" in result["last_ts"]
    assert result["last_path"] == "/home/admin/alfred-v1/b.py"
    assert result["last_action"] == "ALLOW"
    assert result["last_score"] == 80
    assert result["last_level"] == "MEDIUM"


def test_scan_facts_no_records_for_path(tmp_path):
    """Returns scan_total=0 and no last_* keys when no records match path."""
    db_path = tmp_path / "ronin.db"
    file_conn = sqlite3.connect(str(db_path))
    file_conn.execute("""
        CREATE TABLE scan_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT, filepath TEXT, action TEXT,
            trust_score INTEGER, trust_level TEXT
        )
    """)
    file_conn.execute(
        "INSERT INTO scan_history (timestamp, filepath, action, trust_score, trust_level) VALUES (?,?,?,?,?)",
        ("2026-03-30T22:00:00", "/some/other/path/file.py", "ALLOW", 90, "HIGH"),
    )
    file_conn.commit()
    file_conn.close()

    with patch("alfred.agents._RONIN_DB", db_path):
        result = _ronin_scan_facts("/home/admin/alfred-v1")

    assert result.get("scan_total", 0) == 0
    assert "last_ts" not in result


def test_scan_facts_returns_most_recent(tmp_path):
    """When multiple records exist, returns the most recent by timestamp."""
    db_path = tmp_path / "ronin.db"
    file_conn = sqlite3.connect(str(db_path))
    file_conn.execute("""
        CREATE TABLE scan_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT, filepath TEXT, action TEXT,
            trust_score INTEGER, trust_level TEXT
        )
    """)
    file_conn.executemany(
        "INSERT INTO scan_history (timestamp, filepath, action, trust_score, trust_level) VALUES (?,?,?,?,?)",
        [
            ("2026-01-01T00:00:00", "/home/admin/alfred-v1/old.py", "BLOCK", 10, "LOW"),
            ("2026-03-30T23:59:59", "/home/admin/alfred-v1/new.py", "ALLOW", 95, "HIGH"),
        ],
    )
    file_conn.commit()
    file_conn.close()

    with patch("alfred.agents._RONIN_DB", db_path):
        result = _ronin_scan_facts("/home/admin/alfred-v1")

    assert result["last_path"] == "/home/admin/alfred-v1/new.py"
    assert result["last_level"] == "HIGH"


# ── show_agent smoke test ─────────────────────────────────────────────────────

def test_show_agent_outputs_ronin_section(tmp_path, capsys):
    """show_agent() must print a Ronin scan history section."""
    import yaml
    agents_yaml = tmp_path / "agents.yaml"
    agents_yaml.write_text(yaml.dump({
        "agents": {
            "alfred": {
                "type": "cli",
                "path": str(tmp_path),
            }
        }
    }))

    with patch("alfred.agents._AGENTS_YAML", agents_yaml):
        with patch("alfred.agents._RONIN_DB", Path("/nonexistent/ronin.db")):
            from alfred.agents import show_agent
            show_agent("alfred")

    out = capsys.readouterr().out
    assert "Scan history" in out


def test_show_agent_unknown_exits(tmp_path, capsys):
    """show_agent() with unknown name exits non-zero."""
    import yaml
    agents_yaml = tmp_path / "agents.yaml"
    agents_yaml.write_text(yaml.dump({"agents": {"alfred": {"type": "cli", "path": "/tmp"}}}))

    with patch("alfred.agents._AGENTS_YAML", agents_yaml):
        with pytest.raises(SystemExit) as exc:
            from alfred.agents import show_agent
            show_agent("nonexistent-agent")
    assert exc.value.code != 0
