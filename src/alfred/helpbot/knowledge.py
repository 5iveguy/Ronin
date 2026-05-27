"""
alfred/helpbot/knowledge.py — FAQ knowledge base stub.
STATUS: Stub. Not yet active.

Future storage: data/helpbot/faq.yaml
Future retrieval: keyword + embedding similarity search.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any


@dataclass
class KnowledgeResult:
    answer: str | None
    confidence: float
    category: str = "general"
    source: str = "faq"


class KnowledgeBase:
    """Stub. Replace with real implementation when activating HelpBot."""

    def __init__(self, entries: list[dict[str, Any]] | None = None) -> None:
        self._entries = entries or []

    @classmethod
    def load(cls) -> "KnowledgeBase":
        # TODO: load from data/helpbot/faq.yaml
        return cls(entries=[])

    def search(self, query: str) -> KnowledgeResult:
        # TODO: implement keyword/embedding search
        return KnowledgeResult(answer=None, confidence=0.0)
