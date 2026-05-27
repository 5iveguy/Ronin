"""
maya_ops.py — Alfred integration for Maya lead-engine operations.
Reads/writes Maya's JSON directly. Wraps Maya CLI via subprocess for maya-run.
Authoritative leads file: data/leads.json (has 'called' field).
storage/data/leads.json is a separate raw-scraper file with a different schema.

NOTE: Maya's native load_business() normalises business.json to {industry, city, limit}
only. The state and zip fields added by Alfred are preserved between Alfred reads/writes
but will be stripped if Maya's own CLI runs load_business() internally (e.g. during
maya-run). This is expected behaviour — state/zip are Alfred targeting hints, not Maya
scraper parameters.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

_MAYA_ROOT     = Path("/home/admin/agents/maya_agent1.0")
_CONFIG_FILE   = _MAYA_ROOT / "config" / "business.json"
_LEADS_FILE    = _MAYA_ROOT / "data" / "leads.json"
_STORAGE_LEADS = _MAYA_ROOT / "storage" / "data" / "leads.json"
_TODAY_CALLS   = _MAYA_ROOT / "storage" / "data" / "today_calls.json"
_MAYA_CLI      = _MAYA_ROOT / "cli.py"
_VENV_PYTHON   = _MAYA_ROOT / "venv" / "bin" / "python3"

_VALID_KEYS: frozenset[str] = frozenset({"industry", "state", "city", "zip", "limit"})
_DEFAULT_CONFIG: dict[str, Any] = {"industry": "plumber", "city": "Los Angeles", "limit": 25}

_ZIP_RE = re.compile(r"^\d{5}(-\d{4})?$")


# ── helpers ───────────────────────────────────────────────────────────────────

def _load_config() -> dict[str, Any]:
    if not _CONFIG_FILE.exists():
        return dict(_DEFAULT_CONFIG)
    try:
        with open(_CONFIG_FILE) as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading {_CONFIG_FILE}: {e}", file=sys.stderr)
        sys.exit(1)


def _save_config(data: dict[str, Any]) -> None:
    try:
        _CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error writing {_CONFIG_FILE}: {e}", file=sys.stderr)
        sys.exit(1)


def _load_leads() -> list[dict]:
    if not _LEADS_FILE.exists():
        return []
    try:
        with open(_LEADS_FILE) as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception as e:
        print(f"Error reading {_LEADS_FILE}: {e}", file=sys.stderr)
        return []


def _save_leads(leads: list[dict]) -> None:
    try:
        _LEADS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_LEADS_FILE, "w") as f:
            json.dump(leads, f, indent=2)
    except Exception as e:
        print(f"Error writing {_LEADS_FILE}: {e}", file=sys.stderr)
        sys.exit(1)


def _lead_score(lead: dict) -> float:
    score = 0.0
    if lead.get("website"):
        score += 5
    score += float(lead.get("rating") or 0) * 2
    score += min(float(lead.get("reviews") or 0) / 10, 10.0)
    return score


def _python_bin() -> str:
    return str(_VENV_PYTHON) if _VENV_PYTHON.exists() else "python3"


def _json_summary(path: Path) -> str:
    if not path.exists():
        return "not found"
    try:
        with open(path) as f:
            data = json.load(f)
        size = path.stat().st_size
        if isinstance(data, list):
            return f"{len(data)} entries  ({size:,} bytes)"
        if isinstance(data, dict):
            return f"{len(data)} keys  ({size:,} bytes)"
        return f"({size:,} bytes)"
    except Exception as e:
        return f"error: {e}"


def _cfg_val(cfg: dict, key: str) -> str:
    v = cfg.get(key)
    return str(v) if v is not None else "—"


# ── maya-target ───────────────────────────────────────────────────────────────

def cmd_maya_target() -> None:
    cfg = _load_config()
    print("\n=== Maya Lead Target ===\n")
    print(f"  {'Industry':<8} : {_cfg_val(cfg, 'industry')}")
    print(f"  {'State':<8} : {_cfg_val(cfg, 'state')}")
    print(f"  {'City':<8} : {_cfg_val(cfg, 'city')}")
    print(f"  {'ZIP':<8} : {_cfg_val(cfg, 'zip')}")
    print(f"  {'Limit':<8} : {_cfg_val(cfg, 'limit')}")
    print(f"\n  Config   : {_CONFIG_FILE}")
    print()


# ── maya-set ──────────────────────────────────────────────────────────────────

def cmd_maya_set(key: str, value: str) -> None:
    if key not in _VALID_KEYS:
        valid = ", ".join(sorted(_VALID_KEYS))
        print(f"Error: Unknown key '{key}'. Valid: {valid}", file=sys.stderr)
        sys.exit(1)

    cfg = _load_config()

    if key == "limit":
        try:
            parsed: Any = int(value)
        except ValueError:
            print(f"Error: 'limit' must be an integer, got: {value!r}", file=sys.stderr)
            sys.exit(1)
    elif key == "zip":
        stripped = value.strip()
        if not _ZIP_RE.match(stripped):
            print(
                f"Error: 'zip' must be 5 digits (90210) or ZIP+4 (90210-1234), got: {value!r}",
                file=sys.stderr,
            )
            sys.exit(1)
        parsed = stripped
    else:
        parsed = value.strip()
        if not parsed:
            print(f"Error: value for '{key}' cannot be empty.", file=sys.stderr)
            sys.exit(1)

    old = cfg.get(key)
    cfg[key] = parsed
    _save_config(cfg)
    old_str = repr(old) if old is not None else "—"
    print(f"\n  ✓ maya.{key}: {old_str} → {parsed!r}")
    print(f"  Config: {_CONFIG_FILE}\n")


# ── maya-run ──────────────────────────────────────────────────────────────────

def cmd_maya_run() -> None:
    if not _MAYA_CLI.exists():
        print(f"Error: Maya CLI not found at {_MAYA_CLI}", file=sys.stderr)
        sys.exit(1)
    cfg = _load_config()
    print(f"\n  [maya-run] Triggering lead scraper...")
    print(f"  Industry : {_cfg_val(cfg, 'industry')}")
    if cfg.get("state"):
        print(f"  State    : {cfg['state']}")
    print(f"  City     : {_cfg_val(cfg, 'city')}")
    if cfg.get("zip"):
        print(f"  ZIP      : {cfg['zip']}")
    print(f"  Limit    : {_cfg_val(cfg, 'limit')}")
    print(f"\n  Note: Maya's config cleaner will strip state/zip from business.json")
    print(f"        during this run. Re-set with alfred maya-set after if needed.\n")
    try:
        result = subprocess.run(
            [_python_bin(), "cli.py", "run"],
            cwd=str(_MAYA_ROOT),
            timeout=300,
        )
        sys.exit(result.returncode)
    except FileNotFoundError as e:
        print(f"Error: Could not start Maya: {e}", file=sys.stderr)
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print("Error: maya-run timed out after 300s.", file=sys.stderr)
        sys.exit(1)


# ── maya-calls ────────────────────────────────────────────────────────────────

def cmd_maya_calls(
    open_only: bool = False,
    website_only: bool = False,
    top: bool = False,
    by_reviews: bool = False,
) -> None:
    leads = _load_leads()
    if not leads:
        print("\n  No leads. Run: alfred maya-run\n")
        return

    indexed: list[tuple[int, dict]] = list(enumerate(leads, 1))

    if open_only:
        indexed = [(i, l) for i, l in indexed if not l.get("called")]
    if website_only:
        indexed = [(i, l) for i, l in indexed if l.get("website")]
    if by_reviews:
        indexed = sorted(indexed, key=lambda x: int(x[1].get("reviews") or 0), reverse=True)
    if top:
        indexed = sorted(indexed, key=lambda x: _lead_score(x[1]), reverse=True)[:10]

    if not indexed:
        print("\n  No leads match the current filter.\n")
        return

    filters = []
    if open_only:    filters.append("open")
    if website_only: filters.append("website")
    if top:          filters.append("top-10")
    if by_reviews:   filters.append("by-reviews")
    filter_str = f"  filters: {', '.join(filters)}" if filters else ""
    uncalled = sum(1 for l in leads if not l.get("called"))

    print(f"\n=== Maya Call List ({len(indexed)} shown / {len(leads)} total{filter_str}) ===\n")
    print(f"  {'IDX':>4}  {'Name':<28}  {'Phone':<16}  {'City':<14}  {'Rtg':>4}  {'Rev':>5}  {'Web':>3}  {'Called'}")
    print(f"  {'─'*4}  {'─'*28}  {'─'*16}  {'─'*14}  {'─'*4}  {'─'*5}  {'─'*3}  {'─'*6}")

    for idx, lead in indexed:
        name    = (lead.get("name") or "(no name)")[:28]
        phone   = (lead.get("phone") or "—")[:16]
        city    = (lead.get("city") or "—")[:14]
        rating  = f"{float(lead.get('rating') or 0):.1f}"
        reviews = lead.get("reviews") or 0
        web     = "✓" if lead.get("website") else "—"
        called  = "✓" if lead.get("called") else "—"
        print(f"  {idx:>4}  {name:<28}  {phone:<16}  {city:<14}  {rating:>4}  {reviews:>5}  {web:>3}  {called}")

    print(f"\n  Uncalled: {uncalled} / {len(leads)}  — use IDX with: alfred maya-called <IDX>\n")


# ── maya-called ───────────────────────────────────────────────────────────────

def cmd_maya_called(n: int) -> None:
    leads = _load_leads()
    if not leads:
        print("  No leads data found.", file=sys.stderr)
        sys.exit(1)
    if n < 1 or n > len(leads):
        print(f"Error: Index {n} out of range (1–{len(leads)}).", file=sys.stderr)
        sys.exit(1)

    lead = leads[n - 1]
    name = lead.get("name") or "(no name)"
    if lead.get("called"):
        print(f"\n  Note: lead #{n} ({name}) is already marked called.\n")
    else:
        lead["called"] = True
        _save_leads(leads)
        print(f"\n  ✓ Lead #{n} ({name}) marked as called.\n")


# ── maya-rotate ───────────────────────────────────────────────────────────────

def cmd_maya_rotate() -> None:
    """
    Re-sort leads: uncalled by priority score desc first, called leads last.
    Refreshes call order without deleting anything.
    """
    leads = _load_leads()
    if not leads:
        print("  No leads to rotate.\n")
        return

    uncalled = sorted(
        [l for l in leads if not l.get("called")],
        key=_lead_score, reverse=True,
    )
    called = [l for l in leads if l.get("called")]
    rotated = uncalled + called
    _save_leads(rotated)

    top_name = rotated[0].get("name") if rotated else "(none)"
    print(f"\n  ✓ Rotated: {len(uncalled)} uncalled leads re-sorted by score, {len(called)} called at end.")
    print(f"  Top lead : {top_name}\n")


# ── maya-db ───────────────────────────────────────────────────────────────────

def cmd_maya_db() -> None:
    print("\n=== Maya Storage Overview ===\n")
    for label, path in [
        ("Config",        _CONFIG_FILE),
        ("Rich leads",    _LEADS_FILE),
        ("Storage leads", _STORAGE_LEADS),
        ("Today calls",   _TODAY_CALLS),
    ]:
        summary = _json_summary(path)
        print(f"  {label:<16} : {path}")
        print(f"  {'':16}   {summary}")
        print()

    leads = _load_leads()
    if leads:
        called   = sum(1 for l in leads if l.get("called"))
        uncalled = len(leads) - called
        print(f"  Rich leads: {uncalled} uncalled, {called} called\n")


# ── maya-clean ────────────────────────────────────────────────────────────────

def cmd_maya_clean() -> None:
    """
    Safe cleanup of data/leads.json only:
    - removes entries with no name (None or empty)
    - removes duplicate phone numbers (keeps first occurrence)
    Does not touch storage/data/leads.json.
    """
    leads = _load_leads()
    if not leads:
        print("  No leads to clean.\n")
        return

    seen_phones: set[str] = set()
    cleaned: list[dict] = []
    removed_nameless = 0
    removed_dupes = 0

    for lead in leads:
        name  = (lead.get("name") or "").strip()
        phone = (lead.get("phone") or "").strip()

        if not name:
            removed_nameless += 1
            continue
        if phone and phone in seen_phones:
            removed_dupes += 1
            continue
        if phone:
            seen_phones.add(phone)
        cleaned.append(lead)

    _save_leads(cleaned)
    print(f"\n=== Maya Clean ===\n")
    print(f"  Before   : {len(leads)}")
    print(f"  Removed  : {removed_nameless} nameless, {removed_dupes} duplicate phone(s)")
    print(f"  After    : {len(cleaned)}\n")


# ── maya-reset-day ────────────────────────────────────────────────────────────

def cmd_maya_reset_day() -> None:
    """Reset all 'called' flags to False. No leads are deleted."""
    leads = _load_leads()
    if not leads:
        print("  No leads to reset.\n")
        return
    count = sum(1 for l in leads if l.get("called"))
    for lead in leads:
        lead["called"] = False
    _save_leads(leads)
    print(f"\n  ✓ Reset {count} call flag(s) — {len(leads)} leads ready for a new session.\n")


# ── maya-analyze ──────────────────────────────────────────────────────────────

def cmd_maya_analyze() -> None:
    leads = _load_leads()
    if not leads:
        print("\n  No leads data. Run: alfred maya-run\n")
        return

    total    = len(leads)
    called   = sum(1 for l in leads if l.get("called"))
    uncalled = total - called
    with_web = sum(1 for l in leads if l.get("website"))

    ratings  = [float(l.get("rating") or 0) for l in leads]
    reviews  = [int(l.get("reviews") or 0) for l in leads]

    avg_rating  = sum(ratings) / total
    avg_reviews = sum(reviews) / total

    tier_high = sum(1 for r in ratings if r >= 4.0)
    tier_mid  = sum(1 for r in ratings if 3.0 <= r < 4.0)
    tier_low  = sum(1 for r in ratings if r < 3.0)

    high_pri = sorted(
        [l for l in leads if not l.get("called") and _lead_score(l) >= 8.0],
        key=_lead_score, reverse=True,
    )

    dates = sorted({l.get("last_seen") for l in leads if l.get("last_seen")}, reverse=True)
    freshness = dates[0] if dates else "unknown"

    cities: dict[str, int] = {}
    for l in leads:
        city = l.get("city") or "unknown"
        cities[city] = cities.get(city, 0) + 1

    print(f"\n=== Maya Lead Analysis ===\n")
    print(f"  Total leads       : {total}")
    print(f"  Uncalled          : {uncalled}  ({100*uncalled//total if total else 0}%)")
    print(f"  Called            : {called}")
    print(f"  With website      : {with_web}  ({100*with_web//total if total else 0}%)")
    print(f"\n  Avg rating        : {avg_rating:.2f}")
    print(f"  Rating ≥4.0       : {tier_high}")
    print(f"  Rating 3.0–3.9    : {tier_mid}")
    print(f"  Rating <3.0       : {tier_low}")
    print(f"\n  Avg reviews       : {avg_reviews:.0f}")
    print(f"  Total reviews     : {sum(reviews):,}")
    print(f"\n  Last seen (fresh) : {freshness}")

    if len(cities) > 1:
        city_str = ", ".join(f"{c}={n}" for c, n in sorted(cities.items(), key=lambda x: -x[1]))
        print(f"  Cities            : {city_str}")
    else:
        print(f"  City              : {list(cities.keys())[0] if cities else 'unknown'}")

    print(f"\n  High-priority uncalled (score ≥8.0): {len(high_pri)}")
    for lead in high_pri[:5]:
        print(f"    score={_lead_score(lead):.1f}  {lead.get('name') or '(no name)'}")
    print()
