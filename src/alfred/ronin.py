"""
ronin.py — Alfred v1 RONIN upgrade tracking.

RONIN already had its own priority system (high/medium/low + PRIORITY_ORDER).
This version migrates that to the system-wide priority (critical/high/medium/low)
and adds pinned support.

Commands: ronin-add, ronin-list, ronin-show, ronin-update, ronin-done, ronin-delete
"""

import sqlite3

from .helpers import (
    ask, ask_clearable, ask_area, ask_tags, ask_multiline,
    ask_priority, ask_pinned, format_tags, format_tags_display,
    record_hash, confirm_delete, print_summary, PRIORITY_ORDER,
)

VALID_STATUSES = {"idea", "planned", "in-progress", "done"}

RONIN_AREAS         = {"detection", "scoring", "automation", "hardening", "reporting", "networking", "general"}
RONIN_AREAS_DISPLAY = ", ".join(sorted(RONIN_AREAS))


def _ask_ronin_area(current: str = "general") -> str:
    import difflib
    print(f"  RONIN areas : {RONIN_AREAS_DISPLAY}")
    raw = input(f"  Area [{current}]: ").strip()
    if not raw:
        return current
    if raw == "-":
        return ""
    tokens = raw.split()
    if len(tokens) > 1:
        print(f"  ⚠  Primary area must be ONE slug. You typed: '{raw}'")
        print(f"  If you want extra labels, use Tags.")
        retry = input(f"  Area [{current}]: ").strip()
        if not retry:
            return current
        if retry == "-":
            return ""
        raw = retry
        if len(raw.split()) > 1:
            print(f"  Still multiple words — keeping '{current}'.")
            return current
    if raw not in RONIN_AREAS:
        print(f"  Note: '{raw}' is not a standard RONIN area. Saving as-is.")
    return raw


