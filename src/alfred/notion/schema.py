"""
notion/schema.py — Notion property schema for Alfred content operations.

WHY THIS FILE EXISTS
--------------------
Notion property names are strings that must exactly match the database column
headers. If you rename a column in Notion, you update it here — not scattered
across five command files.

CURRENT SCHEMA (content_pipeline database)
-------------------------------------------
Core:
  Title              → title          (built-in)
  Idea Name          → REMOVED (no longer written by Alfred; --idea-name is a deprecated CLI alias for --title)
  Series / Format    → select
  Priority           → select
  Slug / Handle      → rich_text
  Status             → status         (Notion native Status type)
  Client             → rich_text
  Content Type       → rich_text      (comma-separated, e.g. "Short-Form, TikTok")
  Pillar / Theme     → rich_text      (comma-separated)
  Notes / Angle      → rich_text
  Deadline           → rich_text      (ISO date string, e.g. "2026-06-08")
  Source Link        → rich_text

Contextual:
  Team(s)            → rich_text      (comma-separated)
  Player(s)          → rich_text      (comma-separated)
  Platform(s)        → rich_text      (comma-separated)
  Short Form Angle   → rich_text
  Shorts/Reels Hooks → rich_text

Publishing:
  Scheduled Publish Date → date        (planned release gate — Notion date type)
  Publish URL           → rich_text
  Publish Date          → rich_text   (actual live date — ISO date string)
  Main Prompt – Research → rich_text
  Main Prompt – Script  → rich_text

Content-type specific:
  Movie / Franchise     → rich_text
  TV Show               → rich_text
  Season / Episode      → rich_text
  Podcast / Show        → rich_text
  Guest(s)              → rich_text

Production pipeline (add to Notion to unlock — see notion-doctor):
  Preset             → rich_text      (preset used to create, e.g. basketball)
  Target Audience    → rich_text      (Hermes enrichment target)
  Duration Target    → rich_text      (e.g. "8-12 min")
  Script             → rich_text      (Claude-generated script)
  Animaker Scenes    → rich_text      (scene breakdown for Animaker)
  Edit Plan          → rich_text      (Canva/Vizard edit notes)
  Shorts Variants    → rich_text      (short-form angles from main content)

DESIGN RULE
-----------
Every property that Alfred reads or writes must be declared here.
No command file should hardcode a Notion property name string.
"""

from __future__ import annotations
from typing import Any


PROP = {
    # Core
    "title":            "Title",
    "series_format":    "Series / Format",
    "priority":         "Priority",
    "slug":             "Slug / Handle",
    "status":           "Status",
    "client":           "Client",
    "content_type":     "Content Type",
    "pillar_theme":     "Pillar / Theme",
    "notes":            "Notes / Angle",
    "deadline":         "Deadline",
    "source_link":      "Source Link",
    # Contextual
    "teams":            "Team(s)",
    "players":          "Player(s)",
    "platforms":        "Platform(s)",
    "short_form_angle": "Short Form Angle",
    "hooks":            "Shorts / Reels Hooks",
    # Publishing
    "scheduled_publish_date": "Scheduled Publish Date",
    "publish_url":      "Publish URL",
    "publish_date":     "Publish Date",
    "script_prompt":    "Main Prompt – Script",
    "research_prompt":  "Main Prompt – Research",
    # Content-type specific
    "movie_franchise":  "Movie / Franchise",
    "tv_show":          "TV Show",
    "season_episode":   "Season / Episode",
    "podcast_show":     "Podcast / Show",
    "guests":           "Guest(s)",
    # Production pipeline (add columns in Notion; alfred notion-doctor will confirm)
    "preset":           "Preset",
    "target_audience":  "Target Audience",
    "duration_target":  "Duration Target",
    "script":           "Script",
    "animaker_scenes":  "Animaker Scenes",
    "edit_plan":        "Edit Plan",
    "shorts_variants":  "Shorts Variants",
}

