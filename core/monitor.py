import os
import time
import subprocess

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from core.main import run_pipeline
from security.identity import enforce_identity
from security.integrity import inspect_download


# --------------------------------------------------
# DIRECTORY TO WATCH
# --------------------------------------------------
WATCH_DIRECTORY = os.path.expanduser("~/Downloads")


# --------------------------------------------------
# EVENT HANDLER
# --------------------------------------------------
class RoninHandler(FileSystemEventHandler):

    def __init__(self):
        super().__init__()
        self.processed = set()

    # -------------------------
    # Ignore temp / hidden files
    # -------------------------
    def should_ignore(self, file_path):
        name = os.path.basename(file_path)

        if name.startswith("."):
            return True

        if name.endswith(".tmp") or name.endswith(".swp"):
            return True

        return False

    # -------------------------
    # NEW FILE DETECTED
    # -------------------------
    def on_created(self, event):

        if event.is_directory:
            return

        file_path = event.src_path

        if self.should_ignore(file_path):
            return

        # ---- quarantine BEFORE execution ----
        if not inspect_download(file_path):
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

            if result.policy_action in [
                "ALERT",
                "QUARANTINE",
                "BLOCK"
            ]:
                self.notify(
                    "Ronin Security Alert",
                    f"{result.policy_action}: "
                    f"{os.path.basename(file_path)}"
                )

        except Exception as e:
            print(f"[ERROR] Monitor failure: {e}")

    # -------------------------
    # FILE MODIFIED
    # -------------------------
    def on_modified(self, event):

        if event.is_directory:
            return

        file_path = event.src_path

        if self.should_ignore(file_path):
            return

        # allow write completion
        time.sleep(0.5)

        print(f"[MONITOR] File modified: {file_path}")

        try:
            result = run_pipeline(file_path)

            print(
                f"[RONIN] (MODIFIED) "
                f"Score: {result.trust_score} | "
                f"Level: {result.trust_level} | "
                f"Action: {result.policy_action}"
            )

            if result.policy_action in [
                "ALERT",
                "QUARANTINE",
                "BLOCK",
                "REVIEW_REQUIRED"
            ]:
                self.notify(
                    "Ronin Integrity Alert",
                    f"Modified: {os.path.basename(file_path)}"
                )

        except Exception as e:
            print(f"[ERROR] Modification handling failed: {e}")

    # -------------------------
    # DESKTOP NOTIFICATION
    # -------------------------
    def notify(self, title, message):
        try:
            subprocess.run([
                "notify-send",
                title,
                message
            ])
        except Exception:
            pass


# --------------------------------------------------
# MONITOR START
# --------------------------------------------------
def start_monitor():

    enforce_identity()
    os.makedirs(WATCH_DIRECTORY, exist_ok=True)

    print("=" * 50)
    print("RONIN BACKGROUND MONITOR ACTIVE")
    print(f"Watching: {WATCH_DIRECTORY}")
    print("=" * 50)

    event_handler = RoninHandler()
    observer = Observer()

    observer.schedule(
        event_handler,
        WATCH_DIRECTORY,
        recursive=False
    )

    observer.start()

    try:
        while True:
            time.sleep(5)

    except KeyboardInterrupt:
        print("\n[RONIN] Monitor stopped safely.")
        observer.stop()

    observer.join()


# --------------------------------------------------
if __name__ == "__main__":
    start_monitor()
