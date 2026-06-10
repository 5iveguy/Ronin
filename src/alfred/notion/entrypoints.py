"""
notion/entrypoints.py — One entry function per console script.
These are the targets in pyproject.toml [project.scripts].
Each has its own argparse parser — no routing through alfred.cli.
"""

from __future__ import annotations

import argparse

from .commands import (
    cmd_content_create, cmd_content_update, cmd_content_list,
    cmd_content_publish, cmd_content_platform_add, cmd_content_doctor,
)
from .platforms import PLATFORMS_DISPLAY, describe_platform as _describe_platform


def _add_dry_run(p: argparse.ArgumentParser) -> None:
    p.add_argument("--dry-run", dest="dry_run", action="store_true",
                   help="Print what would be sent to Notion without writing")

def _add_verbose(p: argparse.ArgumentParser) -> None:
    p.add_argument("--verbose", action="store_true",
                   help="Print full HTTP request/response details")

def _add_open(p: argparse.ArgumentParser) -> None:
    p.add_argument("--open", action="store_true",
                   help="Open the Notion page in your browser after the operation")


def content_create_main() -> None:
    p = argparse.ArgumentParser(
        prog="content-create",
        description=(
            "Start a new content idea in your Notion data source.\n\n"
            "Lifecycle: content-create → content-update → content-publish\n\n"
            "If TITLE is omitted, you will be prompted interactively."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("title", nargs="?", default=None, metavar="TITLE",
                   help="Content title (prompted if omitted)")
    p.add_argument("--idea-name", dest="idea_name", help="[DEPRECATED] Use --title instead")
    p.add_argument("--series",    metavar="SERIES",   help="Series / Format")
    p.add_argument("--priority",  metavar="PRIORITY", help="Priority: High, Medium, or Low")
    p.add_argument("--platform",  metavar="PLATFORM", help=f"Apply platform defaults. Choices: {PLATFORMS_DISPLAY}")
    p.add_argument("--slug",      metavar="SLUG",     help="Custom slug (auto-generated from title if omitted)")
    p.add_argument("--describe-platform", dest="describe_platform", metavar="PLATFORM",
                   help=f"Print profile info for a platform and exit. Choices: {PLATFORMS_DISPLAY}")
    _add_dry_run(p); _add_verbose(p); _add_open(p)
    args = p.parse_args()
    if getattr(args, "describe_platform", None):
        _describe_platform(args.describe_platform)
        return
    cmd_content_create(args)


def content_update_main() -> None:
    p = argparse.ArgumentParser(
        prog="content-update",
        description=(
            "Update fields on an existing Notion content record.\n\n"
            "IDENTIFIER can be a page ID, exact slug, or title fragment."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("identifier", metavar="IDENTIFIER")
    p.add_argument("--title"); p.add_argument("--idea-name", dest="idea_name", help="[DEPRECATED] Use --title instead")
    p.add_argument("--series", metavar="SERIES"); p.add_argument("--priority", metavar="PRIORITY")
    p.add_argument("--slug",   metavar="SLUG")
    _add_dry_run(p); _add_verbose(p); _add_open(p)
    cmd_content_update(p.parse_args())


def content_list_main() -> None:
    p = argparse.ArgumentParser(
        prog="content-list",
        description=(
            "List and filter your Notion content pipeline.\n\n"
            "Presets:\n"
            "  --high-priority       Priority=High\n"
            "  --ready-to-script     Status=Ready for Revision (requires Status field)\n"
            "  --published-this-week Publish Date in last 7 days (requires Publish Date field)"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--search",              metavar="TEXT")
    p.add_argument("--high-priority",       dest="high_priority",       action="store_true")
    p.add_argument("--ready-to-script",     dest="ready_to_script",     action="store_true")
    p.add_argument("--published-this-week", dest="published_this_week", action="store_true")
    p.add_argument("--limit", type=int, default=50, metavar="N")
    _add_verbose(p)
    cmd_content_list(p.parse_args())


def content_publish_main() -> None:
    p = argparse.ArgumentParser(
        prog="content-publish",
        description=(
            "Mark a content record as published in Notion.\n\n"
            "IDENTIFIER can be a page ID, exact slug, or title fragment.\n\n"
            "Note: full metadata (URL, platform, date) requires additional Notion fields.\n"
            "Run content-doctor to check your setup."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("identifier", metavar="IDENTIFIER")
    p.add_argument("--url",      metavar="URL")
    p.add_argument("--platform", metavar="PLATFORM")
    p.add_argument("--date",     metavar="DATE", help="YYYY-MM-DD")
    _add_dry_run(p); _add_verbose(p); _add_open(p)
    cmd_content_publish(p.parse_args())


def content_platform_add_main() -> None:
    p = argparse.ArgumentParser(
        prog="content-platform-add",
        description=(
            "Show a platform adaptation plan for an existing content idea.\n\n"
            "[v1 — plan only, no Notion write]\n"
            "Prints the platform profile and adaptation guidance. Does not modify Notion.\n"
            "To enable Notion writes, add a Platform Executions database and update\n"
            "content_platform_add() in notion/service.py.\n\n"
            "IDENTIFIER can be a page ID, exact slug, or title fragment.\n\n"
            f"Valid platforms: {PLATFORMS_DISPLAY}"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("identifier", metavar="IDENTIFIER")
    p.add_argument("--platform", metavar="PLATFORM", required=True,
                   help=f"Target platform. Choices: {PLATFORMS_DISPLAY}")
    _add_dry_run(p); _add_verbose(p)
    cmd_content_platform_add(p.parse_args())


def content_doctor_main() -> None:
    p = argparse.ArgumentParser(
        prog="content-doctor",
        description=(
            "Verify Alfred's Notion environment and data source.\n\n"
            "Checks: NOTION_TOKEN, NOTION_DATA_SOURCE_ID,\n"
            "connectivity, required properties, optional properties."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_verbose(p)
    cmd_content_doctor(p.parse_args())
