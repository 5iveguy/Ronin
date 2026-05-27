"""
youtube/commands.py — Alfred command handlers for YouTube operations.
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

_REPO_ROOT     = Path(__file__).resolve().parents[3]
_PUBLISHED_LOG = _REPO_ROOT / "data" / "published" / "videos.json"


def _load_log() -> dict:
    if _PUBLISHED_LOG.exists():
        try:
            return json.loads(_PUBLISHED_LOG.read_text())
        except Exception:
            return {"videos": []}
    return {"videos": []}


def _save_log(data: dict) -> None:
    _PUBLISHED_LOG.parent.mkdir(parents=True, exist_ok=True)
    _PUBLISHED_LOG.write_text(json.dumps(data, indent=2))


def cmd_youtube_upload(args) -> None:
    from .client import upload_video

    file_path      = Path(args.file).expanduser().resolve()
    thumbnail_path = Path(args.thumbnail).expanduser() if args.thumbnail else None
    tags           = [t.strip() for t in args.tags.split(",")] if args.tags else []

    print(f"\n=== YouTube Upload ===\n")

    result = upload_video(
        file_path=file_path,
        title=args.title,
        description=args.description or "",
        tags=tags,
        privacy=args.privacy,
        thumbnail_path=thumbnail_path,
    )

    print(f"\n  youtube_id    : {result['youtube_id']}")
    print(f"  youtube_url   : {result['youtube_url']}")
    print(f"  embed_url     : {result['embed_url']}")
    print(f"  thumbnail_url : {result['thumbnail_url']}")

    log = _load_log()
    log["videos"].append({
        "youtube_id":    result["youtube_id"],
        "youtube_url":   result["youtube_url"],
        "embed_url":     result["embed_url"],
        "thumbnail_url": result["thumbnail_url"],
        "title":         args.title,
        "client":        getattr(args, "client", None),
        "notion_id":     getattr(args, "notion_id", None),
        "uploaded_at":   datetime.datetime.utcnow().isoformat() + "Z",
    })
    _save_log(log)
    print(f"\n  Logged to : {_PUBLISHED_LOG}")

    notion_id = getattr(args, "notion_id", None)
    if notion_id:
        _write_notion(notion_id, result["youtube_url"])

    print()


def _write_notion(notion_id: str, youtube_url: str) -> None:
    try:
        from alfred.notion.client import NotionClient
        from alfred.notion.service import content_update
    except ImportError:
        print("  Notion: skipped (notion module unavailable)", file=sys.stderr)
        return
    try:
        client = NotionClient(verbose=False)
        content_update(
            client=client,
            identifier=notion_id,
            updates={"source_link": youtube_url},
        )
        print(f"  Notion  : source_link updated → {youtube_url}")
    except Exception as exc:
        print(f"  Notion  : failed — {exc}", file=sys.stderr)
