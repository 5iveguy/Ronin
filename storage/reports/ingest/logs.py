# ingest/logs.py

import json
import os

def load_logs(path):
    events = []

    if os.path.isdir(path):
        files = [os.path.join(path, f) for f in os.listdir(path)]
    else:
        files = [path]

    for file_path in files:
        if not os.path.isfile(file_path):
            continue

        with open(file_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    print("[WARN] Skipping bad log line:", line)

    return events

