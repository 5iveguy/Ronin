import json
import os
from datetime import date

SUPPRESSIONS_FILE = "data/suppressions.json"

def load_suppressions() -> list[dict]:
    if not os.path.exists(SUPPRESSIONS_FILE):
        return []
    with open(SUPPRESSIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def _not_expired(expires: str | None) -> bool:
    if not expires:
        return True
    return date.today().isoformat() <= expires

def is_suppressed(event: dict, suppressions: list[dict]) -> tuple[bool, str | None]:
    for rule in suppressions:
        if not _not_expired(rule.get("expires")):
            continue

        if rule.get("event_type") == event.get("event_type"):
            return True, rule.get("reason", "suppressed by rule")

        if rule.get("ip") and rule.get("ip") == event.get("ip"):
            return True, rule.get("reason", "suppressed by IP")

        if rule.get("user") and rule.get("user") == event.get("user"):
            return True, rule.get("reason", "suppressed by user")

    return False, None
