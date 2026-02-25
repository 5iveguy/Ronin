import os
import shutil
import time
import subprocess


FREEZE_FLAG = "security/.ronin_freeze"


def backup_file(path):
    """
    Save safe copy before lockdown.
    """
    if not os.path.exists(path):
        return

    os.makedirs("security/backups", exist_ok=True)

    name = os.path.basename(path)
    timestamp = int(time.time())

    backup_path = f"security/backups/{name}.{timestamp}.bak"

    shutil.copy2(path, backup_path)

    print(f"[RONIN] Backup saved -> {backup_path}")


def freeze_system(reason, file_path=None):
    """
    Freeze monitoring safely.
    """

    print("\n[RONIN FREEZE]")
    print(reason)

    # mark frozen state
    with open(FREEZE_FLAG, "w") as f:
        f.write(reason)

    if file_path:
        backup_file(file_path)

    try:
        subprocess.run([
            "notify-send",
            "RONIN SECURITY FREEZE",
            reason
        ])
    except Exception:
        pass

    print("[RONIN] Monitoring paused.")
    print("[RONIN] Waiting for operator action...")

    # wait safely
    while os.path.exists(FREEZE_FLAG):
        time.sleep(3)


def unfreeze():
    if os.path.exists(FREEZE_FLAG):
        os.remove(FREEZE_FLAG)
        print("[RONIN] System unfrozen.")
