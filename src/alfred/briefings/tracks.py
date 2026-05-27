"""
briefings/tracks.py — Briefing track configuration and state management.

Config : data/config/briefing.yaml       — enabled/disabled flags, caps, model
State  : data/config/briefing_state.json — per-track progress and done-today markers

Track groups
------------
LLM-backed  : lesson, practice, food_for_thought, scripture, watch_later,
               book_of_month, civics, world_affairs, market, command_lesson, quiz
Reading     : bible, apocrypha, dead_sea   (progression tracked in state)
Rotation    : command_lesson               (topic index tracked in state)
Book        : book_of_month               (monthly selection tracked in state)
State-only  : plex
"""

from __future__ import annotations

import json
import sys
from copy import deepcopy
from datetime import date
from typing import Any

try:
    import yaml as _yaml
    _YAML = True
except ImportError:
    _YAML = False

from .config import CONFIG_DIR

BRIEFING_CONFIG_FILE = CONFIG_DIR / "briefing.yaml"
BRIEFING_STATE_FILE  = CONFIG_DIR / "briefing_state.json"

PLAN_DAYS   = 365   # shared with bible_plan.py
TOPIC_COUNT = 12    # shared with lessons.py

TRACK_ORDER: list[str] = [
    "lesson", "practice", "food_for_thought", "bible", "scripture",
    "watch_later", "book_of_month", "civics", "world_affairs", "market",
    "command_lesson", "quiz",
    "apocrypha", "dead_sea", "plex",
]

LLM_TRACKS: frozenset[str] = frozenset([
    "lesson", "practice", "food_for_thought", "scripture",
    "watch_later", "book_of_month", "civics", "world_affairs", "market",
    "command_lesson", "quiz",
])

READING_TRACKS: frozenset[str] = frozenset(["bible", "apocrypha", "dead_sea"])

DEFAULT_CONFIG: dict[str, Any] = {
    "model": "claude-sonnet-4-6",
    "context_items": 15,
    "caps": {
        "lesson_paragraphs": 4,
    },
    "tracks": {
        "lesson":           {"enabled": True},
        "practice":         {"enabled": True},
        "food_for_thought": {"enabled": True},
        "bible":            {"enabled": True},
        "scripture":        {"enabled": True},
        "watch_later":      {"enabled": True, "cap": 2},
        "book_of_month":    {"enabled": True},
        "civics":           {"enabled": True},
        "world_affairs":    {"enabled": True},
        "market":           {"enabled": True},
        "command_lesson":   {"enabled": True},
        "quiz":             {"enabled": True},
        "apocrypha":        {"enabled": False},
        "dead_sea":         {"enabled": False},
        "plex":             {"enabled": False},
    },
}

DEFAULT_STATE: dict[str, Any] = {
    "bible":          {"day": 0, "last_advanced_date": None, "done_today_date": None},
    "apocrypha":      {"day": 0, "last_advanced_date": None, "done_today_date": None},
    "dead_sea":       {"day": 0, "last_advanced_date": None, "done_today_date": None},
    "plex":           {"done_today_date": None},
    "command_lesson": {"topic_index": -1, "last_advanced_date": None, "done_today_date": None},
    "book_of_month":  {
        "title": None, "author": None, "month": None,
        "reason": None, "notes": None, "set_date": None,
    },
}

_DEFAULT_CONFIG_YAML = """\
# Alfred Briefing Config
# ----------------------
# Use `alfred briefing-track-enable/disable <track>` to toggle sections.
# Use `alfred briefing-config-update` to change model or paragraph cap.
# Use `alfred briefing-book-set "Title" "Author"` to set the book of the month.
# Changes take effect on the next `alfred briefing-render`.

# Claude model for daily synthesis
model: claude-sonnet-4-6

# Number of ranked signals to send to Claude as context
context_items: 15

caps:
  lesson_paragraphs: 4   # 2–6

tracks:
  # Core synthesis sections (LLM-generated)
  lesson:           {enabled: true}
  practice:         {enabled: true}
  food_for_thought: {enabled: true}
  bible:            {enabled: true}
  scripture:        {enabled: true}
  watch_later:      {enabled: true, cap: 2}
  book_of_month:    {enabled: true}
  civics:           {enabled: true}
  world_affairs:    {enabled: true}
  market:           {enabled: true}
  command_lesson:   {enabled: true}
  quiz:             {enabled: true}

  # Future tracks — off for now
  apocrypha: {enabled: false}   # Apocrypha / Dead Sea reading
  dead_sea:  {enabled: false}
  plex:      {enabled: false}   # Plex / shows / media track
"""


