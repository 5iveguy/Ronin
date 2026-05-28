"""
hq.py — Alfred command center / morning opener (alfred hq).

Aggregates status from all agents and Alfred's own DB into a single
operational view. Read-only — never modifies any data.

Architecture posture:
  Ronin   = security layer, top floor, always watching
  Alfred  = command layer, orchestrates all operations below
  Maya    = lead engine, generates outbound opportunities
  Elena   = booking layer, converts inbound SMS leads

GOTHAM STATE ladder:
  CLEAR    — operations stable
  WATCH    — rising priority load (high tasks accumulating)
  ELEVATED — overdue items detected
  RED      — critical tasks require attention / Ronin offline
"""
from __future__ import annotations

import json
import socket
import sqlite3
import subprocess
from datetime import date as _date
from pathlib import Path

from .db import get_connection, db_hash, DB_PATH


# ── Paths ─────────────────────────────────────────────────────────────────────

_RONIN_ROOT     = Path("/home/admin/ronin")
_RONIN_DB       = _RONIN_ROOT / "db" / "ronin_history.db"
_MAYA_ROOT      = Path("/home/admin/agents/maya_agent1.0")
_MAYA_LEADS     = _MAYA_ROOT / "data" / "leads.json"
_MAYA_CONFIG    = _MAYA_ROOT / "config" / "business.json"
_ELENA_ROOT     = Path("/home/admin/agents/elena_agent1.0")
_ELENA_LEADS    = _ELENA_ROOT / "elena_leads.json"
_ELENA_PORT     = 3000
_BRIEFING_DIR   = Path(__file__).resolve().parents[2] / "data" / "briefings" / "daily"
_BRIEFING_STATE = Path(__file__).resolve().parents[2] / "data" / "config" / "briefing_state.json"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _svc(name: str) -> str:
    try:
        r = subprocess.run(["systemctl", "is-active", name],
                           capture_output=True, text=True, timeout=3)
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return True
    except Exception:
        return False


def _load_json(path: Path) -> dict | list | None:
    if not path.exists():
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


def _ronin_stats(conn: sqlite3.Connection) -> dict:
    try:
        inc = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        ev  = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        row = conn.execute(
            "SELECT severity, created_at FROM incidents ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        sev = (row[0] or "?").upper() if row else "none"

        # High-severity open incidents
        high_open = conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE severity='high' AND status='open'"
        ).fetchone()[0]

        # Last scan from scan_history (if the table exists)
        last_scan_ts = None
        last_scan_level = None
        try:
            scan_row = conn.execute(
                "SELECT timestamp, trust_level FROM scan_history ORDER BY timestamp DESC LIMIT 1"
            ).fetchone()
            if scan_row:
                last_scan_ts    = (scan_row[0] or "")[:10]
                last_scan_level = scan_row[1]
        except Exception:
            pass

        return {
            "incidents":       inc,
            "events":          ev,
            "severity":        sev,
            "high_open":       high_open,
            "last_scan_ts":    last_scan_ts,
            "last_scan_level": last_scan_level,
        }
    except Exception:
        return {"incidents": "?", "events": "?", "severity": "err", "high_open": 0}


def _alfred_urgency(conn: sqlite3.Connection) -> dict:
    today = _date.today().strftime("%Y-%m-%d")
    rows  = conn.execute(
        "SELECT id, title, priority, due_date FROM tasks WHERE status='open' AND is_deleted=0"
    ).fetchall()
    critical  = [r for r in rows if r["priority"] == "critical"]
    high      = [r for r in rows if r["priority"] == "high"]
    overdue   = [r for r in rows if r["due_date"] and r["due_date"] < today]
    due_today = [r for r in rows if r["due_date"] and r["due_date"] == today]
    return {
        "total": len(rows),
        "critical": critical,
        "high": high,
        "overdue": overdue,
        "due_today": due_today,
    }


def _briefing_summary() -> dict:
    state  = _load_json(_BRIEFING_STATE) or {}
    tracks = state.get("tracks", {})
    bible  = tracks.get("bible", {}).get("progress", "")
    last   = None
    if _BRIEFING_DIR.exists():
        days = sorted(_BRIEFING_DIR.iterdir(), reverse=True)
        if days:
            last = days[0].name
    return {"bible": bible, "last": last}


def _gotham_state(ronin_ok: bool, has_critical: bool, has_overdue: bool, high_n: int) -> tuple[str, str]:
    if not ronin_ok:
        return "RED",      "Ronin offline"
    if has_critical:
        return "RED",      "critical tasks require attention"
    if has_overdue:
        return "ELEVATED", "overdue items detected"
    if high_n >= 3:
        return "ELEVATED", "rising priority load"
    if high_n > 0:
        return "WATCH",    "rising priority load"
    return "CLEAR",        "operations stable"


