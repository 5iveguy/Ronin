import time
import os

HEARTBEAT_FILE = "/tmp/ronin_heartbeat"


def beat():
    """
    Update heartbeat timestamp.
    Used to detect frozen or dead monitor.
    """
    try:
        with open(HEARTBEAT_FILE, "w") as f:
            f.write(str(time.time()))
    except Exception as e:
        print(f"[RONIN] Heartbeat failed: {e}")
