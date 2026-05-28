"""
ronin_runtime.py — Alfred wrapper for the Ronin cybersecurity runtime.

Ronin = Personal Integrity & Operational Monitoring System.
Protects workflow continuity, source integrity, operator awareness,
and trusted execution environments.

The Operator decides. Ronin enforces. Ronin interprets.
Ronin does not guess intent — it verifies trust mathematically.

Commands (exposed via `alfred ronin <subcommand>`):
  scan              — scan a path or agent for integrity violations
  approve           — approve a path in the Ronin baseline
  status            — posture overview: services, CLI, DB, baseline, mode
  lockdown          — engage Ronin lockdown mode
  safe-mode         — engage Ronin safe mode
  resume            — resume normal operations (exit safe-mode/lockdown)
  rebuild-baseline  — rebuild the integrity baseline
  timeline          — agent event history from the Ronin DB
  incidents         — recent incident list from the Ronin DB
  incident          — detail view for a single incident
  logs              — recent service logs (journalctl fallback to file)
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

_RONIN_ROOT     = Path("/home/admin/ronin")
_RONIN_DB       = _RONIN_ROOT / "db" / "ronin_history.db"
_RONIN_BASELINE = _RONIN_ROOT / "security" / "ronin_baseline.json"
_RONIN_CLI      = Path("/usr/local/bin/ronin")
_RONIN_LOG      = _RONIN_ROOT / "logs" / "api.log"
_RONIN_LOG_ALT  = _RONIN_ROOT / "ronin.log"
_AGENTS_YAML    = Path(__file__).resolve().parents[2] / "data" / "config" / "agents.yaml"


def _file_sha256(path: Path) -> str:
    """SHA256 hex digest of a file, or empty string if unreadable."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def _posture_verdict(
    svc_ok: bool,
    open_high: int,
    open_medium: int,
    last_trust_level: str | None,
) -> tuple[str, str]:
    """
    GOTHAM posture ladder:
      RED      — Ronin service offline or high-severity open incidents
      ELEVATED — medium-severity open incidents
      WATCH    — last scan was below TRUSTED level
      CLEAR    — service up, no open incidents, last scan trusted
    """
    if not svc_ok:
        return "RED", "Ronin monitor offline"
    if open_high > 0:
        return "RED", f"{open_high} high-severity incident{'s' if open_high > 1 else ''} open"
    if open_medium > 0:
        return "ELEVATED", f"{open_medium} medium-severity incident{'s' if open_medium > 1 else ''} open"
    level = (last_trust_level or "").upper()
    if level and level not in ("HIGH", "TRUSTED"):
        return "WATCH", f"last scan trust level: {level}"
    return "CLEAR", "operations stable"


def _svc_status(name: str) -> str:
    try:
        r = subprocess.run(
            ["systemctl", "is-active", name],
            capture_output=True, text=True, timeout=3,
        )
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _db() -> sqlite3.Connection | None:
    if not _RONIN_DB.exists():
        return None
    try:
        conn = sqlite3.connect(str(_RONIN_DB))
        conn.row_factory = sqlite3.Row
        return conn
    except Exception:
        return None


