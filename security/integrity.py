import hashlib
import os
import json
import shutil
from security.failsafe import freeze_system

# --------------------------------------------------
# PATHS
# --------------------------------------------------
BASELINE_FILE = "security/ronin_baseline.json"
QUARANTINE_DIR = "security/quarantine"


# --------------------------------------------------
# HASHING
# --------------------------------------------------
def hash_file(path):
    """
    Generate SHA256 hash of a file.
    """
    h = hashlib.sha256()

    with open(path, "rb") as f:
        while True:
            chunk = f.read(4096)
            if not chunk:
                break
            h.update(chunk)

    return h.hexdigest()


# --------------------------------------------------
# BASELINE CREATION
# --------------------------------------------------
def build_baseline():
    """
    Build integrity baseline for all Python files.
    """
    baseline = {}

    for root, _, files in os.walk("."):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                baseline[path] = hash_file(path)

    os.makedirs("security", exist_ok=True)

    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=2)

    print("[RONIN] Baseline created.")


# --------------------------------------------------
# QUARANTINE SYSTEM
# --------------------------------------------------
def quarantine_file(path):
    """
    Move suspicious file into quarantine safely.
    """
    if not os.path.exists(path):
        return

    os.makedirs(QUARANTINE_DIR, exist_ok=True)

    name = os.path.basename(path)
    destination = os.path.join(QUARANTINE_DIR, name)

    try:
        shutil.move(path, destination)
        print(f"[RONIN] File quarantined -> {destination}")
    except Exception as e:
        print(f"[RONIN] Quarantine failed: {e}")


# --------------------------------------------------
# INTEGRITY VERIFICATION
# --------------------------------------------------
def verify_integrity():
    """
    Verify source files against stored hashes.
    Freeze system if tampering detected.
    """

    if not os.path.exists(BASELINE_FILE):
        print("[RONIN] No baseline found — building.")
        build_baseline()
        return True

    with open(BASELINE_FILE, "r") as f:
        baseline = json.load(f)

    for path, expected in baseline.items():

        if not os.path.exists(path):
            continue

        current = hash_file(path)

        if current != expected:
            print(f"[RONIN] Tampering detected: {path}")

            quarantine_file(path)

            freeze_system(
                f"Integrity violation detected: {path}",
                file_path=path
            )

            raise PermissionError(
                f"[RONIN] Tampering detected in {path}"
            )

    return True


# --------------------------------------------------
# DOWNLOAD SAFETY CHECK
# --------------------------------------------------
def inspect_download(file_path):
    """
    Pre‑execution protection layer.
    Automatically quarantine risky downloads.
    """

    risky_extensions = [
        ".sh",
        ".exe",
        ".bat",
        ".appimage",
        ".run",
        ".js"
    ]

    _, ext = os.path.splitext(file_path)

    if ext.lower() in risky_extensions:
        print(f"[RONIN] Suspicious download detected: {file_path}")

        quarantine_file(file_path)

        freeze_system(
            f"Suspicious download blocked: {file_path}",
            file_path=file_path
        )

        return False

    return True


# --------------------------------------------------
# APPROVAL SYSTEM
# --------------------------------------------------
def approve_file(path):
    """
    Approve intentional modification.
    Updates baseline hash.
    """

    if not os.path.exists(path):
        print(f"[RONIN] File not found: {path}")
        return

    if not os.path.exists(BASELINE_FILE):
        build_baseline()

    with open(BASELINE_FILE, "r") as f:
        baseline = json.load(f)

    baseline[path] = hash_file(path)

    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=2)

    print(f"[RONIN] Approved: {path}")


def approve_all_changes():
    """
    Approve entire trusted project state.
    """

    baseline = {}

    for root, _, files in os.walk("."):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                baseline[path] = hash_file(path)

    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=2)

    print("[RONIN] All changes approved.")
