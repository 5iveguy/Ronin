# core/monitor.py

import os
import time
import subprocess

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from core.main import run_pipeline
from security.identity import enforce_identity


# Directory to monitor
WATCH_DIRECTORY = os.path.expanduser("~/Downloads")


class RoninHandler(FileSystemEventHandler):

    def __init__(self):
        super().__init__()
        self.processed = set()

    def should_ignore(self, file_path):
        """
        Ignore hidden files, swap files, and temporary files.
        """
        name = os.path.basename(file_path)

        if name.startswith("."):
            return True

        if name.endswith(".swp") or name.endswith(".tmp"):
            return True

        return False

    def on_created(self, event):
        if event.is_directory:
            return

        file_path = event.src_path

        if self.should_ignore(file_path):
            return

        if file_path in self.processed:
            return

        self.processed.add(file_path)

        print(f"[MONITOR] New file detected: {file_path}")

        try:
            result = run_pipeline(file_path)

            print(
                f"[RONIN] Score: {result.trust_score} | "
                f"Level: {result.trust_level} | "
                f"Action: {result.policy_action}"
            )

            # Desktop notification for risky actions
            if result.policy_action in ["ALERT", "QUARANTINE", "BLOCK"]:
                try:
                    subprocess.run([
                        "notify-send",
                        "Ronin Security Alert",
                        f"{result.policy_action}: {os.path.basename(file_path)}"
                    ])
                except Exception:
                    pass  # Do not crash monitor on notification failure

        except Exception as e:
            print(f"[ERROR] Monitor failure: {e}")


def start_monitor():
    enforce_identity()

    os.makedirs(WATCH_DIRECTORY, exist_ok=True)

    print("=" * 50)
    print("RONIN BACKGROUND MONITOR ACTIVE")
    print(f"Watching: {WATCH_DIRECTORY}")
    print("=" * 50)

    event_handler = RoninHandler()
    observer = Observer()

    observer.schedule(event_handler, WATCH_DIRECTORY, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(5)

    except KeyboardInterrupt:
        print("\n[RONIN] Monitor stopped safely.")
        observer.stop()

    observer.join()
