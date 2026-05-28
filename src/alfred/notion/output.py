"""notion/output.py — Terminal display for Notion content records."""

from __future__ import annotations
import json, webbrowser
from typing import Any
from .schema import read_all, read_property


def _v(value: Any) -> str:
    if value is None: return "—"
    if isinstance(value, list): return ", ".join(str(v) for v in value) if value else "—"
    return str(value)


def print_record(page: dict, label: str = "Content Record") -> None:
    data = read_all(page); url = page_url(page)
    print(f"\n=== {label} [{page['id']}] ===")
    print(f"  Title    : {_v(data.get('title'))}")
    print(f"  Status   : {_v(data.get('status'))}")
    print(f"  Idea     : {_v(data.get('idea_name'))}")
    print(f"  Type     : {_v(data.get('content_type'))}")
    print(f"  Series   : {_v(data.get('series_format'))}")
    print(f"  Priority : {_v(data.get('priority'))}")
    print(f"  Slug     : {_v(data.get('slug'))}")
    if data.get("target_audience"):
        print(f"  Audience : {_v(data.get('target_audience'))}")
    if data.get("duration_target"):
        print(f"  Duration : {_v(data.get('duration_target'))}")
    print(f"\n  Notion   : {url}")


def print_record_list(pages: list[dict]) -> None:
    if not pages: print("  (no records found)"); return
    fmt = "  {:<4}  {:<30}  {:<20}  {:<14}  {:<10}  {}"
    print(); print(fmt.format("#", "Title", "Status", "Series", "Priority", "Slug"))
    print(fmt.format("─"*4, "─"*30, "─"*20, "─"*14, "─"*10, "─"*22))
    for i, page in enumerate(pages, 1):
        print(fmt.format(i,
            _v(read_property(page, "title"))[:28],
            _v(read_property(page, "status"))[:18],
            _v(read_property(page, "series_format"))[:12],
            _v(read_property(page, "priority"))[:8],
            _v(read_property(page, "slug"))[:20]))
    print(f"\n  {len(pages)} record(s)\n")


def print_dry_run_fields(action: str, payload: dict) -> None:
    print(f"\n[dry-run] Action  : {action}")
    print(f"[dry-run] Payload :\n{json.dumps(payload, indent=2)}")
    print("[dry-run] Nothing was written to Notion.")


def page_url(page: dict) -> str:
    return f"https://www.notion.so/{page['id'].replace('-', '')}"


def open_url(url: str) -> None:
    print(f"  Opening: {url}"); webbrowser.open(url)
