"""
elena_ops.py — Alfred read-only operational awareness for Elena SMS booking agent.
Elena has no native CLI and no registered systemd unit.
This module provides visibility only — never modifies Elena or its data.
"""
from __future__ import annotations

import datetime
import json
import socket
import subprocess
import sys
from pathlib import Path

_ELENA_ROOT   = Path("/home/admin/agents/elena_agent1.0")
_ELENA_SERVER = _ELENA_ROOT / "server.py"
_ELENA_LEADS  = _ELENA_ROOT / "elena_leads.json"
_ELENA_PORT   = 3000

_KNOWN_STATES = [
    "COLLECTING_DETAILS", "COLLECTING_CITY", "CONFIRMING_JOB",
    "WAITING_FOR_PHOTOS", "COLLECTING_ADDRESS", "OWNER_CONFIRM",
    "BOOKED", "REENGAGED",
]


def _port_listening(port: int = _ELENA_PORT, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except Exception:
        return False


def _load_leads() -> dict:
    if not _ELENA_LEADS.exists():
        return {}
    try:
        with open(_ELENA_LEADS) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _fmt_ts(ts: int | str | None) -> str:
    """Convert a unix timestamp or ISO string to a compact human-readable form."""
    if ts is None:
        return "—"
    try:
        return datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(ts)[:16]


def _clean_phone(raw: str) -> str:
    """Strip leading/trailing whitespace from Twilio-delivered phone keys."""
    return raw.strip()


# ── elena-health ──────────────────────────────────────────────────────────────

def cmd_elena_health() -> None:
    print("\n=== Elena Health ===\n")
    print("  Note: Elena has no native CLI or systemd unit. Read-only visibility.\n")

    server_ok = _ELENA_SERVER.exists()
    leads_ok  = _ELENA_LEADS.exists()
    port_ok   = _port_listening()

    print(f"  {'✓' if server_ok else '✗'} server.py  : {_ELENA_SERVER}")
    print(f"  {'✓' if leads_ok else '✗'} leads file : {_ELENA_LEADS}")
    print(f"  {'✓' if port_ok  else '✗'} port 3000  : {'listening' if port_ok else 'not reachable'}")

    if leads_ok:
        leads = _load_leads()
        counts: dict[str, int] = {}
        for ld in leads.values():
            if isinstance(ld, dict):
                st = ld.get("status", "UNKNOWN")
                counts[st] = counts.get(st, 0) + 1

        print(f"\n  Total leads  : {len(leads)}")
        for state in _KNOWN_STATES:
            n = counts.get(state, 0)
            if n:
                print(f"    {state:<28}: {n}")
        for st, n in counts.items():
            if st not in _KNOWN_STATES:
                print(f"    {st:<28}: {n}  (unrecognized state)")
    print()


# ── elena-logs ────────────────────────────────────────────────────────────────

def cmd_elena_logs(lines: int = 50) -> None:
    print(f"\n=== Elena Logs ===\n")
    print("  Note: Elena runs as a bare Flask process. No systemd unit registered.\n")

    fetched = False
    try:
        r = subprocess.run(
            ["journalctl", "-n", str(lines), "--no-pager",
             "--output=short", "--grep", "elena"],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0 and r.stdout.strip():
            print(r.stdout)
            fetched = True
    except Exception:
        pass

    if not fetched:
        print("  journalctl: no elena-related entries found.\n")
        leads = _load_leads()
        if not leads:
            print(f"  {_ELENA_LEADS}: not found or empty.\n")
            return

        sortable = [
            (_clean_phone(phone), ld)
            for phone, ld in leads.items()
            if isinstance(ld, dict)
        ]
        sortable.sort(
            key=lambda x: x[1].get("last_seen_at") or x[1].get("created_at") or 0,
            reverse=True,
        )

        print(f"  Recent lead activity  ({len(sortable)} total, newest first)\n")
        print(f"  {'Phone':<16}  {'Status':<22}  {'Name':<20}  {'Last seen'}")
        print(f"  {'─'*16}  {'─'*22}  {'─'*20}  {'─'*16}")

        for phone, ld in sortable[:lines]:
            status   = (ld.get("status") or "UNKNOWN")[:22]
            name     = (ld.get("name") or "—")[:20]
            ts_raw   = ld.get("last_seen_at") or ld.get("created_at")
            last_seen = _fmt_ts(ts_raw)
            print(f"  {phone:<16}  {status:<22}  {name:<20}  {last_seen}")
    print()
