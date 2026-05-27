"""briefings/commands.py — CLI handlers: args → service. No I/O or business logic."""

from __future__ import annotations
from typing import Any
from .service import (
    run_fetch, run_rank, run_render, run_send, run_full_pipeline,
    show_briefing_config, update_briefing_config, show_briefing_tracks,
    briefing_track_done, briefing_track_enable, briefing_track_disable,
    briefing_book_set, briefing_book_show,
)


# ── Pipeline ──────────────────────────────────────────────────────────────────

def cmd_briefing_fetch(args: Any)  -> None: run_fetch(verbose=getattr(args, "verbose", False))
def cmd_briefing_rank(args: Any)   -> None: run_rank(verbose=getattr(args, "verbose", False), top_n=getattr(args, "top_n", 30))
def cmd_briefing_render(args: Any) -> None: run_render(verbose=getattr(args, "verbose", False))
def cmd_briefing_send(args: Any)   -> None: run_send(verbose=getattr(args, "verbose", False))
def cmd_briefing_run(args: Any)    -> None: run_full_pipeline(verbose=getattr(args, "verbose", False), send=getattr(args, "send", False))


# ── Config and tracks ─────────────────────────────────────────────────────────

def cmd_briefing_config_show(args: Any)   -> None: show_briefing_config()
def cmd_briefing_config_update(args: Any) -> None: update_briefing_config()
def cmd_briefing_track_show(args: Any)    -> None: show_briefing_tracks()
def cmd_briefing_track_done(args: Any)    -> None: briefing_track_done(args.track)
def cmd_briefing_track_enable(args: Any)  -> None: briefing_track_enable(args.track)
def cmd_briefing_track_disable(args: Any) -> None: briefing_track_disable(args.track)


# ── Book of the month ─────────────────────────────────────────────────────────

def cmd_briefing_book_set(args: Any)  -> None: briefing_book_set(args.title, args.author)
def cmd_briefing_book_show(args: Any) -> None: briefing_book_show()
