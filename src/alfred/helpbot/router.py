"""
alfred/helpbot/router.py — Intent detection and escalation routing stub.
STATUS: Stub. Not yet active.

Future config: data/config/helpbot.yaml
  min_confidence: 0.6
  office_hours: {timezone: UTC, start: "09:00", end: "18:00", days: [Mon-Fri]}
"""

from __future__ import annotations
from .knowledge import KnowledgeBase

CONFIDENCE_THRESHOLD = 0.6
FALLBACK = "Great question — I want to make sure I give you the right answer. I'll follow up within 24 hours."


def route(message: str, kb: KnowledgeBase | None = None) -> str:
    if kb is None: kb = KnowledgeBase.load()
    result = kb.search(message)
    if result.confidence >= CONFIDENCE_THRESHOLD and result.answer:
        return result.answer
    # TODO: check office hours
    # TODO: log to data/helpbot/unanswered.jsonl
    return FALLBACK


def log_unanswered(message: str, channel: str) -> None:
    pass  # TODO: write to data/helpbot/unanswered.jsonl
