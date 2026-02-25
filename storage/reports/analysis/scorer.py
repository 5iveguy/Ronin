# analysis/scorer.py

def score_event(event: dict) -> dict:
    """
    Simple static scorer for RONIN 1.0
    Returns score in range 0.0 – 1.0
    """

    print("[DEBUG] scorer called with:", event.get("event_type"))

    score = 0.0
    reasons = []

    # Rule 1: failed logins
    if event.get("event_type") == "login_fail":
        score += 0.4
        reasons.append("Login failure detected")

    # Rule 2: known malicious IP
    if event.get("known_malicious_ip"):
        score += 0.4
        reasons.append("Known malicious IP")

    # Rule 3: multiple failures
    if event.get("failed_logins", 0) >= 5:
        score += 0.2
        reasons.append("Multiple failed logins")

    # Clamp score
    score = min(score, 1.0)

    return {
        "score": score,
        "reasons": reasons
    }

