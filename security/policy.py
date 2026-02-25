from config.loader import load_config

BLOCK = "BLOCK"
ALLOW = "ALLOW"
ALERT = "ALERT"
QUARANTINE = "QUARANTINE"


def enforce_policy(event):
    config = load_config()
    thresholds = config["trust_thresholds"]

    # Hard fail: file missing
    if event.exists is False:
        return {
            "action": BLOCK,
            "reason": "File does not exist"
        }

    # Hard fail: hash mismatch
    if event.hash_match is False:
        return {
            "action": BLOCK,
            "reason": "Hash mismatch"
        }

    # Missing trust score
    if event.trust_score is None:
        return {
            "action": ALERT,
            "reason": "Trust score unavailable"
        }

    # Critical risk
    if event.trust_score < thresholds["quarantine"]:
        return {
            "action": QUARANTINE,
            "reason": "Low trust score"
        }

    # Medium risk
    if event.trust_score < thresholds["medium"]:
        return {
            "action": ALERT,
            "reason": "Moderate trust score"
        }

    # High trust
    return {
        "action": ALLOW,
        "reason": "Meets trust threshold"
    }