# ── Main command ──────────────────────────────────────────────────────────────

def cmd_hq() -> None:
    now = _date.today().isoformat()
    bar = "=" * 50

    print(f"\n{bar}")
    print(f"  ALFRED HQ  //  {now}")
    print(f"{bar}\n")

    # ── RONIN ─────────────────────────────────────────────────────────────────
    mon_ok   = _svc("ronin.service") == "active"
    mon_icon = "✓" if mon_ok else "✗"
    if _RONIN_DB.exists():
        try:
            rc = sqlite3.connect(str(_RONIN_DB))
            rc.row_factory = sqlite3.Row
            rs = _ronin_stats(rc)
            rc.close()
            high_str  = f"  high:{rs['high_open']}" if rs.get("high_open") else ""
            scan_str  = f"  scan:{rs['last_scan_ts']}" if rs.get("last_scan_ts") else ""
            level_str = f" [{rs['last_scan_level']}]" if rs.get("last_scan_level") else ""
            print(f"  [RONIN]    {mon_icon} monitor:5002   incidents:{rs['incidents']:<5}{high_str}{scan_str}{level_str}")
        except Exception as e:
            print(f"  [RONIN]    {mon_icon} monitor:5002   db error: {e}")
    else:
        print(f"  [RONIN]    {mon_icon} monitor:5002   db not found")

    # ── ALFRED ────────────────────────────────────────────────────────────────
    urg    = None
    crit_n = high_n = over_n = today_n = total = 0
    try:
        conn = get_connection()
        urg  = _alfred_urgency(conn)
        conn.close()
    except Exception as e:
        print(f"  [ALFRED]   db error: {e}")

    if urg is not None:
        crit_n  = len(urg["critical"])
        high_n  = len(urg["high"])
        over_n  = len(urg["overdue"])
        today_n = len(urg["due_today"])
        total   = urg["total"]
        today_str = f"  today:{today_n}" if today_n > 0 else ""
        alfred_line = f"  [ALFRED]   tasks:{total:<4} open   critical:{crit_n:<3}  high:{high_n:<3}  overdue:{over_n}{today_str}"
        print(alfred_line)
        for t in urg["critical"]:
            print(f"             !! CRITICAL  [{t['id']}] {t['title']}")
        for t in urg["overdue"]:
            print(f"             !! OVERDUE   [{t['id']}] {t['title']}  due {t['due_date']}")

    # ── MAYA ──────────────────────────────────────────────────────────────────
    maya_leads  = _load_json(_MAYA_LEADS)
    maya_config = _load_json(_MAYA_CONFIG)
    if maya_leads and isinstance(maya_leads, list):
        m_total    = len(maya_leads)
        m_uncalled = sum(1 for ld in maya_leads if not ld.get("called"))
        industry   = (maya_config or {}).get("industry", "?")
        city       = (maya_config or {}).get("city", "?")
        print(f"  [MAYA]     leads:{m_total:<4}  uncalled:{m_uncalled:<4}  target: {industry} / {city}")
    else:
        print(f"  [MAYA]     no leads  (run: alfred maya-run)")

    # ── ELENA ─────────────────────────────────────────────────────────────────
    elena_leads = _load_json(_ELENA_LEADS)
    port_str    = "open" if _port_open(_ELENA_PORT) else "closed"
    if elena_leads and isinstance(elena_leads, dict):
        e_total = len(elena_leads)
        booked  = sum(1 for ld in elena_leads.values()
                      if isinstance(ld, dict) and ld.get("status") == "BOOKED")
        print(f"  [ELENA]    leads:{e_total:<4}  port:{port_str:<7}  booked:{booked}")
    else:
        print(f"  [ELENA]    no leads  port:{port_str}")

    # ── BRIEFING ──────────────────────────────────────────────────────────────
    br        = _briefing_summary()
    last_str  = br["last"] or "never"
    bible_str = br["bible"] or "not started"
    print(f"  [BRIEFING] last run: {last_str:<12}  bible: {bible_str}")

    # ── DB fingerprint ────────────────────────────────────────────────────────
    digest = db_hash()
    if digest:
        print(f"\n  db  {digest[:16]}…{digest[-8:]}  {DB_PATH}")

    # ── GOTHAM STATE ──────────────────────────────────────────────────────────
    state, reason = _gotham_state(mon_ok, crit_n > 0, over_n > 0, high_n)
    print(f"\n  GOTHAM STATE: {state} — {reason}")
    print(f"{bar}\n")

