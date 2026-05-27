"""
briefings/ranker.py — Score, filter, and rank briefing items.

v1: keyword + recency scoring.
FUTURE: Replace _score_item() with Perplexity/LLM scoring call.
FUTURE: Track opened items in data/briefings/feedback.json for personalisation.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

DEFAULT_KEYWORDS = [
    "ai", "llm", "gpt", "claude", "automation", "agent", "workflow",
    "openai", "anthropic", "langchain", "rag", "vector",
    "security", "vulnerability", "cve", "exploit", "breach", "malware",
    "ransomware", "infosec", "pen test", "zero-day",
    "python", "cli", "terminal", "dev tools", "open source",
]

SOURCE_TYPE_WEIGHT = {
    "youtube_channel": 2.0,
    "rss":             1.5,
    "web":             1.0,
    "newsletter":      1.2,
}


def rank_items(
    items: list[dict[str, Any]],
    keywords: list[str] | None = None,
    top_n: int = 30,
) -> list[dict[str, Any]]:
    kws       = [k.lower() for k in (keywords or DEFAULT_KEYWORDS)]
    today     = date.today()
    yesterday = today - timedelta(days=1)
    scored    = [{**item, "score": _score_item(item, kws, today, yesterday)} for item in items]
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_n]


def _score_item(item: dict[str, Any], keywords: list[str], today: date, yesterday: date) -> float:
    score        = SOURCE_TYPE_WEIGHT.get(item.get("source_type", "web"), 1.0)
    title_lower  = (item.get("title")   or "").lower()
    summary_lower= (item.get("summary") or "").lower()

    for kw in keywords:
        if kw in title_lower:   score += 2.0
        if kw in summary_lower: score += 0.5
    for tag in item.get("tags", []):
        if tag.lower() in keywords: score += 1.0

    pub = item.get("published")
    if pub:
        try:
            pub_date = date.fromisoformat(pub[:10])
            if pub_date == today:     score += 3.0
            elif pub_date == yesterday: score += 1.5
        except ValueError:
            pass

    return round(score, 2)
