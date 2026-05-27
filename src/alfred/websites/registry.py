"""
websites/registry.py — Website project registry backed by data/websites/registry.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT     = Path(__file__).resolve().parents[3]
_REGISTRY_PATH = _REPO_ROOT / "data" / "websites" / "registry.json"

OWNER_TYPES = ("internal", "client", "brand", "test")
STATUSES    = ("draft", "active", "archived")
SITE_KINDS  = ("business", "landing", "content", "store")


def _load() -> dict[str, Any]:
    if _REGISTRY_PATH.exists():
        try:
            return json.loads(_REGISTRY_PATH.read_text())
        except Exception as exc:
            print(f"Error: registry.json is malformed: {exc}", file=sys.stderr)
            sys.exit(1)
    return {"projects": {}}


def _save(data: dict[str, Any]) -> None:
    _REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    _REGISTRY_PATH.write_text(json.dumps(data, indent=2))


def list_projects() -> dict[str, Any]:
    return _load().get("projects", {})


def get_project(slug: str) -> dict[str, Any] | None:
    return list_projects().get(slug)


def require_project(slug: str) -> dict[str, Any]:
    project = get_project(slug)
    if not project:
        known = ", ".join(list_projects().keys()) or "(none — run: alfred website-init <slug>)"
        print(f"Error: project '{slug}' not found in registry.\nKnown: {known}", file=sys.stderr)
        sys.exit(1)
    return project


def register_project(
    slug: str,
    title: str,
    *,
    label: str | None = None,
    owner_type: str = "internal",
    pinned: bool = False,
    status: str = "draft",
    site_kind: str = "content",
) -> dict[str, Any]:
    data = _load()
    root = _REPO_ROOT / "artifacts" / "websites" / slug
    project = {
        "slug":          slug,
        "title":         title,
        "label":         label or title,
        "owner_type":    owner_type,
        "pinned":        pinned,
        "status":        status,
        "site_kind":     site_kind,
        "output_path":   str(root / "public"),
        "video_count":   0,
        "last_build_at": None,
        # root artifacts dir — used internally for subdir creation
        "output_dir":    str(root),
    }
    data["projects"][slug] = project
    _save(data)
    return project


def update_project_meta(
    slug: str,
    *,
    video_count: int | None = None,
    last_build_at: str | None = None,
) -> None:
    """Write video_count and last_build_at back to the registry after a build."""
    data = _load()
    p = data["projects"].get(slug)
    if not p:
        return
    if video_count is not None:
        p["video_count"] = video_count
    if last_build_at is not None:
        p["last_build_at"] = last_build_at
    _save(data)


def project_output_dir(slug: str) -> Path:
    return _REPO_ROOT / "artifacts" / "websites" / slug
