from security.quarantine import quarantine_file


def dispatch_notification(event):
    action = event.policy_action

    if action == "BLOCK":
        print(f"[NOTIFY] BLOCK triggered for {event.file_path}")

    elif action == "QUARANTINE":
        print(f"[NOTIFY] QUARANTINE triggered for {event.file_path}")

        try:
            new_path = quarantine_file(event)
            print(f"[ENFORCE] File moved to {new_path}")
        except Exception as e:
            print(f"[ERROR] Quarantine failed: {e}")

    elif action == "ALERT":
        print(f"[NOTIFY] ALERT triggered for {event.file_path}")

    else:
        # ALLOW
        pass
