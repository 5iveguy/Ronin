import os
import hashlib
import argparse
import json

from storage.alerts import log_event
from security.policy import enforce_policy
from notifications.dispatcher import dispatch_notification


BASELINE_FILE = "storage/data/baseline.json"


# ============================================================
# EVENT OBJECT
# ============================================================
class RoninEvent:
    def __init__(self):
        self.file_path = None
        self.file_hash = None
        self.hash_match = None
        self.exists = None
        self.trust_score = None
        self.trust_level = None
        self.risk_flags = []
        self.policy_action = None
        self.policy_reason = None


# ============================================================
# BASELINE STORAGE
# ============================================================
def load_baseline():
    if not os.path.exists(BASELINE_FILE):
        return {}
    try:
        with open(BASELINE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def save_baseline(data):
    os.makedirs(os.path.dirname(BASELINE_FILE), exist_ok=True)
    with open(BASELINE_FILE, "w") as f:
        json.dump(data, f, indent=4)


# ============================================================
# HASH CALCULATION
# ============================================================
def calculate_hash(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


# ============================================================
# TRUST LOGIC
# ============================================================
def determine_trust(score):
    if score >= 80:
        return "HIGH"
    elif score >= 50:
        return "MEDIUM"
    else:
        return "LOW"


# ============================================================
# MAIN PIPELINE
# ============================================================
def run_pipeline(file_path):
    event = RoninEvent()
    event.file_path = file_path

    # 1️⃣ File existence check
    if not os.path.exists(file_path):
        event.exists = False
        event.trust_score = 0
        event.trust_level = "CRITICAL"
        event.risk_flags.append("File does not exist")

        decision = enforce_policy(event)
        event.policy_action = decision["action"]
        event.policy_reason = decision["reason"]

        dispatch_notification(event)
        log_event(event)
        return event

    event.exists = True

    # 2️⃣ Hash calculation
    event.file_hash = calculate_hash(file_path)

    # 3️⃣ Baseline check
    baseline_data = load_baseline()
    stored_hash = baseline_data.get(file_path)

    if stored_hash is not None:
        if event.file_hash == stored_hash:
            event.hash_match = True
        else:
            event.hash_match = False
            event.risk_flags.append("Baseline hash mismatch")
    else:
        event.hash_match = None

    # 4️⃣ Scoring
    score = 100
    if event.hash_match is False:
        score -= 50

    event.trust_score = score
    event.trust_level = determine_trust(score)

    # 5️⃣ Auto baseline (first HIGH trust scan)
    if stored_hash is None and event.trust_level == "HIGH":
        baseline_data[file_path] = event.file_hash
        save_baseline(baseline_data)
        print("[BASELINE CREATED]")
        print("File:", file_path)
        print("Hash:", event.file_hash)
        print()

    # 6️⃣ Policy enforcement
    decision = enforce_policy(event)

    if event.hash_match is False:
        event.policy_action = "REVIEW_REQUIRED"
        event.policy_reason = "Baseline mismatch — human approval required"
    else:
        event.policy_action = decision["action"]
        event.policy_reason = decision["reason"]

    dispatch_notification(event)
    log_event(event)

    return event


# ============================================================
# APPROVE COMMAND
# ============================================================
def approve_file(file_path, force=False):
    if not os.path.exists(file_path):
        print("File does not exist.")
        return

    baseline_data = load_baseline()
    current_hash = calculate_hash(file_path)
    stored_hash = baseline_data.get(file_path)

    print("----- BASELINE REVIEW -----")
    print("File:", file_path)
    print()

    print("Stored Hash:")
    print(stored_hash)
    print()

    print("Current Hash:")
    print(current_hash)
    print()

    if stored_hash == current_hash:
        print("No mismatch detected. Baseline unchanged.")
        return

    if not force:
        print("Mismatch detected.")
        print("Approval requires --force flag.")
        return

    baseline_data[file_path] = current_hash
    save_baseline(baseline_data)

    print("[BASELINE UPDATED]")
    print("File:", file_path)
    print("New Hash:", current_hash)


# ============================================================
# STATUS COMMAND
# ============================================================
def show_status():
    baseline_data = load_baseline()

    print("===== RONIN STATUS =====\n")

    if not baseline_data:
        print("No baselines stored.")
        return

    print(f"Baselined Files: {len(baseline_data)}\n")

    for path, file_hash in baseline_data.items():
        print(f"- {path}")
        print(f"  Hash: {file_hash[:12]}...")
        print()


# ============================================================
# CLI ENTRY POINT
# ============================================================
def main():
    parser = argparse.ArgumentParser(description="Ronin Integrity Engine")
    subparsers = parser.add_subparsers(dest="command")

    # Scan
    scan_parser = subparsers.add_parser("scan", help="Scan a file")
    scan_parser.add_argument("file_path")

    # Approve
    approve_parser = subparsers.add_parser("approve", help="Approve file baseline")
    approve_parser.add_argument("file_path")
    approve_parser.add_argument("--force", action="store_true")

    # Status
    subparsers.add_parser("status", help="Show Ronin status")

    args = parser.parse_args()

    if args.command == "scan":
        print("Ronin manual scan initiated...\n")
        result = run_pipeline(args.file_path)

        print("----- RESULT -----")
        print("File:", result.file_path)
        print("Exists:", result.exists)
        print("Trust Score:", result.trust_score)
        print("Trust Level:", result.trust_level)
        print("Policy Action:", result.policy_action)
        print("Policy Reason:", result.policy_reason)

    elif args.command == "approve":
        approve_file(args.file_path, force=args.force)

    elif args.command == "status":
        show_status()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
