"""
agents.py — Agent inventory backed by data/config/agents.yaml.
Read-only. Never modifies system state.
"""

from __future__ import annotations

import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

_AGENTS_YAML = Path(__file__).resolve().parents[2] / "data" / "config" / "agents.yaml"
_RONIN_DB    = Path("/home/admin/ronin/db/ronin_history.db")


def _load_agents() -> dict[str, Any]:
    try:
        import yaml
    except ImportError:
        print("Error: pyyaml is required for agent commands. Run: pip install pyyaml", file=sys.stderr)
        sys.exit(1)

    if not _AGENTS_YAML.exists():
        print(f"Error: agents.yaml not found at {_AGENTS_YAML}", file=sys.stderr)
        sys.exit(1)

    with open(_AGENTS_YAML) as f:
        data = yaml.safe_load(f)

    agents = data.get("agents") if isinstance(data, dict) else None
    if not isinstance(agents, dict):
        print(f"Error: agents.yaml must have a top-level 'agents' mapping.", file=sys.stderr)
        sys.exit(1)

    return agents


def _service_status(service_name: str) -> str:
    try:
        result = subprocess.run(
            ["systemctl", "is-active", service_name],
            capture_output=True, text=True, timeout=3,
        )
        return result.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _ronin_scan_facts(path_str: str) -> dict:
    """Query Ronin scan_history for files under this agent path. Returns {} on any error."""
    if not _RONIN_DB.exists():
        return {}
    try:
        conn = sqlite3.connect(str(_RONIN_DB))
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        like_pattern = path_str.rstrip("/") + "/%"
        # Total scans under this path
        c.execute(
            "SELECT COUNT(*) FROM scan_history WHERE filepath LIKE ?",
            (like_pattern,),
        )
        total = c.fetchone()[0]
        # Last scan under this path
        c.execute(
            """SELECT timestamp, filepath, action, trust_score, trust_level
               FROM scan_history WHERE filepath LIKE ?
               ORDER BY timestamp DESC LIMIT 1""",
            (like_pattern,),
        )
        row = c.fetchone()
        conn.close()
        if row:
            return {
                "scan_total":  total,
                "last_ts":     (row["timestamp"] or "")[:19],
                "last_path":   row["filepath"],
                "last_action": row["action"],
                "last_score":  row["trust_score"],
                "last_level":  row["trust_level"],
            }
        return {"scan_total": total}
    except Exception:
        return {}


def list_agents() -> None:
    agents = _load_agents()
    print("=== Agent Inventory ===\n")
    for name, cfg in agents.items():
        if not isinstance(cfg, dict):
            print(f"  {name}  [malformed entry — expected a mapping]")
            continue
        agent_type = cfg.get("type", "unknown")
        path       = cfg.get("path", "(no path)")
        exists     = Path(path).exists() if path != "(no path)" else False
        path_icon  = "✓" if exists else "✗"
        services   = cfg.get("services", {})

        # Brief Ronin scan visibility
        scan_hint = ""
        if exists:
            facts = _ronin_scan_facts(path)
            if facts.get("last_ts"):
                level = facts.get("last_level") or "?"
                scan_hint = f"  scan:{facts['last_ts'][:10]}  [{level}]"
            elif facts.get("scan_total", 0) == 0:
                scan_hint = "  scan: no records"

        print(f"  {path_icon} {name}  [{agent_type}]{scan_hint}")
        print(f"    path     : {path}")
        if isinstance(services, dict) and services:
            svc_pairs = ", ".join(f"{k}={v}" for k, v in services.items())
            print(f"    services : {svc_pairs}")
        print()


def show_agent(name: str) -> None:
    agents = _load_agents()

    if name not in agents:
        known = ", ".join(sorted(agents.keys()))
        print(f"Error: Unknown agent '{name}'.\nKnown agents: {known}", file=sys.stderr)
        sys.exit(1)

    cfg        = agents[name]
    agent_type = cfg.get("type", "unknown")
    path_str   = cfg.get("path", "(no path)")
    services   = cfg.get("services", {})

    path = Path(path_str)

    print(f"\n=== Agent: {name} ===\n")
    print(f"  Type     : {agent_type}")
    print(f"  Path     : {path_str}")

    exists = path.exists()
    is_dir = path.is_dir() if exists else False
    print(f"  Exists   : {'yes' if exists else 'no  ← path not found on disk'}")
    if exists:
        print(f"  Is dir   : {'yes' if is_dir else 'no  ← expected a directory'}")

    if isinstance(services, dict) and services:
        print(f"\n  Services:")
        for unit_key, unit_name in services.items():
            status = _service_status(unit_name)
            print(f"    {unit_key:<10} ({unit_name}): {status}")

    # ── Scan history (Ronin) ─────────────────────────────────────────────────
    print(f"\n  Scan history")
    if not _RONIN_DB.exists():
        print(f"    — Ronin DB not available")
    elif not exists:
        print(f"    — path not on disk; cannot query scan records")
    else:
        facts = _ronin_scan_facts(path_str)
        if not facts:
            print(f"    — DB query failed")
        else:
            total = facts.get("scan_total", 0)
            print(f"    Total        : {total}")
            if facts.get("last_ts"):
                print(f"    Last scan    : {facts['last_ts']}")
                print(f"    Last file    : {facts['last_path']}")
                action = facts.get("last_action", "—")
                score  = facts.get("last_score", "—")
                level  = facts.get("last_level", "—")
                print(f"    Result       : {action}  trust={score}  [{level}]")
            elif total == 0:
                print(f"    No records for this path")
    print()
