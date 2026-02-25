import os
import sys
import signal
import time
from core.monitor import start_monitor

PID_FILE = "ronin.pid"


def write_pid():
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))


def remove_pid():
    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)


def signal_handler(sig, frame):
    print("\n[RONIN] Daemon stopping safely...")
    remove_pid()
    sys.exit(0)


def run():
    if os.path.exists(PID_FILE):
        print("[RONIN] Daemon already running.")
        return

    print("[RONIN] Starting daemon mode...")
    write_pid()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        start_monitor()
    finally:
        remove_pid()


if __name__ == "__main__":
    run()
