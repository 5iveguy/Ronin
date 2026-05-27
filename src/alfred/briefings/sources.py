"""
briefings/sources.py — Source list loading and normalization.

SOURCE TYPES: youtube_channel, rss, web, newsletter
FUTURE: add type "perplexity_query" here when Perplexity integration is ready.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

try:
    import yaml
    _YAML_AVAILABLE = True
except ImportError:
    _YAML_AVAILABLE = False

from .config import YOUTUBE_CHANNELS_FILE, WEB_SOURCES_FILE

SOURCE_TYPES = {"youtube_channel", "rss", "web", "newsletter"}

_DEFAULT_YOUTUBE = """\
# YouTube channels Alfred monitors for briefings.
# channels:
#   - name: Fireship
#     url: https://www.youtube.com/channel/UCxxxxxxxx
#     tags: [ai, coding]
#     enabled: true

channels: []
"""

_DEFAULT_WEB = """\
# Web sources Alfred monitors for briefings.
# sources:
#   - name: The Hacker News
#     url: https://thehackernews.com/feeds/posts/default
#     type: rss
#     tags: [cybersecurity]
#     enabled: true

sources: []
"""


def _ensure_source_files() -> None:
    YOUTUBE_CHANNELS_FILE.parent.mkdir(parents=True, exist_ok=True)
    WEB_SOURCES_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not YOUTUBE_CHANNELS_FILE.exists():
        YOUTUBE_CHANNELS_FILE.write_text(_DEFAULT_YOUTUBE)
        print(f"  Created: {YOUTUBE_CHANNELS_FILE}")
    if not WEB_SOURCES_FILE.exists():
        WEB_SOURCES_FILE.write_text(_DEFAULT_WEB)
        print(f"  Created: {WEB_SOURCES_FILE}")


def _load_yaml(path: Path) -> dict[str, Any]:
    if not _YAML_AVAILABLE:
        print("Warning: PyYAML not installed. Run: pip install pyyaml", file=sys.stderr)
        return {}
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def _validate_source(source: dict) -> bool:
    if not isinstance(source, dict): return False
    if not source.get("url"):        return False
    if not source.get("enabled", True): return False
    return True


def load_all_sources() -> list[dict[str, Any]]:
    """Load, validate, and normalize all configured sources into a flat list."""
    _ensure_source_files()
    sources: list[dict[str, Any]] = []

    for ch in (_load_yaml(YOUTUBE_CHANNELS_FILE).get("channels", []) or []):
        if not _validate_source(ch): continue
        sources.append({
            "url": ch["url"], "name": ch.get("name", ch["url"]),
            "type": "youtube_channel", "tags": ch.get("tags", []),
            "enabled": ch.get("enabled", True),
        })

    for src in (_load_yaml(WEB_SOURCES_FILE).get("sources", []) or []):
        if not _validate_source(src): continue
        src_type = src.get("type", "web")
        if src_type not in SOURCE_TYPES:
            print(f"  Warning: unknown source type '{src_type}'. Skipping.")
            continue
        sources.append({
            "url": src["url"], "name": src.get("name", src["url"]),
            "type": src_type, "tags": src.get("tags", []),
            "enabled": src.get("enabled", True),
        })

    return sources