def _parse_attrs(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except Exception:
        return {}


def _load_agent_paths() -> dict[str, str]:
    """Load {agent_name: path} from agents.yaml. Returns {} on any error."""
    if not _AGENTS_YAML.exists():
        return {}
    try:
        import yaml
        with open(_AGENTS_YAML) as f:
            data = yaml.safe_load(f)
        agents = data.get("agents", {}) if isinstance(data, dict) else {}
        return {
            name: str(cfg["path"])
            for name, cfg in agents.items()
            if isinstance(cfg, dict) and cfg.get("path")
        }
    except Exception:
        return {}


def _resolve_scan_target(raw: str, agents: dict[str, str]) -> tuple[str, str | None]:
    """Resolve agent alias or raw path. Returns (resolved_path, alias_name|None)."""
    if raw in agents:
        return os.path.expanduser(agents[raw]), raw
    return os.path.expanduser(raw), None


# ── ronin status ─────────────────────────────────────────────────────────────

def _ronin_db_posture(conn: sqlite3.Connection) -> dict:
    """Pull all posture facts from the Ronin DB in a single pass."""
    out: dict = {}
    c = conn.cursor()

    # Incident counts by severity + status
    try:
        c.execute("""
            SELECT severity, status, COUNT(*) as n
            FROM incidents
            GROUP BY severity, status
        """)
        for row in c.fetchall():
            sev = (row["severity"] or "unknown").lower()
            st  = (row["status"]   or "unknown").lower()
            out[f"inc_{sev}_{st}"] = row["n"]
        c.execute("SELECT COUNT(*) FROM incidents")
        out["inc_total"] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM events")
        out["ev_total"] = c.fetchone()[0]
    except Exception:
        pass

    # Last scan from scan_history
    try:
        c.execute("""
            SELECT timestamp, filepath, action, trust_score, trust_level
            FROM scan_history
            ORDER BY timestamp DESC LIMIT 1
        """)
        row = c.fetchone()
        if row:
            out["last_scan_ts"]         = row["timestamp"]
            out["last_scan_path"]       = row["filepath"]
            out["last_scan_action"]     = row["action"]
            out["last_scan_score"]      = row["trust_score"]
            out["last_scan_level"]      = row["trust_level"]
        c.execute("SELECT COUNT(*) FROM scan_history")
        out["scan_total"] = c.fetchone()[0]
    except Exception:
        pass

    # Most recent incident detail
    try:
        c.execute("""
            SELECT id, severity, status, title, created_at
            FROM incidents
            ORDER BY created_at DESC LIMIT 1
        """)
        row = c.fetchone()
        if row:
            out["latest_inc_id"]   = row["id"]
            out["latest_inc_sev"]  = (row["severity"] or "").upper()
            out["latest_inc_st"]   = row["status"]
            out["latest_inc_ts"]   = (row["created_at"] or "")[:19]
            out["latest_inc_title"]= row["title"]
    except Exception:
        pass

    return out


def cmd_ronin_status() -> None:
    """Posture dashboard: runtime paths, services, scan history, incidents, verdict."""
    from .db import db_hash, DB_PATH

    bar = "=" * 56
    print(f"\n{bar}")
    print("  RONIN STATUS  //  Personal Integrity & Monitoring")
    print(f"{bar}\n")

    # ── Runtime paths ────────────────────────────────────────────────────────
    root_ok = _RONIN_ROOT.exists()
    cli_ok  = _RONIN_CLI.exists()
    db_ok   = _RONIN_DB.exists()
    base_ok = _RONIN_BASELINE.exists()

    print("  Runtime paths")
    print(f"    {'✓' if root_ok else '✗'} Root      : {_RONIN_ROOT}")
    print(f"    {'✓' if cli_ok  else '✗'} CLI       : {_RONIN_CLI}")
    print(f"    {'✓' if db_ok   else '✗'} DB        : {_RONIN_DB}")
    print(f"    {'✓' if base_ok else '✗'} Baseline  : {_RONIN_BASELINE}")

    base_entries  = 0
    base_hash_str = "—"
    if base_ok:
        try:
            with open(_RONIN_BASELINE) as f:
                data = json.load(f)
            base_entries = len(data)
        except Exception as e:
            base_entries = -1
            print(f"    ! Baseline read error: {e}")
        bh = _file_sha256(_RONIN_BASELINE)
        if bh:
            base_hash_str = f"{bh[:16]}…{bh[-8:]}"
    print(f"    Baseline entries  : {base_entries if base_entries >= 0 else '?'}")
    print(f"    Baseline SHA256   : {base_hash_str}")

    # ── Alfred DB fingerprint ────────────────────────────────────────────────
    alfred_digest = db_hash()
    if alfred_digest:
        print(f"\n  Alfred DB")
    print(f"    {'✓' if alfred_digest else '✗'} {DB_PATH}")
    if alfred_digest:
        print(f"    SHA256  : {alfred_digest[:16]}…{alfred_digest[-8:]}")

    # ── Services ─────────────────────────────────────────────────────────────
    print("\n  Services")
    svc_ok = False
    for svc, label, port in [
        ("ronin.service",     "monitor", "5002"),
        ("ronin-web.service", "web",     "5003"),
    ]:
        st   = _svc_status(svc)
        icon = "✓" if st == "active" else ("✗" if st == "inactive" else "?")
        if svc == "ronin.service":
            svc_ok = st == "active"
        print(f"    {icon} {svc:<26} [{label:7}]  port={port}  {st}")

    # ── DB facts ─────────────────────────────────────────────────────────────
    posture: dict = {}
    if db_ok:
        conn = _db()
        if conn:
            try:
                posture = _ronin_db_posture(conn)
            except Exception:
                pass
            finally:
                conn.close()

    open_high   = posture.get("inc_high_open",   0) or 0
    open_medium = posture.get("inc_medium_open", 0) or 0
    open_total  = sum(
        v for k, v in posture.items()
        if k.startswith("inc_") and "_open" in k
    )
    resolved    = sum(
        v for k, v in posture.items()
        if k.startswith("inc_") and ("_resolved" in k or "_closed" in k)
    )

    print("\n  Incidents")
    print(f"    Total      : {posture.get('inc_total', '?')}")
    print(f"    Open high  : {open_high}")
    print(f"    Open med   : {open_medium}")
    print(f"    Open total : {open_total}")
    if resolved:
        print(f"    Resolved   : {resolved}")
    if posture.get("latest_inc_id"):
        ts    = posture.get("latest_inc_ts", "")
        sev   = posture.get("latest_inc_sev", "")
        title = posture.get("latest_inc_title", "")
        print(f"    Latest     : {ts}  [{sev}]  {title}")

    print("\n  Scan activity")
    print(f"    Total scans  : {posture.get('scan_total', '?')}")
    print(f"    DB events    : {posture.get('ev_total', '?')}")
    if posture.get("last_scan_ts"):
        ts     = (posture.get("last_scan_ts") or "")[:19]
        path   = posture.get("last_scan_path", "")
        action = posture.get("last_scan_action", "")
        score  = posture.get("last_scan_score", "")
        level  = posture.get("last_scan_level", "")
        print(f"    Last scan    : {ts}")
        print(f"    File         : {path}")
        print(f"    Result       : {action}  trust={score}  [{level}]")

    # ── Posture verdict ───────────────────────────────────────────────────────
    last_level = posture.get("last_scan_level")
    state, reason = _posture_verdict(svc_ok, open_high, open_medium, last_level)

    print(f"\n  {'—' * 52}")
    print(f"  POSTURE: {state} — {reason}")
    print(f"  {'—' * 52}\n")


# ── ronin approve ─────────────────────────────────────────────────────────────

def cmd_ronin_approve(target: str) -> None:
    """Approve a path in the Ronin baseline."""
    if not _RONIN_CLI.exists():
        print(f"Error: Ronin CLI not found at {_RONIN_CLI}", file=sys.stderr)
        sys.exit(1)
    agents = _load_agent_paths()
    resolved, alias = _resolve_scan_target(target, agents)
    if alias:
        print(f"\n  [ronin approve] {alias} → {resolved}\n")
    else:
        print(f"\n  [ronin approve] target: {resolved}\n")
    try:
        result = subprocess.run([str(_RONIN_CLI), "approve", resolved], timeout=60)
        sys.exit(result.returncode)
    except FileNotFoundError:
        print(f"Error: Ronin CLI not executable: {_RONIN_CLI}", file=sys.stderr)
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print("Error: approve timed out after 60s.", file=sys.stderr)
        sys.exit(1)


# ── ronin lockdown / safe-mode / resume ──────────────────────────────────────

def _run_ronin_control(subcommand: str, label: str, timeout: int = 30) -> None:
    """Invoke a Ronin control command (lockdown, safe-mode, resume)."""
    if not _RONIN_CLI.exists():
        print(f"Error: Ronin CLI not found at {_RONIN_CLI}", file=sys.stderr)
        sys.exit(1)
    print(f"\n  [ronin {label}]\n")
    try:
        result = subprocess.run([str(_RONIN_CLI), subcommand], timeout=timeout)
        sys.exit(result.returncode)
    except FileNotFoundError:
        print(f"Error: Ronin CLI not executable: {_RONIN_CLI}", file=sys.stderr)
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print(f"Error: {label} timed out after {timeout}s.", file=sys.stderr)
        sys.exit(1)


def cmd_ronin_lockdown() -> None:
    _run_ronin_control("lockdown", "lockdown")


def cmd_ronin_safe_mode() -> None:
    _run_ronin_control("safe-mode", "safe-mode")


def cmd_ronin_resume() -> None:
    _run_ronin_control("resume", "resume")


# ── ronin rebuild-baseline ───────────────────────────────────────────────────

def cmd_ronin_rebuild_baseline() -> None:
    """Rebuild the Ronin integrity baseline."""
    _run_ronin_control("rebuild-baseline", "rebuild-baseline", timeout=120)


# ── ronin scan ────────────────────────────────────────────────────────────────

def _scan_all_agents(agents: dict[str, str]) -> None:
    if not agents:
        print(
            "  Error: no agents configured"
            " (agents.yaml missing, empty, or pyyaml not installed)",
            file=sys.stderr,
        )
        sys.exit(1)

    # Deduplicate: first name seen wins for each resolved path
    seen: dict[str, str] = {}  # resolved_path → agent_name
    for name, raw_path in agents.items():
        resolved = os.path.expanduser(raw_path)
        if resolved not in seen:
            seen[resolved] = name

    targets = [(name, path) for path, name in seen.items()]
    total   = len(targets)

    print(f"\n=== Ronin Scan — All Agents ({total} target{'s' if total != 1 else ''}) ===\n")
    for name, path in targets:
        marker = "✓" if os.path.exists(path) else "✗"
        print(f"  {marker} {name:<10}  {path}")
    print()

    ok:      list[str]             = []
    flagged: list[tuple[str, int]] = []  # (name, exit_code)
    skipped: list[tuple[str, str]] = []  # (name, reason)

    for i, (name, path) in enumerate(targets, 1):
        sep = "─" * 60
        print(sep)
        print(f"  [{i}/{total}] {name} → {path}")
        print(sep)

        if not os.path.exists(path):
            print(f"  ✗ Skipped: path not found\n")
            skipped.append((name, "path not found"))
            continue

        try:
            result = subprocess.run([str(_RONIN_CLI), "scan", path], timeout=120)
            if result.returncode == 0:
                ok.append(name)
            else:
                flagged.append((name, result.returncode))
        except subprocess.TimeoutExpired:
            print(f"\n  ✗ Timed out after 120s.")
            skipped.append((name, "timed out"))
        except FileNotFoundError:
            print(f"\n  ✗ Ronin CLI not executable: {_RONIN_CLI}")
            skipped.append((name, "CLI error"))
            break  # No point continuing if CLI itself is gone

    print("\n" + "═" * 60)
    print("=== Scan Summary ===\n")
    if ok:
        print(f"  ✓ {len(ok):2} clean    :  {', '.join(ok)}")
    if flagged:
        flagged_strs = ", ".join(f"{n} (exit {c})" for n, c in flagged)
        print(f"  ⚠ {len(flagged):2} flagged  :  {flagged_strs}")
    if skipped:
        for name, reason in skipped:
            print(f"  ✗     skipped  :  {name} — {reason}")
    print()

    sys.exit(1 if (flagged or skipped) else 0)


def cmd_ronin_scan(target: str | None = None, all_agents: bool = False) -> None:
    if not _RONIN_CLI.exists():
        print(f"Error: Ronin CLI not found at {_RONIN_CLI}", file=sys.stderr)
        sys.exit(1)

    if all_agents:
        agents = _load_agent_paths()
        _scan_all_agents(agents)
        return

    if not target:
        print(
            "Error: specify a path, agent name (e.g. alfred, maya), or use --all-agents",
            file=sys.stderr,
        )
        sys.exit(1)

    agents = _load_agent_paths()
    resolved, alias = _resolve_scan_target(target, agents)

    if not os.path.exists(resolved):
        if alias:
            print(f"Error: path not found for agent '{alias}': {resolved}", file=sys.stderr)
        else:
            print(f"Error: path not found: {resolved}", file=sys.stderr)
        sys.exit(1)

    if alias:
        print(f"\n  [ronin scan] {alias} → {resolved}\n")
    else:
        print(f"\n  [ronin scan] target: {resolved}\n")

    try:
        result = subprocess.run([str(_RONIN_CLI), "scan", resolved], timeout=120)
        sys.exit(result.returncode)
    except FileNotFoundError:
        print(f"Error: Ronin CLI not executable: {_RONIN_CLI}", file=sys.stderr)
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print("Error: scan timed out after 120s.", file=sys.stderr)
        sys.exit(1)


# ── ronin timeline ────────────────────────────────────────────────────────────

def cmd_ronin_timeline(agent_id: int, limit: int = 20) -> None:
    conn = _db()
    if not conn:
        print(f"Error: Ronin DB not found at {_RONIN_DB}", file=sys.stderr)
        sys.exit(1)
    try:
        c = conn.cursor()
        c.execute("""
            SELECT e.id, e.type, e.severity, e.occurred_at,
                   e.attributes, ie.incident_id
            FROM events e
            LEFT JOIN incident_events ie ON e.id = ie.event_id
            WHERE e.agent_id = ?
            ORDER BY e.occurred_at DESC, e.id DESC
            LIMIT ?
        """, (agent_id, limit))
        rows = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

    if not rows:
        print(f"  No events for agent {agent_id}.")
        return

    print(f"\n=== Ronin Timeline — agent {agent_id} (latest {len(rows)}) ===\n")
    for ev in rows:
        attrs   = _parse_attrs(ev.get("attributes"))
        ts      = (ev.get("occurred_at") or "")[:19]
        sev     = (ev.get("severity") or "").upper()
        etype   = ev.get("type", "")
        inc     = ev.get("incident_id") or ""
        path    = attrs.get("file_path", "")
        action  = attrs.get("policy_action", "")
        score   = attrs.get("trust_score")
        tscore  = f" trust={score}" if score is not None else ""
        inc_str = f"  incident={inc}" if inc else ""
        print(f"  {ts}  [{sev:6}]  {etype}  {path}{tscore}  {action}{inc_str}")
    print()


# ── ronin incidents ───────────────────────────────────────────────────────────

def cmd_ronin_incidents(limit: int = 20) -> None:
    conn = _db()
    if not conn:
        print(f"Error: Ronin DB not found at {_RONIN_DB}", file=sys.stderr)
        sys.exit(1)
    try:
        c = conn.cursor()
        # Summary counts
        c.execute("""
            SELECT severity, status, COUNT(*) as n
            FROM incidents GROUP BY severity, status
        """)
        breakdown: dict[str, int] = {}
        for row in c.fetchall():
            sev = (row["severity"] or "unknown").upper()
            st  = (row["status"]   or "unknown").lower()
            breakdown[f"{sev}/{st}"] = row["n"]

        c.execute("""
            SELECT id, status, severity, title, category,
                   mode_at_creation, created_at, agent_id
            FROM incidents
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))
        rows = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

    if not rows:
        print("  No incidents recorded.")
        return

    print(f"\n=== Ronin Incidents (latest {len(rows)}) ===\n")

    # Breakdown header
    if breakdown:
        parts = [f"{k}:{v}" for k, v in sorted(breakdown.items())]
        print(f"  Breakdown  : {',  '.join(parts)}")
        open_total = sum(v for k, v in breakdown.items() if k.endswith("/open"))
        if open_total:
            print(f"  Open total : {open_total}")
        print()

    for inc in rows:
        inc_id  = inc.get("id", "")
        status  = inc.get("status", "")
        sev     = (inc.get("severity") or "").upper()
        mode    = (inc.get("mode_at_creation") or "normal").lower()
        title   = inc.get("title", "")
        created = (inc.get("created_at") or "")[:19]
        marker  = " ⚠" if sev == "HIGH" else ""
        print(f"  {inc_id}  [{status}/{sev}{marker}]  mode={mode}  {created}")
        if title:
            print(f"    {title}")
    print()


# ── ronin incident ───────────────────────────────────────────────────────

def cmd_ronin_incident_show(incident_id: str) -> None:
    conn = _db()
    if not conn:
        print(f"Error: Ronin DB not found at {_RONIN_DB}", file=sys.stderr)
        sys.exit(1)
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,))
        row = c.fetchone()
        if not row:
            c.execute(
                "SELECT * FROM incidents WHERE id LIKE ? ORDER BY created_at DESC LIMIT 1",
                (f"%{incident_id}%",),
            )
            row = c.fetchone()
        if not row:
            print(f"Error: Incident not found: {incident_id!r}", file=sys.stderr)
            conn.close()
            sys.exit(1)
        inc = dict(row)
        c.execute("""
            SELECT e.*
            FROM events e
            JOIN incident_events ie ON e.id = ie.event_id
            WHERE ie.incident_id = ?
            ORDER BY e.occurred_at ASC
        """, (inc["id"],))
        events = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

    print(f"\n=== Ronin Incident: {inc['id']} ===\n")
    print(f"  Status   : {inc.get('status')}")
    print(f"  Severity : {(inc.get('severity') or '').upper()}")
    print(f"  Title    : {inc.get('title')}")
    print(f"  Category : {inc.get('category')}")
    print(f"  Agent    : {inc.get('agent_id')}")
    print(f"  Mode     : {inc.get('mode_at_creation')}")
    print(f"  Created  : {(inc.get('created_at') or '')[:19]}")
    print(f"  Updated  : {(inc.get('updated_at') or '')[:19]}")

    if events:
        print(f"\n  Events ({len(events)}):")
        for ev in events:
            attrs  = _parse_attrs(ev.get("attributes"))
            ts     = (ev.get("occurred_at") or "")[:19]
            sev    = (ev.get("severity") or "").upper()
            etype  = ev.get("type", "")
            path   = attrs.get("file_path", "")
            action = attrs.get("policy_action", "")
            score  = attrs.get("trust_score")
            tscore = f" trust={score}" if score is not None else ""
            print(f"    {ts}  [{sev:6}]  {etype}  {path}{tscore}  {action}")
    else:
        print("\n  No linked events.")
    print()


# ── ronin logs ────────────────────────────────────────────────────────────────

def cmd_ronin_logs(lines: int = 50) -> None:
    fetched = False
    for svc in ("ronin.service", "ronin-web.service"):
        try:
            r = subprocess.run(
                ["journalctl", "-u", svc, "-n", str(lines),
                 "--no-pager", "--output=short"],
                capture_output=True, text=True, timeout=10,
            )
            if r.returncode == 0 and r.stdout.strip():
                print(f"\n=== Logs: {svc} (last {lines}) ===\n")
                print(r.stdout)
                fetched = True
        except Exception:
            pass

    if not fetched:
        for log_path in (_RONIN_LOG, _RONIN_LOG_ALT):
            if log_path.exists():
                print(f"\n=== {log_path} (last {lines} lines) ===\n")
                try:
                    r = subprocess.run(
                        ["tail", "-n", str(lines), str(log_path)],
                        capture_output=True, text=True, timeout=5,
                    )
                    print(r.stdout or "  (empty)")
                except Exception as e:
                    print(f"  Error reading log: {e}")
                return
        print("  journalctl unavailable and no fallback log found.")
