"""
tests/test_ronin_status.py — Unit tests for Ronin posture logic and status helpers.

Tests the _posture_verdict() ladder and _ronin_db_posture() extraction logic
using an in-memory Ronin-schema DB — no live Ronin service required.
"""

import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest


# ── Import the functions under test ──────────────────────────────────────────

from alfred.ronin_runtime import _posture_verdict, _ronin_db_posture, _file_sha256


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ronin_mem_db() -> sqlite3.Connection:
    """In-memory Ronin-schema DB for testing."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE incidents (
            id TEXT PRIMARY KEY,
            tenant_id INTEGER,
            agent_id INTEGER,
            status TEXT,
            severity TEXT,
            title TEXT,
            category TEXT,
            mode_at_creation TEXT DEFAULT 'normal',
            created_at TEXT,
            updated_at TEXT
        );
        CREATE TABLE events (
            id TEXT PRIMARY KEY,
            agent_id INTEGER,
            type TEXT,
            severity TEXT,
            occurred_at TEXT,
            attributes TEXT
        );
        CREATE TABLE incident_events (
            incident_id TEXT,
            event_id TEXT
        );
        CREATE TABLE scan_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            filename TEXT,
            filepath TEXT,
            action TEXT,
            reason TEXT,
            trust_score INTEGER,
            trust_level TEXT,
            file_hash TEXT,
            risk_flags TEXT
        );
    """)
    return conn


# ── _posture_verdict tests ────────────────────────────────────────────────────

def test_posture_red_when_service_offline():
    state, reason = _posture_verdict(False, 0, 0, "HIGH")
    assert state == "RED"
    assert "offline" in reason.lower()


def test_posture_red_when_high_severity_open():
    state, reason = _posture_verdict(True, 3, 0, "HIGH")
    assert state == "RED"
    assert "high" in reason.lower()
    assert "3" in reason


def test_posture_elevated_when_medium_open():
    state, reason = _posture_verdict(True, 0, 5, "MEDIUM")
    assert state == "ELEVATED"
    assert "medium" in reason.lower()


def test_posture_watch_when_low_trust():
    state, reason = _posture_verdict(True, 0, 0, "LOW")
    assert state == "WATCH"
    assert "LOW" in reason


def test_posture_watch_when_medium_trust():
    state, reason = _posture_verdict(True, 0, 0, "MEDIUM")
    assert state == "WATCH"
    assert "MEDIUM" in reason


def test_posture_clear_when_all_ok():
    state, reason = _posture_verdict(True, 0, 0, "HIGH")
    assert state == "CLEAR"
    assert "stable" in reason.lower()


def test_posture_clear_with_trusted_level():
    state, reason = _posture_verdict(True, 0, 0, "TRUSTED")
    assert state == "CLEAR"


def test_posture_clear_when_no_scan_history():
    state, reason = _posture_verdict(True, 0, 0, None)
    assert state == "CLEAR"


def test_posture_red_service_beats_high_incidents():
    # Service offline takes precedence over anything
    state, reason = _posture_verdict(False, 10, 10, "HIGH")
    assert state == "RED"
    assert "offline" in reason.lower()


def test_posture_singular_incident_grammar():
    state, reason = _posture_verdict(True, 1, 0, None)
    assert "1 high-severity incident open" == reason


def test_posture_plural_incident_grammar():
    state, reason = _posture_verdict(True, 2, 0, None)
    assert "2 high-severity incidents open" == reason


# ── _ronin_db_posture tests ───────────────────────────────────────────────────

def test_ronin_db_posture_empty_db():
    conn = _ronin_mem_db()
    result = _ronin_db_posture(conn)
    conn.close()
    assert result.get("inc_total") == 0
    assert result.get("ev_total") == 0
    assert result.get("scan_total") == 0
    assert "last_scan_ts" not in result


def test_ronin_db_posture_counts_incidents():
    conn = _ronin_mem_db()
    conn.executescript("""
        INSERT INTO incidents (id, status, severity, title, created_at)
        VALUES
          ('i1', 'open',     'high',   'Test H', '2026-03-01T10:00:00Z'),
          ('i2', 'open',     'medium', 'Test M', '2026-03-01T11:00:00Z'),
          ('i3', 'resolved', 'high',   'Old H',  '2026-02-01T00:00:00Z');
    """)
    result = _ronin_db_posture(conn)
    conn.close()
    assert result["inc_total"] == 3
    assert result["inc_high_open"] == 1
    assert result["inc_medium_open"] == 1


