import os
import hashlib
import getpass

KEY_PATH = os.path.expanduser("~/.ronin/ronin.key")
FINGERPRINT_PATH = os.path.expanduser("~/.ronin/fingerprint")
AUTHORIZED_USER = "admin"


def enforce_identity():
    # 1. Enforce correct Linux user
    current_user = getpass.getuser()
    if current_user != AUTHORIZED_USER:
        raise PermissionError(f"Unauthorized system user: {current_user}")

    # 2. Ensure key exists
    if not os.path.exists(KEY_PATH):
        raise PermissionError("Cryptographic key not found.")

    # 3. Compute fingerprint
    with open(KEY_PATH, "rb") as f:
        key_data = f.read()

    fingerprint = hashlib.sha256(key_data).hexdigest()

    # 4. First run — store fingerprint
    if not os.path.exists(FINGERPRINT_PATH):
        with open(FINGERPRINT_PATH, "w") as f:
            f.write(fingerprint)
        return

    # 5. Verify fingerprint
    with open(FINGERPRINT_PATH, "r") as f:
        expected = f.read().strip()

    if fingerprint != expected:
        raise PermissionError("Cryptographic identity mismatch.")
