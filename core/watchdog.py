import time
from core.heartbeat import beat


def start_watchdog():
    """
    Continuous heartbeat updater.
    Runs alongside monitor.
    """

    while True:
        try:
            beat()
        except Exception as e:
            print(f"[RONIN] Watchdog error: {e}")

        time.sleep(5)


if __name__ == "__main__":
    start_watchdog()