def test_ronin_db_posture_latest_incident():
    conn = _ronin_mem_db()
    conn.executescript("""
        INSERT INTO incidents (id, status, severity, title, created_at)
        VALUES
          ('i1', 'open', 'high', 'Alpha', '2026-01-01T00:00:00Z'),
          ('i2', 'open', 'medium', 'Beta', '2026-03-30T22:00:00Z');
    """)
    result = _ronin_db_posture(conn)
    conn.close()
    assert result["latest_inc_id"] == "i2"
    assert result["latest_inc_sev"] == "MEDIUM"
    assert result["latest_inc_title"] == "Beta"


def test_ronin_db_posture_scan_history():
    conn = _ronin_mem_db()
    conn.execute("""
        INSERT INTO scan_history (timestamp, filepath, action, trust_score, trust_level)
        VALUES ('2026-03-30T15:00:00', '/home/admin/test.py', 'ALLOW', 90, 'HIGH')
    """)
    conn.commit()
    result = _ronin_db_posture(conn)
    conn.close()
    assert result["scan_total"] == 1
    assert "2026-03-30" in result["last_scan_ts"]
    assert result["last_scan_action"] == "ALLOW"
    assert result["last_scan_score"] == 90
    assert result["last_scan_level"] == "HIGH"


def test_ronin_db_posture_scan_returns_most_recent():
    conn = _ronin_mem_db()
    conn.executescript("""
        INSERT INTO scan_history (timestamp, filepath, action, trust_score, trust_level)
        VALUES
          ('2026-01-01T00:00:00', '/old.py', 'BLOCK', 10, 'LOW'),
          ('2026-03-30T22:00:00', '/new.py', 'ALLOW', 80, 'MEDIUM');
    """)
    result = _ronin_db_posture(conn)
    conn.close()
    assert result["last_scan_path"] == "/new.py"
    assert result["last_scan_level"] == "MEDIUM"


# ── _file_sha256 tests ────────────────────────────────────────────────────────

def test_file_sha256_matches_known_value():
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as f:
        f.write(b'{"test": true}')
        path = Path(f.name)
    expected = hashlib.sha256(b'{"test": true}').hexdigest()
    assert _file_sha256(path) == expected
    path.unlink()


def test_file_sha256_missing_file_returns_empty():
    result = _file_sha256(Path("/nonexistent/path/file.json"))
    assert result == ""


def test_file_sha256_empty_file():
    with tempfile.NamedTemporaryFile(delete=False) as f:
        path = Path(f.name)
    expected = hashlib.sha256(b"").hexdigest()
    assert _file_sha256(path) == expected
    path.unlink()


# ── cmd_ronin_status smoke test ───────────────────────────────────────────────

def test_ronin_status_runs_without_crash(capsys):
    """cmd_ronin_status() must complete without exception even with no Ronin infra."""
    from alfred.ronin_runtime import cmd_ronin_status
    # Patch _RONIN_DB to a nonexistent path so no live DB is needed
    with patch("alfred.ronin_runtime._RONIN_DB", Path("/nonexistent/ronin.db")):
        with patch("alfred.ronin_runtime._RONIN_BASELINE", Path("/nonexistent/baseline.json")):
            with patch("alfred.ronin_runtime._RONIN_ROOT", Path("/nonexistent")):
                cmd_ronin_status()
    out = capsys.readouterr().out
    assert "RONIN STATUS" in out
    assert "POSTURE" in out


def test_ronin_status_posture_line_present(capsys):
    from alfred.ronin_runtime import cmd_ronin_status
    with patch("alfred.ronin_runtime._RONIN_DB", Path("/nonexistent/ronin.db")):
        with patch("alfred.ronin_runtime._RONIN_BASELINE", Path("/nonexistent/baseline.json")):
            with patch("alfred.ronin_runtime._RONIN_ROOT", Path("/nonexistent")):
                cmd_ronin_status()
    out = capsys.readouterr().out
    assert any(
        state in out for state in ("CLEAR", "WATCH", "ELEVATED", "RED")
    ), f"Expected GOTHAM state in output, got: {out}"
