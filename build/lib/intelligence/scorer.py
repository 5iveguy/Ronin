import os
import json
import time


def score_event(event):
    """
    Assigns a trust score based on event data.
    Modifies and returns the event.
    """

    score = 50  # Neutral baseline
    risk_flags = []

    # --------------------------------
    # Integrity Weight
    # --------------------------------
    if event.hash_match is True:
        score += 30
    elif event.hash_match is False:
        risk_flags.append("HASH_MISMATCH")
        score -= 60

    # --------------------------------
    # Existence Check
    # --------------------------------
    if event.exists is True:
        score += 10
    else:
        risk_flags.append("FILE_MISSING")
        score -= 100

    # --------------------------------
    # Trusted Hash Bonus
    # --------------------------------
    trusted_file = "storage/trusted_hashes.json"

    if os.path.exists(trusted_file) and event.computed_hash:
        with open(trusted_file, "r", encoding="utf-8") as f:
            trusted = json.load(f)

        if event.computed_hash in trusted:
            score += 30

    # --------------------------------
    # Extension-Based Intelligence
    # --------------------------------
    if event.file_path:
        _, ext = os.path.splitext(event.file_path.lower())

        safe_extensions = [".txt", ".md", ".json", ".csv"]
        risky_extensions = [".sh", ".py", ".exe", ".bat", ".js"]

        if ext in safe_extensions:
            score += 15

        if ext in risky_extensions:
            risk_flags.append("RISKY_EXTENSION")
            score -= 25

    # --------------------------------
    # Persistence Bonus
    # --------------------------------
    if event.file_path and os.path.exists(event.file_path):
        age_seconds = time.time() - os.path.getmtime(event.file_path)

        if age_seconds > 86400:      # 1 day
            score += 5
        if age_seconds > 604800:     # 1 week
            score += 10

    # --------------------------------
    # Normalize Score (0–100)
    # --------------------------------
    score = max(0, min(100, score))

    # --------------------------------
    # Assign Trust Level
    # --------------------------------
    if score >= 70:
        level = "HIGH"
    elif score >= 40:
        level = "MEDIUM"
    else:
        level = "LOW"

    event.trust_score = score
    event.trust_level = level
    event.risk_flags = risk_flags

    return event
