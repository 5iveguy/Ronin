"""
ronin.py — Alfred v1 RONIN upgrade tracking.

Alfred tracks RONIN improvement ideas and upgrade work.
Alfred does NOT control or call into RONIN internals in v1.
This is a tracker, not a controller.

Commands: ronin-add, ronin-list, ronin-update, ronin-done
"""

import sqlite3
from datetime import date


VALID_PRIORITIES = {"high", "medium", "low"}

VALID_STATUSES = {"idea", "planned", "in-progress", "done"}

VALID_AREAS = {
    "detection",
    "scoring",
    "automation",
    "hardening",
    "reporting",
    "networking",
    "general",
}

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def ask(prompt_text: str, default: str = "") -> str:
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


def add_ronin_upgrade(conn: sqlite3.Connection) -> None:
    """Log a new RONIN upgrade idea or planned improvement."""
    print("=== Add RONIN Upgrade ===")

    title = ask("Title (short description of the upgrade)")
    if not title:
        print("Title is required.")
        return

    print(f"Areas: {', '.join(sorted(VALID_AREAS))}")
    area = ask("Area", "general")
    if area not in VALID_AREAS:
        print(f"Warning: '{area}' is not a standard area. Saving anyway.")

    print(f"Priorities: {', '.join(sorted(VALID_PRIORITIES))}")
    priority = ask("Priority", "medium")
    if priority not in VALID_PRIORITIES:
        print(f"Warning: '{priority}' is not a standard priority. Saving 'medium'.")
        priority = "medium"

    print(f"Statuses: {', '.join(sorted(VALID_STATUSES))}")
    status = ask("Status", "idea")
    if status not in VALID_STATUSES:
        status = "idea"

    next_action = ask("Next action (what to do next on this)", "")
    notes = ask("Notes", "")

    conn.execute(
        """
        INSERT INTO ronin_upgrades
            (area, title, priority, status, next_action, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            area or None,
            title,
            priority,
            status,
            next_action or None,
            notes or None,
        ),
    )
    conn.commit()
    print(f"RONIN upgrade logged: {title}")


def list_ronin_upgrades(
    conn: sqlite3.Connection,
    area: str | None = None,
    status: str | None = None,
    priority: str | None = None,
) -> None:
    """
    List RONIN upgrades.
    Default: show all non-done items, sorted by priority then area.
    """
    query = """
        SELECT id, area, title, priority, status, next_action
        FROM ronin_upgrades
        WHERE 1=1
    """
    params: list = []

    if status:
        query += " AND status = ?"
        params.append(status)
    else:
        query += " AND status != 'done'"

    if area:
        query += " AND area = ?"
        params.append(area)

    if priority:
        query += " AND priority = ?"
        params.append(priority)

    query += " ORDER BY area ASC, created_at ASC"

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No RONIN upgrades found.")
        return

    # Sort by priority in Python for clean display
    sorted_rows = sorted(rows, key=lambda r: PRIORITY_ORDER.get(r["priority"], 9))

    print("=== RONIN Upgrades ===")
    current_priority = None
    for row in sorted_rows:
        if row["priority"] != current_priority:
            current_priority = row["priority"]
            print(f"\n  [{current_priority.upper()}]")
        area_tag = f" ({row['area']})" if row["area"] else ""
        status_tag = f" [{row['status']}]" if row["status"] != "idea" else ""
        next_action = f"\n       → {row['next_action']}" if row["next_action"] else ""
        print(f"    [{row['id']}] {row['title']}{area_tag}{status_tag}{next_action}")


def update_ronin_upgrade(conn: sqlite3.Connection, upgrade_id: int) -> None:
    """Interactively update a RONIN upgrade's status, priority, or notes."""
    cursor = conn.execute(
        """
        SELECT id, title, area, priority, status, next_action, notes
        FROM ronin_upgrades WHERE id = ?
        """,
        (upgrade_id,),
    )
    row = cursor.fetchone()
    if not row:
        print(f"RONIN upgrade {upgrade_id} not found.")
        return

    print(f"=== Update RONIN Upgrade: [{row['id']}] {row['title']} ===")
    print(f"Priorities: {', '.join(sorted(VALID_PRIORITIES))}")
    print(f"Statuses: {', '.join(sorted(VALID_STATUSES))}")

    new_priority = ask("Priority", row["priority"])
    new_status = ask("Status", row["status"])
    new_next_action = ask("Next action", row["next_action"] or "")
    new_notes = ask("Notes", row["notes"] or "")

    conn.execute(
        """
        UPDATE ronin_upgrades
        SET priority = ?, status = ?, next_action = ?, notes = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            new_priority,
            new_status,
            new_next_action or None,
            new_notes or None,
            upgrade_id,
        ),
    )
    conn.commit()
    print("RONIN upgrade updated.")


def done_ronin_upgrade(conn: sqlite3.Connection, upgrade_id: int) -> None:
    """Mark a RONIN upgrade as done."""
    cursor = conn.execute(
        "SELECT title FROM ronin_upgrades WHERE id = ?", (upgrade_id,)
    )
    row = cursor.fetchone()
    if not row:
        print(f"RONIN upgrade {upgrade_id} not found.")
        return

    conn.execute(
        """
        UPDATE ronin_upgrades
        SET status = 'done', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (upgrade_id,),
    )
    conn.commit()
    print(f"Done: {row['title']}")
