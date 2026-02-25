# notifications/dispatcher.py

def dispatch_notification(event):
    """
    Routes notification based on policy action.
    """

    action = event.policy_action

    if not action:
        return  # Nothing to dispatch

    if action == "BLOCK":
        print(f"[NOTIFY] BLOCK triggered for {event.file_path}")

    elif action == "QUARANTINE":
        print(f"[NOTIFY] QUARANTINE triggered for {event.file_path}")

    elif action == "ALERT":
        print(f"[NOTIFY] ALERT triggered for {event.file_path}")

    elif action == "ALLOW":
        # No notification needed
        pass

    else:
        print(f"[NOTIFY] Unknown action '{action}' for {event.file_path}")