PROP_TYPE: dict[str, str] = {
    "title":            "title",
    "series_format":    "select",
    "priority":         "select",
    "slug":             "rich_text",
    "status":           "status",
    "client":           "rich_text",
    "content_type":     "rich_text",
    "pillar_theme":     "rich_text",
    "notes":            "rich_text",
    "deadline":         "rich_text",
    "source_link":      "rich_text",
    "teams":            "rich_text",
    "players":          "rich_text",
    "platforms":        "rich_text",
    "short_form_angle": "rich_text",
    "hooks":            "rich_text",
    "scheduled_publish_date": "date",
    "publish_url":      "rich_text",
    "publish_date":     "rich_text",
    "script_prompt":    "rich_text",
    "research_prompt":  "rich_text",
    "movie_franchise":  "rich_text",
    "tv_show":          "rich_text",
    "season_episode":   "rich_text",
    "podcast_show":     "rich_text",
    "guests":           "rich_text",
    "preset":           "rich_text",
    "target_audience":  "rich_text",
    "duration_target":  "rich_text",
    "script":           "rich_text",
    "animaker_scenes":  "rich_text",
    "edit_plan":        "rich_text",
    "shorts_variants":  "rich_text",
}

# Target state flow: Idea → Ready for Revision → Scripted → In Production → Ready to Publish → Published
# Hermes automation stops at Ready to Publish. Published is set only by explicit publish commands.
WORKFLOW_STATUSES = (
    "Idea", "Ready for Revision", "Scripted", "In Production", "Ready to Publish", "Published",
)

# The status a row must be in before alfred notion-publish or notion-publish-due will act on it.
PUBLISH_GATE_STATUS = "Ready to Publish"


def _rich_text(value: str) -> dict:
    return {"rich_text": [{"type": "text", "text": {"content": value}}]}

def _title(value: str) -> dict:
    return {"title": [{"type": "text", "text": {"content": value}}]}

def _select(value: str) -> dict:
    return {"select": {"name": value}}

def _status(value: str) -> dict:
    return {"status": {"name": value}}

def _multi_select(values: list[str]) -> dict:
    return {"multi_select": [{"name": v} for v in values]}

def _url(value: str) -> dict:
    return {"url": value}

def _date(value: str) -> dict:
    return {"date": {"start": value}}


_BUILDERS: dict[str, Any] = {
    "title":        _title,
    "rich_text":    _rich_text,
    "select":       _select,
    "status":       _status,
    "multi_select": _multi_select,
    "url":          _url,
    "date":         _date,
}


def build_properties(fields: dict[str, Any]) -> dict[str, Any]:
    """
    Build a Notion 'properties' payload from Alfred field names → values.
    Skips None, empty strings, and empty lists.
    """
    result: dict[str, Any] = {}
    for field, value in fields.items():
        if value is None or value == "" or value == []:
            continue
        if field not in PROP:
            raise ValueError(f"Unknown Alfred field '{field}'. Register it in schema.py.")
        notion_name = PROP[field]
        prop_type   = PROP_TYPE[field]
        builder     = _BUILDERS.get(prop_type)
        if builder is None:
            raise ValueError(f"No builder for type '{prop_type}' (field: '{field}')")
        result[notion_name] = builder(value)
    return result


def read_property(page: dict, field: str) -> str | list[str] | None:
    """Read an Alfred field from a Notion page object."""
    notion_name = PROP.get(field)
    if notion_name is None:
        return None
    prop = page.get("properties", {}).get(notion_name)
    if prop is None:
        return None

    prop_type = PROP_TYPE.get(field, "")

    if prop_type == "title":
        return "".join(b.get("plain_text", "") for b in prop.get("title", [])) or None
    if prop_type == "rich_text":
        return "".join(b.get("plain_text", "") for b in prop.get("rich_text", [])) or None
    if prop_type in ("select", "status"):
        s = prop.get(prop_type)
        return s.get("name") if s else None
    if prop_type == "multi_select":
        return [item.get("name", "") for item in prop.get("multi_select", [])]
    if prop_type == "url":
        return prop.get("url")
    if prop_type == "date":
        d = prop.get("date")
        return d.get("start") if d else None

    return None


def read_all(page: dict) -> dict[str, Any]:
    """Read every registered field from a Notion page into a flat dict."""
    return {field: read_property(page, field) for field in PROP}
