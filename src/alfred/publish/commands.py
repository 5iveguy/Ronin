"""
publish/commands.py — Full publish pipeline: YouTube → website record → build → Notion.
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]


def cmd_video_publish_all(args) -> None:
    from alfred.youtube.client import upload_video
    from alfred.websites.registry import require_project
    from alfred.websites.store import upsert_video, list_videos
    from alfred.websites.builder import build_project

    file_path      = Path(args.file).expanduser().resolve()
    slug           = args.project
    project        = require_project(slug)
    thumbnail_path = Path(args.thumbnail).expanduser() if getattr(args, "thumbnail", None) else None
    tags           = [t.strip() for t in args.tags.split(",")] if getattr(args, "tags", None) else []

    print(f"\n=== Full Publish Pipeline ===\n")
    print(f"  File    : {file_path}")
    print(f"  Project : {slug}  ({project['title']})")
    print()

    # ── Step 1: Upload to YouTube ─────────────────────────────────────────────
    print("  [1/4] Uploading to YouTube...")
    result = upload_video(
        file_path=file_path,
        title=args.title,
        description=getattr(args, "description", "") or "",
        tags=tags,
        privacy=getattr(args, "privacy", "private"),
        thumbnail_path=thumbnail_path,
    )
    print(f"  ✓ youtube_id  : {result['youtube_id']}")
    print(f"  ✓ youtube_url : {result['youtube_url']}")

    # ── Step 2: Append to global upload log ───────────────────────────────────
    log_path = _REPO_ROOT / "data" / "published" / "videos.json"
    try:
        log = json.loads(log_path.read_text()) if log_path.exists() else {"videos": []}
    except Exception:
        log = {"videos": []}
    log["videos"].append({
        **result,
        "title":       args.title,
        "uploaded_at": datetime.datetime.utcnow().isoformat() + "Z",
    })
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(log, indent=2))

    # ── Step 3: Write website record + rebuild ────────────────────────────────
    print(f"\n  [2/4] Publishing to website project '{slug}'...")
    upsert_video(slug, {
        "title":         args.title,
        "youtube_id":    result["youtube_id"],
        "youtube_url":   result["youtube_url"],
        "embed_url":     result["embed_url"],
        "thumbnail_url": result["thumbnail_url"],
        "description":   getattr(args, "description", "") or "",
    })

    print(f"  [3/4] Building website...")
    public_dir = build_project(slug, project["title"], list_videos(slug))
    print(f"  ✓ Built : {public_dir}")

    # ── Step 4: Notion write-back ─────────────────────────────────────────────
    notion_id     = getattr(args, "notion_id", None)
    notion_status = "skipped (no --notion-id)"
    if notion_id:
        print(f"\n  [4/4] Updating Notion record: {notion_id}")
        try:
            from alfred.notion.client import NotionClient
            from alfred.notion.service import content_update
            content_update(
                client=NotionClient(verbose=False),
                identifier=notion_id,
                updates={"source_link": result["youtube_url"]},
            )
            notion_status = f"✓ source_link → {result['youtube_url']}"
        except Exception as exc:
            notion_status = f"failed — {exc}"
            print(f"  Notion: {notion_status}", file=sys.stderr)
    else:
        print(f"\n  [4/4] Notion: skipped (no --notion-id)")

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n{'─' * 52}")
    print(f"=== Publish Summary ===\n")
    print(f"  YouTube URL  : {result['youtube_url']}")
    print(f"  Embed URL    : {result['embed_url']}")
    print(f"  Project slug : {slug}")
    print(f"  Output path  : {public_dir}")
    print(f"  Preview      : alfred website-preview {slug}")
    print(f"  Notion       : {notion_status}")
    print()
