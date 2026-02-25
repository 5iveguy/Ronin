import json
import os

USERS_FILE = "users.json"


def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_user(username):
    users = load_users()
    return users.get(username)


def require_role(username, required_role):
    user = get_user(username)

    if not user:
        raise PermissionError("User not found.")

    if user.get("role") != required_role:
        raise PermissionError("Insufficient privileges.")