# ── Internal helpers ──────────────────────────────────────────────────────────

def _merge(data: dict, defaults: dict) -> dict:
    """Overlay data onto defaults: existing keys win, missing keys filled in."""
    result = deepcopy(defaults)
    for k, v in data.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = _merge(v, result[k])
        else:
            result[k] = v
    return result


# ── Config ────────────────────────────────────────────────────────────────────

def load_config() -> dict[str, Any]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not BRIEFING_CONFIG_FILE.exists():
        BRIEFING_CONFIG_FILE.write_text(_DEFAULT_CONFIG_YAML)
    if not _YAML:
        print("Warning: pyyaml not installed — using built-in defaults.", file=sys.stderr)
        return deepcopy(DEFAULT_CONFIG)
    with open(BRIEFING_CONFIG_FILE) as f:
        raw = _yaml.safe_load(f) or {}
    return _merge(raw, DEFAULT_CONFIG)


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not _YAML:
        print("Warning: pyyaml not installed — config not saved.", file=sys.stderr)
        return
    with open(BRIEFING_CONFIG_FILE, "w") as f:
        _yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)


def is_enabled(track: str, cfg: dict[str, Any] | None = None) -> bool:
    if cfg is None:
        cfg = load_config()
    return bool(cfg.get("tracks", {}).get(track, {}).get("enabled", False))


def get_cap(track: str, key: str, default: Any = None, cfg: dict[str, Any] | None = None) -> Any:
    if cfg is None:
        cfg = load_config()
    return cfg.get("tracks", {}).get(track, {}).get(key, default)


def enable(track: str) -> None:
    if track not in TRACK_ORDER:
        print(f"  Unknown track '{track}'.")
        print(f"  Valid: {', '.join(TRACK_ORDER)}")
        return
    cfg = load_config()
    cfg.setdefault("tracks", {}).setdefault(track, {})["enabled"] = True
    save_config(cfg)
    print(f"  Track '{track}' enabled.")


def disable(track: str) -> None:
    if track not in TRACK_ORDER:
        print(f"  Unknown track '{track}'.")
        print(f"  Valid: {', '.join(TRACK_ORDER)}")
        return
    cfg = load_config()
    cfg.setdefault("tracks", {}).setdefault(track, {})["enabled"] = False
    save_config(cfg)
    print(f"  Track '{track}' disabled.")


# ── State ─────────────────────────────────────────────────────────────────────

def load_state() -> dict[str, Any]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not BRIEFING_STATE_FILE.exists():
        return deepcopy(DEFAULT_STATE)
    try:
        raw = json.loads(BRIEFING_STATE_FILE.read_text())
        return _merge(raw, DEFAULT_STATE)
    except Exception:
        return deepcopy(DEFAULT_STATE)


