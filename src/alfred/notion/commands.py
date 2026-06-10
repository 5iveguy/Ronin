"""
notion/commands.py — CLI handlers bridging argparse → service → output.
No HTTP, no Notion property names, no business logic here.
"""

from __future__ import annotations

import sys
from typing import Any

from .client import NotionClient
from .service import (
    content_create, content_update, content_list, content_publish,
    content_platform_add, publish_due, get_data_source_id, slugify, run_doctor,
)
from .output import (
    print_record, print_record_list, print_dry_run_fields, page_url, open_url,
)
from .platforms import PLATFORMS_DISPLAY, get_platform
from .schema import build_properties


def _client(args: Any) -> NotionClient:
    return NotionClient(verbose=getattr(args, "verbose", False))


def cmd_content_create(args: Any) -> None:
    client    = _client(args)
    title     = getattr(args, "title",     None)
    idea_name = getattr(args, "idea_name", None)
    if idea_name:
        if not title:
            print("Warning: --idea-name is deprecated; use --title instead.", file=sys.stderr)
            title = idea_name
        else:
            print("Warning: --idea-name is deprecated and is ignored when --title is set.", file=sys.stderr)

    if not title:
        title = input("Title: ").strip()
    if not title:
        print("Error: Title is required.", file=sys.stderr); sys.exit(1)

    series_format = getattr(args, "series",   None)
    priority      = getattr(args, "priority", None)
    platform      = getattr(args, "platform", None)
    slug_override = getattr(args, "slug",     None)
    resolved_slug = slug_override or slugify(title)

    print(f"\n  Title     : {title}")
    if platform:
        p = get_platform(platform)
        print(f"  Platform  : {p['label'] if p else platform}")
    print(f"  Series    : {series_format or '(platform/default: Hot Take)'}")
    print(f"  Priority  : {priority or '(platform/default: Medium)'}")
    print(f"  Slug      : {resolved_slug}")

    if args.dry_run:
        eff_series = series_format; eff_priority = priority
        if platform:
            prof = get_platform(platform)
            if prof:
                if eff_series is None:   eff_series   = prof["default_series"]
                if eff_priority is None: eff_priority = prof["default_priority"]
        eff_series   = eff_series   or "Hot Take"
        eff_priority = eff_priority or "Medium"
        props = build_properties({
            "title": title,
            "series_format": eff_series, "priority": eff_priority, "slug": resolved_slug,
        })
        print_dry_run_fields(action=f"Create page in data source {get_data_source_id()}", payload=props)
        return

    result = content_create(
        client=client, title=title,
        series_format=series_format, priority=priority,
        slug=slug_override, platform=platform, dry_run=False,
    )
    url = page_url(result)
    print(f"\n  ✓ Created: {url}")
    print(f"  ID       : {result['id']}")
    if getattr(args, "open", False):
        open_url(url)


def cmd_content_update(args: Any) -> None:
    client     = _client(args)
    identifier = args.identifier
    updates: dict[str, Any] = {}

    title     = getattr(args, "title",     None)
    idea_name = getattr(args, "idea_name", None)
    if idea_name:
        if not title:
            print("Warning: --idea-name is deprecated; use --title instead.", file=sys.stderr)
            title = idea_name
        else:
            print("Warning: --idea-name is deprecated and is ignored when --title is set.", file=sys.stderr)

    if title:                             updates["title"]         = title
    if getattr(args, "series",    None):  updates["series_format"] = args.series
    if getattr(args, "priority",  None):  updates["priority"]      = args.priority
    if getattr(args, "slug",      None):  updates["slug"]          = args.slug

    if not updates:
        print("Error: Nothing to update. Pass --title, --series, --priority, or --slug.", file=sys.stderr)
        sys.exit(1)

    print(f"\n  Resolving : {identifier}")
    print(f"  Updates   : {', '.join(f'{k}={v!r}' for k, v in updates.items())}")

    if args.dry_run:
        print_dry_run_fields(action=f"Update '{identifier}'", payload=build_properties(updates))
        return

    result = content_update(client=client, identifier=identifier, updates=updates, dry_run=False)
    print("\n  ✓ Updated")
    print_record(result)
    if getattr(args, "open", False):
        open_url(page_url(result))


