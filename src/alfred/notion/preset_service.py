"""
notion/preset_service.py — Preset-aware content row creation backed by hermes.yaml.

Entry point: create_from_preset(...)
Config path: data/config/hermes.yaml → content block
Schema path: notion/schema.py        → field → Notion property mapping
"""

from __future__ import annotations

import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any


# ── Config loading ────────────────────────────────────────────────────────────

def _config_dir() -> Path:
    # preset_service.py → notion/ → alfred/ → src/ → repo root
    return Path(__file__).resolve().parents[3] / "data" / "config"


def load_content_config() -> dict[str, Any]:
    """
    Load data/config/hermes.yaml and return the 'content' block.
    Fails clearly if pyyaml is missing, the file is absent, or the block is missing.
    """
    try:
        import yaml
    except ImportError:
        print(
            "Error: pyyaml is not installed. Run: pip install pyyaml",
            file=sys.stderr,
        )
        sys.exit(1)

    config_path = _config_dir() / "hermes.yaml"
    if not config_path.exists():
        print(
            f"Error: hermes.yaml not found at {config_path}.\n"
            "  Create data/config/hermes.yaml with a 'content:' block.",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        with config_path.open() as fh:
            raw = yaml.safe_load(fh) or {}
    except Exception as exc:
        print(f"Error: Could not parse hermes.yaml: {exc}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(raw, dict):
        print(
            "Error: hermes.yaml is not a valid YAML mapping.\n"
            "  Expected a top-level 'content:' key.",
            file=sys.stderr,
        )
        sys.exit(1)

    content = raw.get("content")
    if not content:
        print(
            "Error: hermes.yaml is missing the 'content:' block.\n"
            "  Add a 'content:' section with 'presets:' and 'defaults:'.",
            file=sys.stderr,
        )
        sys.exit(1)

    return content


def resolve_preset(preset: str) -> dict[str, Any]:
    """
    Merge content.defaults with content.presets[preset].
    Preset values override defaults. Adds _database, _initial_status, _ready_status.
    Exits with a clear error if the preset is unknown.
    """
    cfg      = load_content_config()
    defaults = dict(cfg.get("defaults") or {})
    presets  = cfg.get("presets") or {}

    if preset not in presets:
        valid = ", ".join(sorted(presets.keys())) or "(none configured)"
        print(
            f"Error: Unknown preset '{preset}'.\n"
            f"  Valid presets: {valid}",
            file=sys.stderr,
        )
        sys.exit(1)

    merged: dict[str, Any] = {**defaults, **presets[preset]}
    merged["_database"]       = cfg.get("notion_database", "content_pipeline")
    merged["_initial_status"] = cfg.get("initial_status", "Idea")
    merged["_ready_status"]   = cfg.get("ready_status", "Ready for Revision")
    return merged


# ── Helpers ───────────────────────────────────────────────────────────────────

def _auto_slug(text: str) -> str:
    """Lowercase slug: non-alphanumeric → dash, compressed, trimmed, max 80 chars."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")[:80]


# ── Main entry point ──────────────────────────────────────────────────────────

def create_from_preset(
    *,
    preset: str,
    title: str | None,
    series: str | None,
    priority: str | None,
    platforms: list[str],
    slug: str | None,
    teams: list[str],
    players: list[str],
    source_link: str | None,
    notes: str | None,
    dry_run: bool = False,
    verbose: bool = False,
    open_page: bool = False,
) -> None:
    from .service import create_content_page
    from .output import page_url, open_url

    cfg = resolve_preset(preset)

    # 1. Title
    final_title = title or "Untitled Idea"

    # 2. Slug
    final_slug = slug or _auto_slug(final_title)

    # 3. Series / Format
    final_series = series or cfg.get("default_series_format")

    # 4. Priority
    final_priority = priority or cfg.get("default_priority", "Medium")

    # 5. Content type: preset defaults + CLI platforms, deduplicated, joined to string
    _ct_list: list[str] = list(cfg.get("default_content_type") or [])
    _ct_seen: set[str] = set(_ct_list)
    for p in platforms:
        if p not in _ct_seen:
            _ct_list.append(p)
            _ct_seen.add(p)
    content_type: str | None = ", ".join(_ct_list) if _ct_list else None

    # 6. Pillar / Theme: joined to string
    _pt_list: list[str] = list(cfg.get("default_pillar_theme") or [])
    pillar_theme: str | None = ", ".join(_pt_list) if _pt_list else None

    # 7. Deadline
    deadline_days: int = int(cfg.get("deadline_days", 3))
    deadline = (date.today() + timedelta(days=deadline_days)).isoformat()

    # 8. Client and initial status
    client_name  = cfg.get("client", "internal")
    final_status = cfg["_initial_status"]

    # 9. Target audience (from preset config, written if Notion column exists)
    target_audience: str | None = cfg.get("target_audience") or None

    # 10. Duration target (from preset config — e.g. "8-12 min" or "30s")
    duration_target: str | None = None
    dtm = cfg.get("duration_target_min")
    if dtm is not None:
        if isinstance(dtm, str):
            duration_target = dtm
        elif isinstance(dtm, (int, float)):
            duration_target = f"{dtm} min" if dtm >= 1 else f"{int(dtm * 60)}s"

    optional_fields: list[str] = list(cfg.get("optional_fields") or [])

    payload: dict[str, Any] = {
        "title":         final_title,
        "slug":          final_slug,
        "status":        final_status,
        "client":        client_name,
        "series_format": final_series,
        "content_type":  content_type,
        "priority":      final_priority,
        "pillar_theme":  pillar_theme,
        "notes":         notes,
        "deadline":      deadline,
        "source_link":   source_link,
    }

    # 11. Optional contextual fields driven by the preset's optional_fields list
    if "Team(s)" in optional_fields and teams:
        payload["teams"] = ", ".join(teams)
    if "Player(s)" in optional_fields and players:
        payload["players"] = ", ".join(players)
    if "Platform(s)" in optional_fields and platforms:
        payload["platforms"] = ", ".join(platforms)

    # 12. Production pipeline fields — only written if the preset config provides values
    # AND the corresponding Notion columns exist (confirmed via alfred notion-doctor).
    # Add "Preset", "Target Audience", "Duration Target" columns in Notion to enable.
    if target_audience:
        payload["target_audience"] = target_audience
    if duration_target:
        payload["duration_target"] = duration_target

    # Strip None / empty so build_properties receives only real values
    payload = {k: v for k, v in payload.items() if v is not None and v != "" and v != []}

    if verbose:
        print(f"\n  Preset     : {preset}")
        print(f"  Database   : {cfg['_database']}")
        for k, v in payload.items():
            print(f"  {k:<16}: {v}")

    result = create_content_page(
        payload=payload,
        dry_run=dry_run,
        verbose=verbose,
        open_page=open_page,
    )

    if dry_run:
        fields = (result or {}).get("_dry_run_fields", payload)
        print(f"\n  [dry-run] Payload for '{cfg['_database']}':")
        for k, v in fields.items():
            print(f"    {k:<16}: {v}")
        return

    if result:
        url = page_url(result)
        print(f"\n  ✓ Created in {cfg['_database']}: {url}")
        print(f"  ID         : {result['id']}")
        if open_page:
            open_url(url)
