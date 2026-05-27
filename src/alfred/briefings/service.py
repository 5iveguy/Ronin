"""
briefings/service.py — Briefing pipeline orchestration and management.

Pipeline: fetch → rank → render → (optional) send
Each step saves to file before continuing. Steps are independently re-runnable.

HERMES INTEGRATION
------------------
Hermes calls: alfred briefing-run >> logs/hermes/daily.log 2>&1
Alfred writes to data/. Hermes reads nothing directly.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from .config   import ensure_daily_dir, sources_json, ranked_json, briefing_md
from .sources  import load_all_sources
from .fetcher  import fetch_all
from .ranker   import rank_items
from .renderer import render_briefing
from .telegram import send_briefing


# ── Pipeline ──────────────────────────────────────────────────────────────────

def run_fetch(verbose: bool = False, run_date: date | None = None) -> list[dict[str, Any]]:
    ensure_daily_dir(run_date)
    print("=== Briefing: Fetch ===")
    sources = load_all_sources()
    print(f"  Sources loaded : {len(sources)}")
    if not sources:
        print("  No sources configured.")
        print("  Edit: data/sources/youtube_channels.yaml")
        print("  Edit: data/sources/web_sources.yaml")
    items = fetch_all(sources, verbose=verbose)
    print(f"  Items fetched  : {len(items)}")
    out = sources_json(run_date)
    out.write_text(json.dumps(items, indent=2, default=str))
    print(f"  Saved          : {out}")
    return items


def run_rank(verbose: bool = False, run_date: date | None = None, top_n: int = 30) -> list[dict[str, Any]]:
    src = sources_json(run_date)
    if not src.exists():
        print(f"Error: {src} not found.\nRun `alfred briefing-fetch` first.", file=sys.stderr)
        sys.exit(1)
    print("=== Briefing: Rank ===")
    items  = json.loads(src.read_text())
    print(f"  Items to rank  : {len(items)}")
    ranked = rank_items(items, top_n=top_n)
    print(f"  Items selected : {len(ranked)}")
    out = ranked_json(run_date)
    out.write_text(json.dumps(ranked, indent=2, default=str))
    print(f"  Saved          : {out}")
    return ranked


def run_render(verbose: bool = False, run_date: date | None = None) -> Path:
    src = ranked_json(run_date)
    if not src.exists():
        print(f"Error: {src} not found.\nRun `alfred briefing-rank` first.", file=sys.stderr)
        sys.exit(1)
    print("=== Briefing: Render ===")
    ranked = json.loads(src.read_text())
    md     = render_briefing(ranked, run_date=run_date)
    out    = briefing_md(run_date)
    out.write_text(md)
    print(f"  Saved          : {out}\n")
    print(md)
    return out


def run_send(verbose: bool = False, run_date: date | None = None) -> bool:
    src = briefing_md(run_date)
    if not src.exists():
        print(f"Error: {src} not found.\nRun `alfred briefing-render` first.", file=sys.stderr)
        sys.exit(1)
    print("=== Briefing: Send ===")
    ok = send_briefing(src.read_text(), verbose=verbose)
    print("  ✓ Sent to Telegram" if ok else "  ✗ Telegram send failed (see above)")
    return ok


def run_full_pipeline(
    verbose: bool = False,
    run_date: date | None = None,
    send: bool = False,
) -> None:
    """Full pipeline: fetch → rank → render → (optional) send."""
    run_fetch(verbose=verbose, run_date=run_date)
    print()
    run_rank(verbose=verbose, run_date=run_date)
    print()
    run_render(verbose=verbose, run_date=run_date)
    if send:
        print()
        run_send(verbose=verbose, run_date=run_date)
    else:
        print("\n  (Skipping send. Use --send or `alfred briefing-send` to deliver.)")


# ── Track and config management ───────────────────────────────────────────────

def show_briefing_config() -> None:
    from .tracks import show_config
    show_config()


def update_briefing_config() -> None:
    from .tracks import update_config_interactive
    update_config_interactive()


def show_briefing_tracks() -> None:
    from .tracks import show_tracks
    show_tracks()


def briefing_track_done(track: str) -> None:
    from .tracks import mark_done
    mark_done(track)


def briefing_track_enable(track: str) -> None:
    from .tracks import enable
    enable(track)


def briefing_track_disable(track: str) -> None:
    from .tracks import disable
    disable(track)


# ── Book of the month ─────────────────────────────────────────────────────────

def briefing_book_set(title: str, author: str) -> None:
    from .tracks import set_book_of_month
    month = date.today().strftime("%Y-%m")
    set_book_of_month(title=title, author=author, month=month)
    print(f"  Book of the Month set for {month}:")
    print(f"  \"{title}\" by {author}")
    print("  It will appear in tomorrow's briefing (or re-render today's).")


def briefing_book_show() -> None:
    from .tracks import show_book_of_month
    show_book_of_month()