def cmd_content_list(args: Any) -> None:
    client = _client(args)
    preset = None
    if getattr(args, "high_priority",       False): preset = "high-priority"
    elif getattr(args, "ready_to_script",   False): preset = "ready-to-script"
    elif getattr(args, "published_this_week", False): preset = "published-this-week"

    pages = content_list(
        client=client, preset=preset,
        search=getattr(args, "search", None),
        limit=getattr(args, "limit", 50),
    )
    print_record_list(pages)


def cmd_content_publish(args: Any) -> None:
    client     = _client(args)
    identifier = args.identifier
    print(f"\n  Resolving : {identifier}")

    publish_url  = getattr(args, "url",      None)
    platform     = getattr(args, "platform", None)
    publish_date = getattr(args, "date",     None)

    result = content_publish(
        client=client, identifier=identifier,
        publish_url=publish_url,
        platform=platform,
        publish_date=publish_date,
        dry_run=args.dry_run,
    )
    if result and not args.dry_run:
        written = ["Status → Published"]
        if publish_url:   written.append(f"Publish URL → {publish_url}")
        if platform:      written.append(f"Platform → {platform}")
        if publish_date:  written.append(f"Publish Date → {publish_date}")
        print(f"\n  ✓ Written : {' | '.join(written)}")
        print("  Note: URL/Platform/Date writes require matching Notion columns — run notion-doctor to verify.")
        print_record(result)
        if getattr(args, "open", False):
            open_url(page_url(result))


def cmd_content_platform_add(args: Any) -> None:
    client = _client(args)
    if not args.platform:
        print(f"Error: --platform is required.\nValid: {PLATFORMS_DISPLAY}", file=sys.stderr)
        sys.exit(1)
    content_platform_add(client=client, identifier=args.identifier, platform=args.platform, dry_run=args.dry_run)


def cmd_content_create_from_preset(args: Any) -> None:
    from .preset_service import create_from_preset
    title     = getattr(args, "title",     None)
    idea_name = getattr(args, "idea_name", None)
    if idea_name:
        if not title:
            print("Warning: --idea-name is deprecated; use --title instead.", file=sys.stderr)
            title = idea_name
        else:
            print("Warning: --idea-name is deprecated and is ignored when --title is set.", file=sys.stderr)
    create_from_preset(
        preset=args.preset,
        title=title,
        series=getattr(args, "series", None),
        priority=getattr(args, "priority", None),
        platforms=getattr(args, "platforms", []),
        slug=getattr(args, "slug", None),
        teams=getattr(args, "teams", []),
        players=getattr(args, "players", []),
        source_link=getattr(args, "source_link", None),
        notes=getattr(args, "notes", None),
        dry_run=getattr(args, "dry_run", False),
        verbose=getattr(args, "verbose", False),
        open_page=getattr(args, "open", False),
    )


def cmd_content_doctor(args: Any) -> None:
    try:
        client = _client(args)
    except SystemExit:
        client = None  # type: ignore[assignment]

    if client is None:
        class _NullClient:
            verbose = False
            def check_data_source(self, *a, **kw):
                raise RuntimeError("No client (NOTION_TOKEN not set)")
        client = _NullClient()  # type: ignore[assignment]

    run_doctor(client)  # type: ignore[arg-type]


def cmd_publish_due(args: Any) -> None:
    """
    Publish all Notion rows that are Ready to Publish and whose
    Scheduled Publish Date is today or in the past.
    """
    client   = _client(args)
    dry_run  = getattr(args, "dry_run", False)
    verbose  = getattr(args, "verbose", False)

    print("\n=== notion-publish-due ===\n")
    if dry_run:
        print("  [dry-run] No writes will be made.\n")

    result = publish_due(client=client, dry_run=dry_run, verbose=verbose)

    pub   = result["published"]
    nosched = result["skipped_no_schedule"]
    fut   = result["skipped_future"]

    print(f"\n  Published         : {len(pub)}")
    for t in pub:
        print(f"    • {t}")

    if nosched:
        print(f"  Skipped (no date) : {len(nosched)}")
        if verbose:
            for t in nosched:
                print(f"    - {t}")

    if fut:
        print(f"  Skipped (future)  : {len(fut)}")
        if verbose:
            for t in fut:
                print(f"    - {t}")

    if not pub and not nosched and not fut:
        print("  No rows in 'Ready to Publish' found.")