def save_state(state: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    BRIEFING_STATE_FILE.write_text(json.dumps(state, indent=2))


def is_done_today(track: str, state: dict[str, Any] | None = None) -> bool:
    if state is None:
        state = load_state()
    return state.get(track, {}).get("done_today_date") == date.today().isoformat()


def mark_done(track: str) -> None:
    """Mark a track as done for today."""
    if track not in TRACK_ORDER:
        print(f"  Unknown track '{track}'.")
        print(f"  Valid: {', '.join(TRACK_ORDER)}")
        return
    if track == "book_of_month":
        print("  'book_of_month' is set monthly, not marked done.")
        print("  Use: alfred briefing-book-set \"Title\" \"Author\"")
        return
    state = load_state()
    state.setdefault(track, {})["done_today_date"] = date.today().isoformat()
    save_state(state)
    print(f"  Track '{track}' marked done for today.")
    if track in READING_TRACKS:
        day = state.get(track, {}).get("day", 0)
        print(f"  Reading advances to day {(day % PLAN_DAYS) + 1} on tomorrow's briefing.")


# ── Book of the month ─────────────────────────────────────────────────────────

def get_book_of_month(month: str) -> dict[str, Any] | None:
    """Return stored book for the given YYYY-MM month, or None if not set."""
    state = load_state()
    bom   = state.get("book_of_month", {})
    if bom.get("month") == month and bom.get("title"):
        return bom
    return None


def set_book_of_month(
    title: str,
    author: str,
    month: str,
    reason: str = "",
    notes: str = "",
) -> None:
    """Persist the book of the month for the given YYYY-MM month."""
    state = load_state()
    state["book_of_month"] = {
        "title":    title,
        "author":   author,
        "month":    month,
        "reason":   reason,
        "notes":    notes,
        "set_date": date.today().isoformat(),
    }
    save_state(state)


def show_book_of_month() -> None:
    state         = load_state()
    bom           = state.get("book_of_month", {})
    current_month = date.today().strftime("%Y-%m")
    print("=== Book of the Month ===")
    if bom.get("month") == current_month and bom.get("title"):
        print(f"  Title    : {bom['title']}")
        print(f"  Author   : {bom.get('author') or '—'}")
        if bom.get("reason"):
            print(f"  Why      : {bom['reason']}")
        if bom.get("notes"):
            print(f"  Notes    : {bom['notes']}")
        print(f"  Month    : {bom['month']}")
        print(f"  Set on   : {bom.get('set_date') or '—'}")
    else:
        print(f"  No book set for {current_month}.")
        print("  Set one with: alfred briefing-book-set \"Title\" \"Author\"")
        if bom.get("title"):
            prev = f"{bom['title']} — {bom.get('month', '?')}"
            print(f"  Last book : {prev}")


# ── Display ───────────────────────────────────────────────────────────────────

def show_config() -> None:
    cfg  = load_config()
    caps = cfg.get("caps", {})
    print("=== Briefing Config ===")
    print(f"  Model         : {cfg.get('model', 'claude-sonnet-4-6')}")
    print(f"  Context items : {cfg.get('context_items', 15)}")
    print(f"  Lesson cap    : {caps.get('lesson_paragraphs', 4)} paragraphs")
    print(f"  Watch cap     : {get_cap('watch_later', 'cap', 2, cfg)} links")
    print()
    show_tracks(cfg=cfg)
    print()
    print(f"  Config : {BRIEFING_CONFIG_FILE}")
    print(f"  State  : {BRIEFING_STATE_FILE}")


def show_tracks(cfg: dict[str, Any] | None = None) -> None:
    if cfg is None:
        cfg = load_config()
    state = load_state()
    today = date.today().isoformat()

    print("=== Briefing Tracks ===")
    print(f"  {'Track':<20} {'Status':<8} {'Done':<6} Progress")
    print(f"  {'-'*20} {'-'*8} {'-'*6} {'-'*28}")
    for track in TRACK_ORDER:
        tcfg   = cfg.get("tracks", {}).get(track, {})
        ts     = state.get(track, {})
        on_off = "ON " if tcfg.get("enabled", False) else "off"
        done   = "yes" if ts.get("done_today_date") == today else "—"

        if track in READING_TRACKS:
            day  = ts.get("day", 0)
            prog = f"day {day}/{PLAN_DAYS}" if day > 0 else "not started"
        elif track == "command_lesson":
            ti   = ts.get("topic_index", -1)
            prog = f"topic {ti + 1}/{TOPIC_COUNT}" if ti >= 0 else "not started"
        elif track == "quiz":
            prog = "(follows command_lesson)"
        elif track == "book_of_month":
            bom   = state.get("book_of_month", {})
            title = bom.get("title")
            month = bom.get("month")
            if title and month:
                short = (title[:18] + "…") if len(title) > 19 else title
                prog  = f"{short} ({month})"
            else:
                prog = "not set"
        else:
            prog = "—"

        print(f"  {track:<20} {on_off:<8} {done:<6} {prog}")


def update_config_interactive() -> None:
    cfg  = load_config()
    caps = cfg.setdefault("caps", {})
    print("=== Update Briefing Config ===")
    print("  Press Enter to keep the current value.\n")

    cur = cfg.get("model", "claude-sonnet-4-6")
    val = input(f"  Model [{cur}]: ").strip()
    if val:
        cfg["model"] = val

    cur = cfg.get("context_items", 15)
    val = input(f"  Context items (signals sent to Claude) [{cur}]: ").strip()
    if val.isdigit():
        cfg["context_items"] = max(1, min(int(val), 30))

    cur = caps.get("lesson_paragraphs", 4)
    val = input(f"  Lesson paragraph cap (2–6) [{cur}]: ").strip()
    if val.isdigit():
        caps["lesson_paragraphs"] = max(2, min(int(val), 6))

    save_config(cfg)
    print()
    print("  Saved.")
    print(f"  Model         : {cfg['model']}")
    print(f"  Context items : {cfg['context_items']}")
    print(f"  Lesson cap    : {caps['lesson_paragraphs']}")
