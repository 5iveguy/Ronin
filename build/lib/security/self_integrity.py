import hashlib
import os
import json

BASELINE_FILE = "security/ronin_baseline.json"


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(4096):
            h.update(chunk)
    return h.hexdigest()


def build_baseline():
    baseline = {}

    for root, _, files in os.walk("."):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                baseline[path] = hash_file(path)

    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=2)


def verify_integrity():
    if not os.path.exists(BASELINE_FILE):
        build_baseline()
        return True

    with open(BASELINE_FILE, "r") as f:
        baseline = json.load(f)

    for path, expected in baseline.items():
        if os.path.exists(path):
            current = hash_file(path)
            if current != expected:
                raise PermissionError(f"Tampering detected in {path}")

    return True

