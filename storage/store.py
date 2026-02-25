import json
import os
import uuid
from datetime import datetime, timezone


ALERTS_FILE = os.getenv("ALERTS_FILE", "alerts.json")
DRAFTS_FILE = os.getenv("DRAFTS_FILE", "draft_actions.json")


def new_alert_id() -> str:
    return "AL-" + uuid.uuid4().hex[:10].upper()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def append_json(path: str, obj: dict):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\n")


def save_alert(alert: dict):
    append_json(ALERTS_FILE, alert)


def create_draft_action(action_type: str, alert: dict, payload: dict) -> dict:
    draft = {
        "draft_id": "DR-" + uuid.uuid4().hex[:10].upper(),
        "created_at": utc_now_iso(),
        "status": "PENDING_APPROVAL",
        "action_type": action_type,
        "alert_id": alert.get("alert_id"),
        "payload": payload,
    }

    append_json(DRAFTS_FILE, draft)
    return draft
