"""
websites/store.py — Per-project video record store.

Each project has its own JSON file at data/websites/projects/<slug>.json.
Upsert matches on youtube_id when present; otherwise inserts.
"""
from __future__ import annotations

import datetime
import json
import sys
import uuid
from pathlib import Path
from typing import Any

_REPO_ROOT    = Path(__file__).resolve().parents[3]
_PROJECTS_DIR = _REPO_ROOT / "data" / "websites" / "projects"


def _project_path(slug: str) -> Path:
    return _PROJECTS_DIR / f"{slug}.json"


def _load(slug: str) -> dict[str, Any]:
    path = _project_path(slug)
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception as exc:
            print(f"Error: {path} is malformed: {exc}", file=sys.stderr)
            sys.exit(1)
    return {"slug": slug, "videos": []}


def _save(slug: str, data: dict[str, Any]) -> None:
    _PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    _project_path(slug).write_text(json.dumps(data, indent=2))


def list_videos(slug: str) -> list[dict[str, Any]]:
    return _load(slug).get("videos", [])


def upsert_video(slug: str, record: dict[str, Any]) -> dict[str, Any]:
    """Insert or update a video record. Matches on youtube_id if present."""
    data       = _load(slug)
    videos     = data["videos"]
    now        = datetime.datetime.utcnow().isoformat() + "Z"
    youtube_id = record.get("youtube_id")

    if youtube_id:
        for i, v in enumerate(videos):
            if v.get("youtube_id") == youtube_id:
                videos[i] = {**v, **record, "updated_at": now}
                _save(slug, data)
                return videos[i]

    new_record = {"id": str(uuid.uuid4()), "created_at": now, "updated_at": now, **record}
    videos.append(new_record)
    _save(slug, data)
    return new_record
