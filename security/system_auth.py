import getpass


AUTHORIZED_SYSTEM_USERS = ["admin"]  # change if needed


def enforce_system_user():
    current_user = getpass.getuser()

    if current_user not in AUTHORIZED_SYSTEM_USERS:
        raise PermissionError(
            f"Unauthorized system user: {current_user}"
        )