def add_ronin_upgrade(conn: sqlite3.Connection) -> None:
    print("=== Add RONIN Upgrade ===")
    title = ask("Title (short description of the upgrade)")
    if not title:
        print("Title is required.")
        return
    area        = _ask_ronin_area("general")
    tags        = ask_tags("")
    priority    = ask_priority("medium")
    pinned      = ask_pinned(False)
    print(f"  Statuses: {', '.join(sorted(VALID_STATUSES))}")
    status      = ask("  Status", "idea")
    if status not in VALID_STATUSES:
        status = "idea"
    next_action = ask("Next action", "")
    notes       = ask_multiline("Notes")
    conn.execute(
        """INSERT INTO ronin_upgrades
           (area, tags, title, priority, pinned, status, next_action, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (area or None, tags or None, title, priority,
         1 if pinned else 0, status, next_action or None, notes or None),
    )
    conn.commit()
    print(f"RONIN upgrade logged: {title}")


def list_ronin_upgrades(
    conn: sqlite3.Connection,
    area: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    tag: str | None = None,
) -> None:
    """Pinned first, then by priority, grouped within those bands."""
    query = "SELECT id, area, tags, title, priority, pinned, status, next_action FROM ronin_upgrades WHERE 1=1"
    params: list = []
    if status:
        query += " AND status=?"
        params.append(status)
    else:
        query += " AND status != 'done'"
    if area:
        query += " AND area=?"
        params.append(area)
    if priority:
        query += " AND priority=?"
        params.append(priority)
    if tag:
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")
    query += " AND is_deleted=0"
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No RONIN upgrades found.")
        return
    rows = sorted(rows, key=lambda r: (
        0 if r["pinned"] else 1,
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
        (r["area"] or ""),
    ))
    print("=== RONIN Upgrades ===")
    for row in rows:
        delegated, tags_disp = format_tags_display(row["tags"])
        delegate   = "⚙ " if delegated else ""
        pin_tag    = " 📌" if row["pinned"] else ""
        pri_tag    = f" [{row['priority']}]"
        area_str   = row["area"] or ""
        area_inner = f"{area_str} +{tags_disp}" if tags_disp else area_str
        area_tag   = f" ({area_inner})" if area_inner else ""
        status_tag = f" [{row['status']}]" if row["status"] != "idea" else ""
        next_tag   = f"\n       → {row['next_action']}" if row["next_action"] else ""
        print(f"  {delegate}[{row['id']}]{pin_tag}{pri_tag} {row['title']}{area_tag}{status_tag}{next_tag}")


def show_ronin_upgrade(conn: sqlite3.Connection, upgrade_id: int) -> None:
    row = conn.execute(
        """SELECT id, title, area, tags, priority, pinned, status,
                  next_action, notes, created_at, updated_at
           FROM ronin_upgrades WHERE id=? AND is_deleted=0""",
        (upgrade_id,),
    ).fetchone()
    if not row:
        print(f"RONIN upgrade {upgrade_id} not found.")
        return
    print(f"=== RONIN Upgrade [{row['id']}] ===")
    if row["pinned"]:
        print("  📌 PINNED")
    print(f"  Title       : {row['title']}")
    print(f"  Area        : {row['area'] or '—'}")
    if format_tags(row["tags"]):
        print(f"  Tags        : {format_tags(row['tags'])}")
    print(f"  Priority    : {row['priority'] or 'medium'}")
    print(f"  Status      : {row['status']}")
    if row["next_action"]:
        print(f"  Next action : {row['next_action']}")
    if row["notes"]:
        print(f"\n  Notes:\n{_indent(row['notes'])}")
    fp = record_hash({"id": row["id"], "title": row["title"], "created_at": row["created_at"], "notes": row["notes"]})
    print(f"\n  Created     : {_ts(row['created_at'])}")
    print(f"  Updated     : {_ts(row['updated_at'])}")
    print(f"  Fingerprint : {fp[:24]}…{fp[-8:]}")


def update_ronin_upgrade(conn: sqlite3.Connection, upgrade_id: int) -> None:
    row = conn.execute(
        """SELECT id, title, area, tags, priority, pinned, status, next_action, notes
           FROM ronin_upgrades WHERE id=? AND is_deleted=0""",
        (upgrade_id,),
    ).fetchone()
    if not row:
        print(f"RONIN upgrade {upgrade_id} not found.")
        return
    print(f"=== Update RONIN Upgrade [{row['id']}]: {row['title']} ===")
    print_summary([
        ("Pinned",      "yes" if row["pinned"] else "no"),
        ("Priority",    row["priority"] or "medium"),
        ("Status",      row["status"]),
        ("Area",        row["area"] or ""),
        ("Tags",        format_tags(row["tags"])),
        ("Title",       row["title"]),
        ("Next action", row["next_action"] or ""),
        ("Notes",       row["notes"] or ""),
    ])
    new_pinned      = ask_pinned(bool(row["pinned"]))
    new_priority    = ask_priority(row["priority"] or "medium")
    print(f"  Statuses: {', '.join(sorted(VALID_STATUSES))}")
    new_status      = ask("  Status",      row["status"])
    new_area        = _ask_ronin_area(row["area"] or "general")
    new_tags        = ask_tags(row["tags"] or "")
    new_title       = ask("  Title",       row["title"])
    new_next_action = ask_clearable("  Next action", row["next_action"] or "")
    new_notes = (
        ask_multiline("Notes")
        if ask("  Edit notes? (y/n)", "n").lower() == "y"
        else (row["notes"] or "")
    )
    if not new_title:
        print("  Title cannot be blank. Update cancelled.")
        return
    conn.execute(
        """UPDATE ronin_upgrades
           SET title=?, area=?, tags=?, priority=?, pinned=?, status=?,
               next_action=?, notes=?, updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (new_title, new_area or None, new_tags or None,
         new_priority, 1 if new_pinned else 0, new_status,
         new_next_action or None, new_notes or None, upgrade_id),
    )
    conn.commit()
    print("RONIN upgrade updated.")


def done_ronin_upgrade(conn: sqlite3.Connection, upgrade_id: int) -> None:
    row = conn.execute(
        "SELECT title FROM ronin_upgrades WHERE id=? AND is_deleted=0", (upgrade_id,)
    ).fetchone()
    if not row:
        print(f"RONIN upgrade {upgrade_id} not found.")
        return
    conn.execute(
        "UPDATE ronin_upgrades SET status='done', updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (upgrade_id,),
    )
    conn.commit()
    print(f"Done: {row['title']}")


def delete_ronin_upgrade(conn: sqlite3.Connection, upgrade_id: int) -> None:
    row = conn.execute(
        "SELECT id, title, area, priority, status FROM ronin_upgrades WHERE id=? AND is_deleted=0",
        (upgrade_id,),
    ).fetchone()
    if not row:
        print(f"RONIN upgrade {upgrade_id} not found.")
        return
    print("=== Delete RONIN Upgrade ===")
    area_tag = f" ({row['area']})" if row["area"] else ""
    if not confirm_delete(f"[{row['id']}] {row['title']}{area_tag} [{row['priority']}] — {row['status']}"):
        print("Cancelled.")
        return
    conn.execute(
        "UPDATE ronin_upgrades SET is_deleted=1, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (upgrade_id,),
    )
    conn.commit()
    print(f"RONIN upgrade '{row['title']}' deleted.")


def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + line for line in text.splitlines())

def _ts(v: str | None) -> str:
    return v[:19] if v else "—"
