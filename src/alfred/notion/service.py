"""
notion/service.py — Content lifecycle business logic.

PLATFORM DEFAULT LOGIC
-----------------------
Platform defaults apply ONLY when the caller passes None (user didn't set the
arg). Generic defaults fire after platform defaults. This is the correct
pattern — never use `if not arg` because that would override explicit values.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any

from .client import NotionClient
from .resolver import resolve_record, slug_exists
from .schema import build_properties, read_all, read_property, WORKFLOW_STATUSES, PUBLISH_GATE_STATUS
from .platforms import get_platform, PLATFORMS_DISPLAY


def get_database_id() -> str:
    """
    Return the Notion database ID used for schema inspection and queries.
    Prefers NOTION_DATABASE_ID; falls back to NOTION_DATA_SOURCE_ID.
    Used by: notion-doctor, notion-list, resolve_record, slug_exists.
    """
    db_id = (
        os.environ.get("NOTION_DATABASE_ID") or
        os.environ.get("NOTION_DATA_SOURCE_ID")
    )
    if not db_id:
        print(
            "Error: NOTION_DATABASE_ID is not set.\n"
            "  export NOTION_DATABASE_ID=<your-database-id>",
            file=sys.stderr,
        )
        sys.exit(1)
    return db_id


def get_data_source_id() -> str:
    """
    Return the Notion data source ID used as the parent for POST /pages.
    Prefers NOTION_DATA_SOURCE_ID; falls back to NOTION_DATABASE_ID.
    Used by: create_content_page, content_create.

    If your database ID and data_source_id differ, set both env vars:
      NOTION_DATABASE_ID    → for GET /databases/{id} and /query
      NOTION_DATA_SOURCE_ID → for POST /pages parent
    """
    ds_id = (
        os.environ.get("NOTION_DATA_SOURCE_ID") or
        os.environ.get("NOTION_DATABASE_ID")
    )
    if not ds_id:
        print(
            "Error: NOTION_DATA_SOURCE_ID is not set.\n"
            "  export NOTION_DATA_SOURCE_ID=<your-data-source-id>",
            file=sys.stderr,
        )
        sys.exit(1)
    return ds_id


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+",   "-", text)
    text = re.sub(r"-+",       "-", text)
    return text.strip("-")


def content_create(
    *,
    client: NotionClient,
    title: str,
    series_format: str | None,
    priority: str | None,
    slug: str | None,
    platform: str | None,
    dry_run: bool = False,
) -> dict[str, Any] | None:
    db_id = get_database_id()
    ds_id = get_data_source_id()

    if platform is not None:
        profile = get_platform(platform)
        if profile is None:
            print(f"Warning: Unknown platform '{platform}'. Valid: {PLATFORMS_DISPLAY}", file=sys.stderr)
        else:
            if series_format is None:
                series_format = profile["default_series"]
            if priority is None:
                priority = profile["default_priority"]

    if series_format is None: series_format = "Hot Take"
    if priority is None:      priority = "Medium"
    if slug is None:          slug = slugify(title)

    if slug_exists(slug, db_id, client):
        print(
            f"Warning: a record with slug '{slug}' already exists.\n"
            f"  Pass --slug <custom-slug> to use a different slug, or\n"
            f"  run  content-list --search <title>  to find it.",
            file=sys.stderr,
        )
        confirm = input("Create anyway? (y/N): ").strip().lower()
        if confirm != "y":
            print("Cancelled.")
            sys.exit(0)

    fields: dict[str, Any] = {
        "title":         title,
        "series_format": series_format,
        "priority":      priority,
        "slug":          slug,
    }
    properties = build_properties(fields)
    if dry_run:
        return {"_dry_run_fields": fields, "_dry_run_properties": properties}
    return client.create_page(ds_id, properties)


def content_update(
    *,
    client: NotionClient,
    identifier: str,
    updates: dict[str, Any],
    dry_run: bool = False,
) -> dict[str, Any] | None:
    db_id = get_database_id()
    page  = resolve_record(identifier, db_id, client)
    properties = build_properties(updates)
    if dry_run:
        return {"_page": page, "_dry_run_properties": properties}
    return client.update_page(page["id"], properties)


def content_list(
    *,
    client: NotionClient,
    preset: str | None = None,
    search: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    db_id          = get_database_id()
    filter_payload: dict | None = None

    if preset == "high-priority":
        filter_payload = {"property": "Priority", "select": {"equals": "High"}}
    elif preset == "ready-to-script":
        filter_payload = {"property": "Status", "status": {"equals": "Ready for Revision"}}
    elif preset == "published-this-week":
        # Publish Date is rich_text — filter by Published status instead
        filter_payload = {"property": "Status", "status": {"equals": "Published"}}
    elif search:
        filter_payload = {"property": "Title", "title": {"contains": search}}

    pages = client.query_data_source(db_id, filter_payload=filter_payload, page_size=min(limit, 100))
    return pages[:limit]


def content_publish(
    *,
    client: NotionClient,
    identifier: str,
    publish_url: str | None = None,
    platform: str | None = None,
    publish_date: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any] | None:
    db_id = get_database_id()
    page  = resolve_record(identifier, db_id, client)

    current_status = read_property(page, "status")
    if current_status != PUBLISH_GATE_STATUS:
        print(
            f"Error: Cannot publish — current status is '{current_status}'.\n"
            f"  Only rows in '{PUBLISH_GATE_STATUS}' may be published.\n"
            f"  Move the row to '{PUBLISH_GATE_STATUS}' in Notion first.",
            file=sys.stderr,
        )
        sys.exit(1)

    updates: dict[str, Any] = {"status": "Published"}
    if publish_url:   updates["publish_url"]  = publish_url
    if platform:      updates["platforms"]    = platform   # rich_text expects a string
    if publish_date:  updates["publish_date"] = publish_date

    properties = build_properties(updates)
    if dry_run:
        from .output import print_record
        print(f"\n  [dry-run] Would write:")
        for field, value in updates.items():
            print(f"    {field:<16}: {value}")
        print(f"\n  Target record:")
        print_record(page)
        return {"_page": page, "_dry_run_properties": properties}
    return client.update_page(page["id"], properties)


def publish_due(
    *,
    client: NotionClient,
    dry_run: bool = False,
    verbose: bool = False,
) -> dict[str, Any]:
    """
    Auto-publish all rows that satisfy all three conditions:
      1. Status == PUBLISH_GATE_STATUS ("Ready to Publish")
      2. Scheduled Publish Date is set
      3. Scheduled Publish Date <= today (ISO string comparison is safe for YYYY-MM-DD)

    Skips rows already Published, rows with no schedule, and rows with a future date.
    Sets Status → Published and Publish Date → today on each eligible row.
    """
    from datetime import date as _date

    db_id = get_database_id()
    today = _date.today().isoformat()

    pages = client.query_data_source(
        db_id,
        filter_payload={"property": "Status", "status": {"equals": PUBLISH_GATE_STATUS}},
    )

    published:           list[str] = []
    skipped_no_schedule: list[str] = []
    skipped_future:      list[str] = []

    for page in pages:
        title     = read_property(page, "title") or page["id"]
        sched_raw = read_property(page, "scheduled_publish_date")

        if not sched_raw:
            skipped_no_schedule.append(title)
            if verbose:
                print(f"  skip (no Scheduled Publish Date) : {title}")
            continue

        if sched_raw > today:
            skipped_future.append(title)
            if verbose:
                print(f"  skip (future {sched_raw})           : {title}")
            continue

        updates    = {"status": "Published", "publish_date": today}
        properties = build_properties(updates)

        if dry_run:
            print(f"  [dry-run] would publish : {title}  (scheduled {sched_raw})")
        else:
            client.update_page(page["id"], properties)
            print(f"  ✓ Published : {title}  (scheduled {sched_raw})")

        published.append(title)

    return {
        "published":           published,
        "skipped_no_schedule": skipped_no_schedule,
        "skipped_future":      skipped_future,
    }


def content_platform_add(
    *,
    client: NotionClient,
    identifier: str,
    platform: str,
    dry_run: bool = False,
) -> None:
    """
    V1: Shows platform adaptation plan. No write.
    V2: Add executions_db_id param + write block — no other changes needed.
    """
    from .output import page_url
    db_id   = get_database_id()
    page    = resolve_record(identifier, db_id, client)
    profile = get_platform(platform)

    if profile is None:
        print(f"Error: Unknown platform '{platform}'.\nValid: {PLATFORMS_DISPLAY}", file=sys.stderr)
        sys.exit(1)

    data  = read_all(page)
    title = data.get("title") or "(untitled)"
    slug  = data.get("slug") or slugify(title)
    url   = page_url(page)

    print(f"\n=== Platform Adaptation Plan: {profile['label']} ===")
    print(f"  Core idea  : {title}")
    print(f"  Slug       : {slug}")
    print(f"  Platform   : {profile['label']}")
    print(f"  Type       : {profile['content_type']}")
    if profile.get("orientation"):      print(f"  Format     : {profile['orientation']}")
    if profile.get("max_duration_min"): print(f"  Max length : {profile['max_duration_min']} min")
    if profile.get("notes"):            print(f"\n  Guidance   : {profile['notes']}")
    print(f"\n  Core URL   : {url}")

    if dry_run:
        print("\n[dry-run] No Notion write performed.")
        return

    print(
        "\n  [v1] No Notion write performed.\n"
        "  Add a 'Platform Executions' database in Notion and\n"
        "  update content_platform_add() in service.py to enable."
    )


def create_content_page(
    *,
    payload: dict[str, Any],
    dry_run: bool = False,
    verbose: bool = False,
    open_page: bool = False,
) -> dict[str, Any] | None:
    """
    Generic page create from an Alfred payload dict.
    payload keys must be valid Alfred field names registered in schema.py.
    Used by preset_service; keeps the schema mapping in one place.
    """
    properties = build_properties(payload)
    if dry_run:
        return {"_dry_run_fields": payload, "_dry_run_properties": properties}
    ds_id  = get_data_source_id()
    client = NotionClient(verbose=verbose)
    return client.create_page(ds_id, properties)


def run_doctor(client: NotionClient) -> bool:
    ok = True
    print("=== Alfred Notion Doctor ===\n")

    token = os.environ.get("NOTION_TOKEN", "")
    if token:
        print(f"  ✓ NOTION_TOKEN       : set ({token[:8]}...)")
    else:
        print("  ✗ NOTION_TOKEN       : NOT SET")
        print("    Fix: export NOTION_TOKEN=secret_...")
        ok = False

    ds_id = os.environ.get("NOTION_DATA_SOURCE_ID") or os.environ.get("NOTION_DATABASE_ID")
    source_var = (
        "NOTION_DATA_SOURCE_ID" if os.environ.get("NOTION_DATA_SOURCE_ID")
        else "NOTION_DATABASE_ID"  if os.environ.get("NOTION_DATABASE_ID")
        else None
    )
    if ds_id:
        print(f"  ✓ {source_var:<22}: {ds_id}")
    else:
        print("  ✗ NOTION_DATA_SOURCE_ID: NOT SET")
        print("    Fix: export NOTION_DATA_SOURCE_ID=36a82535-0fa8-8091-81f4-000b63b902c7")
        ok = False

    if not ok:
        print("\nFix the above and re-run content-doctor.")
        return False

    print("\n  Checking Notion connectivity...")
    db_id = get_database_id()
    try:
        meta = client.check_data_source(db_id)
        ds_title = "".join(b.get("plain_text", "") for b in meta.get("title", [])) or "(untitled)"
        print(f"  ✓ Data source reachable: '{ds_title}'")
    except Exception as exc:
        print(f"  ✗ Cannot reach data source: {exc}")
        return False

    print("\n  Required properties (Alfred cannot write to Notion without these):")
    props = meta.get("properties", {})
    REQUIRED = {
        "Title":           "title",
        "Series / Format": "select",
        "Priority":        "select",
        "Slug / Handle":   "rich_text",
    }
    OPTIONAL_CORE = {
        "Status":               "status",       # Notion native Status type
        "Client":               "rich_text",
        "Content Type":         "rich_text",
        "Pillar / Theme":       "rich_text",
        "Notes / Angle":        "rich_text",
        "Deadline":             "rich_text",
        "Source Link":          "rich_text",
        "Team(s)":              "rich_text",
        "Player(s)":            "rich_text",
        "Platform(s)":          "rich_text",
        "Short Form Angle":     "rich_text",
        "Shorts / Reels Hooks": "rich_text",
    }
    OPTIONAL_PUBLISHING = {
        "Scheduled Publish Date": "date",
        "Publish URL":            "rich_text",
        "Publish Date":           "rich_text",
        "Main Prompt – Script":   "rich_text",
        "Main Prompt – Research": "rich_text",
    }
    OPTIONAL_PRODUCTION = {
        "Preset":           "rich_text",
        "Target Audience":  "rich_text",
        "Duration Target":  "rich_text",
        "Script":           "rich_text",
        "Animaker Scenes":  "rich_text",
        "Edit Plan":        "rich_text",
        "Shorts Variants":  "rich_text",
    }
    for name, expected in REQUIRED.items():
        if name in props:
            actual = props[name].get("type", "?")
            icon   = "✓" if actual == expected else "⚠"
            note   = "" if actual == expected else f" (expected {expected}, got {actual})"
            print(f"  {icon} {name:<30}: {actual}{note}")
        else:
            print(f"  ✗ {name:<30}: MISSING")
            ok = False

    print("\n  Optional — workflow & contextual (add to Notion to unlock):")
    for name, expected in OPTIONAL_CORE.items():
        if name in props:
            print(f"  ✓ {name:<30}: {props[name].get('type','?')}")
        else:
            print(f"  - {name:<30}: not present")

    print("\n  Optional — publishing (enables notion-publish field writes):")
    for name, expected in OPTIONAL_PUBLISHING.items():
        if name in props:
            print(f"  ✓ {name:<30}: {props[name].get('type','?')}")
        else:
            print(f"  - {name:<30}: not present")

    print("\n  Optional — production pipeline (Script / Animaker / Edit / Shorts):")
    for name, expected in OPTIONAL_PRODUCTION.items():
        if name in props:
            print(f"  ✓ {name:<30}: {props[name].get('type','?')}")
        else:
            print(f"  - {name:<30}: not present")

    print(
        "\n  Note: Series / Format and Priority use Notion select options.\n"
        "  Values passed from the CLI must match option names in Notion exactly.\n"
        "  Confirm your intended options exist in Notion before relying on production writes."
    )
    print()
    if ok:
        print("  ✓ All required checks passed. Alfred is ready.")
    else:
        print("  Some required properties are missing. Fix in Notion and re-run.")
    return ok
