"""
briefings/fetcher.py — Fetch and normalize content from configured sources.

Each output item shape:
    {"title", "url", "source_name", "source_type", "published", "summary", "tags"}

FUTURE: Add fetch_perplexity(source) here for Perplexity-assisted research.
Requires PERPLEXITY_API_KEY in env and a source with type="perplexity_query".
"""

from __future__ import annotations

import sys
from datetime import datetime
from typing import Any

try:
    import feedparser  # type: ignore
    _FEEDPARSER = True
except ImportError:
    _FEEDPARSER = False


def fetch_all(sources: list[dict[str, Any]], verbose: bool = False) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for source in sources:
        if not source.get("enabled", True): continue
        if verbose:
            print(f"  Fetching [{source.get('type','web')}]: {source['name']}")
        try:
            items.extend(_dispatch(source, verbose))
        except Exception as exc:
            print(f"  Warning: failed to fetch '{source['name']}': {exc}", file=sys.stderr)
    return items


def _dispatch(source: dict[str, Any], verbose: bool = False) -> list[dict[str, Any]]:
    t = source.get("type", "web")
    if t == "youtube_channel": return _fetch_youtube(source, verbose)
    if t == "rss":             return _fetch_rss(source, verbose)
    if t == "web":             return _fetch_web_stub(source, verbose)
    if t == "newsletter":      return []
    return []


def _fetch_rss(source: dict[str, Any], verbose: bool = False) -> list[dict[str, Any]]:
    if not _FEEDPARSER:
        print("  Note: feedparser not installed. Run: pip install feedparser")
        return [_stub_item(source, note="feedparser not installed")]

    feed  = feedparser.parse(source["url"])
    items = []
    for entry in feed.entries[:20]:
        published = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            try:
                published = datetime(*entry.published_parsed[:6]).strftime("%Y-%m-%d")
            except Exception:
                pass
        items.append({
            "title":       getattr(entry, "title",   "(no title)"),
            "url":         getattr(entry, "link",    source["url"]),
            "source_name": source["name"],
            "source_type": source["type"],
            "published":   published,
            "summary":     getattr(entry, "summary", None),
            "tags":        source.get("tags", []),
        })
    return items


def _fetch_youtube(source: dict[str, Any], verbose: bool = False) -> list[dict[str, Any]]:
    rss_url = _youtube_to_rss(source["url"])
    if rss_url and _FEEDPARSER:
        return _fetch_rss({**source, "url": rss_url, "type": "rss"}, verbose)
    return [_stub_item(source, note="YouTube RSS requires feedparser + valid channel URL")]


def _youtube_to_rss(channel_url: str) -> str | None:
    if "channel_id=" in channel_url:
        return channel_url
    if "/channel/UC" in channel_url:
        channel_id = channel_url.split("/channel/")[1].split("/")[0]
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    return None  # @handle-style requires page fetch — v2 feature


def _fetch_web_stub(source: dict[str, Any], verbose: bool = False) -> list[dict[str, Any]]:
    return [_stub_item(source, note="web source placeholder — full scraping is v2")]


def _stub_item(source: dict[str, Any], note: str = "") -> dict[str, Any]:
    return {
        "title":       f"[{source['name']}] — source recorded",
        "url":         source["url"],
        "source_name": source["name"],
        "source_type": source.get("type", "web"),
        "published":   None,
        "summary":     note or None,
        "tags":        source.get("tags", []),
    }
