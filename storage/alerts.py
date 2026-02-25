import json
import os
from datetime import datetime

# ============================================================
# PATH SETUP
# ============================================================

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
ALERT_FILE = os.path.join(DATA_DIR, "alerts.json")

os.makedirs(DATA_DIR, exist_ok=True)

# ============================================================
# UTILITIES
# ============================================================

def utc_now_iso():
    return datetime.utcnow().isoformat()

def new_alert_id():
    # Example: 20260217T071623Z
    return datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

# ============================================================
# LOG EVENT
# ============================================================

def log_event(event):
    print("[DEBUG] Writing to:", ALERT_FILE)

    alert_entry = {
        "alert_id": new_alert_id(),
        "timestamp": utc_now_iso(),
        "file_path": getattr(event, "file_path", None),
        "hash": getattr(event, "file_hash", None),
        "hash_match": getattr(event, "hash_match", None),
        "exists": getattr(event, "exists", None),
        "trust_score": getattr(event, "trust_score", None),
        "trust_level": getattr(event, "trust_level", None),
        "risk_flags": getattr(event, "risk_flags", []),
    }

    # Ensure file exists
    if not os.path.exists(ALERT_FILE):
        with open(ALERT_FILE, "w") as f:
            json.dump([], f)

    # Load existing alerts
    try:
        with open(ALERT_FILE, "r") as f:
            data = json.load(f)
    except Exception:
        data = []

    # Append new alert
    data.append(alert_entry)

    # Save
    with open(ALERT_FILE, "w") as f:
        json.dump(data, f, indent=4)

    print("[DEBUG] Alert ID:", alert_entry["alert_id"])
    print("[DEBUG] Write complete.")
