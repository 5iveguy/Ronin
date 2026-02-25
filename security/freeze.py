import time
import subprocess

FROZEN = False


def alert_user(message):
    """
    Send desktop alert safely.
    """
    try:
        subprocess.run([
            "notify-send",
            "RONIN FREEZE",
            message
        ])
    except Exception:
        pass


def freeze(reason="Security event detected"):
    """
    Pause Ronin safely instead of crashing.
    """
    global FROZEN

    if FROZEN:
        return

    FROZEN = True

    print("\n" + "=" * 50)
    print("[RONIN] SYSTEM FROZEN")
    print(f"Reason: {reason}")
    print("Monitoring paused.")
    print("Press CTRL+C after investigation.")
    print("=" * 50)

    alert_user(reason)

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n[RONIN] Manual unlock acknowledged.")
        FROZEN = False
