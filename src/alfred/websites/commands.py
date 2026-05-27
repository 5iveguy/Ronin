"""
websites/commands.py — Alfred command handlers for website operations.
"""
from __future__ import annotations

import sys
from pathlib import Path

from .registry import (
    get_project, require_project, register_project,
    list_projects, project_output_dir,
    OWNER_TYPES,
)
from .store import list_videos, upsert_video, _PROJECTS_DIR
from .builder import build_project, ensure_templates


def _fmt_path(path: str) -> str:
    home = str(Path.home())
    return ("~" + path[len(home):]) if path.startswith(home) else path


def cmd_website_init(args) -> None:
    slug       = args.slug
    title      = getattr(args, "title",      None) or slug.replace("-", " ").title()
    label      = getattr(args, "label",      None) or title
    owner_type = getattr(args, "owner_type", None) or "internal"
    pinned     = getattr(args, "pinned",     False)
    status     = getattr(args, "status",     None) or "draft"
    site_kind  = getattr(args, "site_kind",  None) or "content"

    print(f"\n=== Website Init: {slug} ===\n")

    existing = get_project(slug)
    if existing:
        print(f"  Project '{slug}' already registered.")
        print(f"  Title      : {existing['title']}")
        print(f"  Label      : {existing.get('label', existing['title'])}")
        print(f"  Owner type : {existing.get('owner_type', 'internal')}")
        print(f"  Status     : {existing.get('status', 'draft')}")
        print(f"  Kind       : {existing.get('site_kind', 'content')}")
        print(f"  Output     : {_fmt_path(existing.get('output_path') or existing.get('output_dir', ''))}")
        print()
        return

    project    = register_project(
        slug, title,
        label=label, owner_type=owner_type,
        pinned=pinned, status=status, site_kind=site_kind,
    )
    output_dir = project_output_dir(slug)
    (output_dir / "public").mkdir(parents=True, exist_ok=True)
    (output_dir / "logs").mkdir(parents=True, exist_ok=True)
    _PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_templates()

    print(f"  ✓ Registered : {slug}")
    print(f"  ✓ Title      : {title}")
    print(f"  ✓ Label      : {label}")
    print(f"  ✓ Owner type : {owner_type}")
    print(f"  ✓ Status     : {status}")
    print(f"  ✓ Kind       : {site_kind}")
    print(f"  ✓ Pinned     : {pinned}")
    print(f"  ✓ Output     : {_fmt_path(project['output_path'])}")
    print(f"\n  Next steps:")
    print(f"    alfred website-build {slug}")
    print(f"    alfred website-preview {slug}")
    print()


def cmd_website_build(args) -> None:
    slug    = args.slug
    project = require_project(slug)
    videos  = list_videos(slug)

    print(f"\n=== Website Build: {slug} ===\n")
    print(f"  [1/2] Loading {len(videos)} video record(s)...")
    print(f"  [2/2] Rendering templates...")

    public_dir = build_project(slug, project["title"], videos)

    print(f"\n  ✓ Slug   : {slug}")
    print(f"  ✓ Output : {_fmt_path(str(public_dir))}")
    print(f"\n  Preview  : alfred website-preview {slug}")
    print()


def cmd_website_preview(args) -> None:
    from .preview import serve_project
    slug = args.slug
    port = getattr(args, "port", 8000)
    require_project(slug)
    serve_project(slug, port)


def cmd_website_list(args) -> None:
    projects = list_projects()

    print(f"\n=== Website Projects ({len(projects)}) ===")
    if not projects:
        print("\n  No projects registered.")
        print("  Run: alfred website-init <slug>\n")
        return

    groups: dict[str, list] = {t: [] for t in OWNER_TYPES}
    for slug, p in projects.items():
        groups.setdefault(p.get("owner_type", "internal"), []).append((slug, p))

    for owner in OWNER_TYPES:
        entries = groups.get(owner, [])
        if not entries:
            continue
        entries.sort(key=lambda x: (not x[1].get("pinned", False), x[0]))

        print(f"\n── {owner} {'─' * max(0, 52 - len(owner))}")

        for slug, p in entries:
            pin_mark    = "*" if p.get("pinned", False) else " "
            title       = p["title"]
            label       = p.get("label", title)
            status      = p.get("status", "draft")
            site_kind   = p.get("site_kind", "content")
            video_count = p.get("video_count", 0)
            output_path = p.get("output_path") or (p.get("output_dir", "") + "/public")

            build_root  = Path(p.get("output_dir") or str(project_output_dir(slug)))
            built_bool  = (build_root / "build.json").exists()
            built_val   = "yes" if built_bool else "no"
            raw_date    = p.get("last_build_at") or ""
            last_build  = raw_date[:10] if (raw_date and built_bool) else "never"

            print()
            print(f"  {pin_mark} {slug:<24}  {title}")
            print(f"    label={label} | status={status} | kind={site_kind} | videos={video_count} | built={built_val} | last_build={last_build}")
            print(f"    output={_fmt_path(output_path)}")

    print()


def cmd_website_video_publish(args) -> None:
    slug = args.project
    require_project(slug)

    youtube_id  = getattr(args, "youtube_id", "") or ""
    youtube_url = getattr(args, "youtube_url", "") or ""
    if youtube_id and not youtube_url:
        youtube_url = f"https://www.youtube.com/watch?v={youtube_id}"
    embed_url     = f"https://www.youtube.com/embed/{youtube_id}" if youtube_id else ""
    thumbnail_url = f"https://img.youtube.com/vi/{youtube_id}/maxresdefault.jpg" if youtube_id else ""

    no_rebuild = getattr(args, "no_rebuild", False)
    steps      = "1" if no_rebuild else "2"

    print(f"\n=== Website Video Publish: {slug} ===\n")

    record = {
        "title":         args.title,
        "youtube_id":    youtube_id,
        "youtube_url":   youtube_url,
        "embed_url":     embed_url,
        "thumbnail_url": thumbnail_url,
        "description":   getattr(args, "description", "") or "",
    }

    print(f"  [1/{steps}] Saving video record...")
    saved = upsert_video(slug, record)
    print(f"  ✓ Title      : {saved['title']}")
    print(f"  ✓ YouTube ID : {saved.get('youtube_id') or '(none)'}")
    print(f"  ✓ YouTube URL: {saved.get('youtube_url') or '(none)'}")

    if not no_rebuild:
        print(f"\n  [2/{steps}] Rebuilding website...")
        project    = require_project(slug)
        videos     = list_videos(slug)
        public_dir = build_project(slug, project["title"], videos)
        print(f"  ✓ Slug   : {slug}")
        print(f"  ✓ Output : {_fmt_path(str(public_dir))}")
        print(f"\n  Preview  : alfred website-preview {slug}")
    print()
