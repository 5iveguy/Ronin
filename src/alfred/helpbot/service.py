"""
alfred/helpbot/service.py — HelpBot service entry point stub.
STATUS: Stub. Not yet active.

All channel adapters call handle_message() here.
Business logic stays in Alfred — channels stay thin.

Future user memory: data/helpbot/users/{user_id}.json
  {display_name, preferred_topics, tone_preference}
  Opt-in only. Scoped to GetAssista service interactions.
"""

from __future__ import annotations
from .router   import route
from .knowledge import KnowledgeBase

_kb_cache: KnowledgeBase | None = None


def handle_message(text: str, channel: str = "unknown", user_id: str = "anonymous") -> str:
    """Main entry point for all HelpBot channels."""
    global _kb_cache
    if _kb_cache is None: _kb_cache = KnowledgeBase.load()
    text = text.strip()
    if not text: return "I didn't catch that — could you rephrase?"
    return route(text, kb=_kb_cache)
