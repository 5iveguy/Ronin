"""
notion/resolver.py — Record lookup by page ID, slug, or title.

Resolution order:
  1. UUID-shaped string → fetch page directly by ID
  2. Slug/Handle exact match → one query
  3. Title contains match → one query, with disambiguation
"""

from __future__ import annotations

import re
import sys
from typing import Any

from .client import NotionClient
from .schema import PROP, read_property


_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}$",
    re.IGNORECASE,
)

_SLUG_PROP  = PROP["slug"]   # "Slug / Handle"
_TITLE_PROP = PROP["title"]  # "Title"


def resolve_record(
    identifier: str,
    data_source_id: str,
    client: NotionClient,
) -> dict[str, Any]:
    """
    Resolve a content record from the Notion data source.
    Returns the full Notion page dict, or exits with a helpful message.
    """
    # Strategy 1: direct page ID
    clean = identifier.replace("-", "")
    if _UUID_RE.match(identifier) or len(clean) == 32:
        _vlog(client, f"[resolver] Fetching page by ID: {identifier}")
        try:
            return client.get_page(identifier)
        except Exception as exc:
            _die(f"Could not fetch page by ID '{identifier}': {exc}")

    # Strategy 2: slug exact match
    _vlog(client, f"[resolver] Searching by slug: {identifier!r}")
    pages = client.query_data_source(
        data_source_id,
        filter_payload={"property": _SLUG_PROP, "rich_text": {"equals": identifier}},
    )
    if len(pages) == 1:
        return pages[0]
    if len(pages) > 1:
        print(
            f"Warning: {len(pages)} records share slug '{identifier}'. "
            "Using the first. Pass a page ID for precision.",
            file=sys.stderr,
        )
        return pages[0]

    # Strategy 3: title substring
    _vlog(client, f"[resolver] Searching by title (contains): {identifier!r}")
    pages = client.query_data_source(
        data_source_id,
        filter_payload={"property": _TITLE_PROP, "title": {"contains": identifier}},
    )

    if not pages:
        _die(
            f"No content record found matching '{identifier}'.\n"
            "  Try: an exact page ID, the exact slug, or a unique title fragment.\n"
            "  Run: content-list   to see all records."
        )

    if len(pages) == 1:
        return pages[0]

    # Multiple matches — show disambiguation
    print(f"Multiple records match '{identifier}' — be more specific:\n")
    for p in pages[:8]:
        t = read_property(p, "title") or "(no title)"
        s = read_property(p, "slug")  or "(no slug)"
        print(f"  id={p['id']}  slug={s!r}  title={t!r}")
    print("\nPass the page ID or an exact slug instead.", file=sys.stderr)
    sys.exit(1)


def slug_exists(slug: str, data_source_id: str, client: NotionClient) -> bool:
    """Return True if any record already has this slug. Used in content-create."""
    pages = client.query_data_source(
        data_source_id,
        filter_payload={"property": _SLUG_PROP, "rich_text": {"equals": slug}},
    )
    return len(pages) > 0


def _vlog(client: NotionClient, msg: str) -> None:
    if client.verbose:
        print(msg)


def _die(msg: str) -> None:
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)
