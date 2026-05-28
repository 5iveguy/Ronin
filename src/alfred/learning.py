"""
learning.py — Alfred v1 learning tracker.

learning_paths: pinned + priority (pin "Linux Fundamentals" to keep it visible)
learning_items: priority only (individual topics don't need pinning)

Commands:
  learning-path-add, learning-path-list, learning-path-show,
  learning-path-update, learning-path-delete
  learning-add, learning-list, learning-show, learning-today,
  learning-update, learning-start, learning-done, learning-delete
"""

import sqlite3
from datetime import date

from .helpers import (
    ask, ask_clearable, ask_multiline,
    ask_priority, ask_pinned, format_pinned, record_hash,
    confirm_delete, print_summary, PRIORITY_ORDER,
)

VALID_STATUSES = {"todo", "in-progress", "done"}

SUGGESTED_TOPICS = [
    "Linux fundamentals", "Linux administration",
    "Networking (TCP/IP, DNS, routing)", "Firewalls and network security",
    "Security monitoring and log analysis", "Python for security automation",
    "Incident handling", "System hardening",
    "Trust and baseline scoring", "Automation workflows",
]


# ── Learning paths ────────────────────────────────────────────────────────────

def add_learning_path(conn: sqlite3.Connection) -> None:
    print("=== Add Learning Path ===")
    name = ask("Path name (e.g., Linux Fundamentals, Network Security)")
    if not name:
        print("Name is required.")
        return
    priority    = ask_priority("medium")
    pinned      = ask_pinned(False)
    description = ask("Description", "")
    conn.execute(
        "INSERT INTO learning_paths (name, description, status, priority, pinned) VALUES (?, ?, 'active', ?, ?)",
        (name, description or None, priority, 1 if pinned else 0),
    )
    conn.commit()
    print(f"Learning path '{name}' added.")


def list_learning_paths(conn: sqlite3.Connection) -> None:
    """Pinned first, then by priority."""
    rows = conn.execute(
        """SELECT lp.id, lp.name, lp.status, lp.priority, lp.pinned,
                  COUNT(li.id) as total,
                  SUM(CASE WHEN li.status='done' THEN 1 ELSE 0 END) as done_count
           FROM learning_paths lp
           LEFT JOIN learning_items li ON li.path_id=lp.id AND li.is_deleted=0
           WHERE lp.status != 'done' AND lp.is_deleted=0
           GROUP BY lp.id"""
    ).fetchall()
    if not rows:
        print("No active learning paths.")
        return
    rows = sorted(rows, key=lambda r: (
        0 if r["pinned"] else 1,
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
        (r["name"] or "").lower(),
    ))
    print("=== Learning Paths ===")
    for row in rows:
        pin_tag  = " 📌" if row["pinned"] else ""
        pri_tag  = f" [{row['priority']}]" if row["priority"] != "medium" else ""
        progress = f" ({row['done_count']}/{row['total']} done)" if row["total"] else ""
        print(f"  [{row['id']}]{pin_tag}{pri_tag} {row['name']}{progress}")


def show_learning_path(conn: sqlite3.Connection, path_id: int) -> None:
    row = conn.execute(
        """SELECT lp.id, lp.name, lp.description, lp.status, lp.priority, lp.pinned,
                  lp.created_at,
                  COUNT(li.id) as total,
                  SUM(CASE WHEN li.status='done' THEN 1 ELSE 0 END) as done_count
           FROM learning_paths lp
           LEFT JOIN learning_items li ON li.path_id=lp.id AND li.is_deleted=0
           WHERE lp.id=? AND lp.is_deleted=0 GROUP BY lp.id""",
        (path_id,),
    ).fetchone()
    if not row:
        print(f"Learning path {path_id} not found.")
        return
    print(f"=== Learning Path [{row['id']}] ===")
    if row["pinned"]:
        print("  📌 PINNED")
    print(f"  Name     : {row['name']}")
    print(f"  Status   : {row['status']}")
    print(f"  Priority : {row['priority'] or 'medium'}")
    progress = f"{row['done_count']}/{row['total']}" if row["total"] else "0/0"
    print(f"  Progress : {progress} items done")
    if row["description"]:
        print(f"  Desc     : {row['description']}")
    fp = record_hash({"id": row["id"], "name": row["name"], "created_at": row["created_at"]})
    print(f"\n  Created     : {_ts(row['created_at'])}")
    print(f"  Fingerprint : {fp[:24]}…{fp[-8:]}")
    items = conn.execute(
        "SELECT id, topic, status, priority FROM learning_items WHERE path_id=? AND is_deleted=0 ORDER BY status ASC, created_at ASC",
        (path_id,),
    ).fetchall()
    if items:
        print("\n  Items:")
        for item in items:
            pri_tag = f" [{item['priority']}]" if item["priority"] != "medium" else ""
            print(f"    [{item['id']}]{pri_tag} {item['topic']} ({item['status']})")


def update_learning_path(conn: sqlite3.Connection, path_id: int) -> None:
    row = conn.execute(
        "SELECT id, name, description, status, priority, pinned FROM learning_paths WHERE id=? AND is_deleted=0",
        (path_id,),
    ).fetchone()
    if not row:
        print(f"Learning path {path_id} not found.")
        return
    print(f"=== Update Learning Path [{row['id']}]: {row['name']} ===")
    print_summary([
        ("Pinned",      "yes" if row["pinned"] else "no"),
        ("Priority",    row["priority"] or "medium"),
        ("Status",      row["status"]),
        ("Name",        row["name"]),
        ("Description", row["description"] or ""),
    ])
    new_pinned      = ask_pinned(bool(row["pinned"]))
    new_priority    = ask_priority(row["priority"] or "medium")
    new_status      = ask("  Status (active/paused/done)", row["status"])
    new_name        = ask("  Name", row["name"])
    new_description = ask_clearable("  Description", row["description"] or "")
    if not new_name:
        print("  Name cannot be blank. Update cancelled.")
        return
    conn.execute(
        "UPDATE learning_paths SET name=?, description=?, status=?, priority=?, pinned=? WHERE id=?",
        (new_name, new_description or None, new_status, new_priority, 1 if new_pinned else 0, path_id),
    )
    conn.commit()
    print("Learning path updated.")


def delete_learning_path(conn: sqlite3.Connection, path_id: int) -> None:
    row = conn.execute(
        "SELECT id, name, status FROM learning_paths WHERE id=? AND is_deleted=0", (path_id,)
    ).fetchone()
    if not row:
        print(f"Learning path {path_id} not found.")
        return
    print("=== Delete Learning Path ===")
    if not confirm_delete(f"[{row['id']}] {row['name']} — {row['status']}"):
        print("Cancelled.")
        return
    conn.execute("UPDATE learning_paths SET is_deleted=1 WHERE id=?", (path_id,))
    conn.commit()
    print(f"Learning path '{row['name']}' deleted.")


# ── Learning items ────────────────────────────────────────────────────────────

def add_learning_item(conn: sqlite3.Connection) -> None:
    print("=== Add Learning Item ===")
    print("Suggested topics:")
    for t in SUGGESTED_TOPICS:
        print(f"  - {t}")
    print()
    topic = ask("Topic")
    if not topic:
        print("Topic is required.")
        return
    priority     = ask_priority("medium")
    resource_url = ask("Resource URL (blank for none)", "")
    notes        = ask_multiline("Notes")
    path_id: int | None = None
    list_learning_paths(conn)
    p = ask("Learning path ID (blank for none)", "")
    if p.isdigit():
        path_id = int(p)
    conn.execute(
        "INSERT INTO learning_items (path_id, topic, resource_url, status, priority, notes) VALUES (?, ?, ?, 'todo', ?, ?)",
        (path_id, topic, resource_url or None, priority, notes or None),
    )
    conn.commit()
    print(f"Learning item '{topic}' added.")


def list_learning_items(conn: sqlite3.Connection, status: str | None = None) -> None:
    """Sorted by priority within status groups."""
    query = """
        SELECT li.id, li.topic, li.status, li.priority, li.resource_url,
               lp.name as path_name
        FROM learning_items li
        LEFT JOIN learning_paths lp ON li.path_id=lp.id
        WHERE 1=1"""
    params: list = []
    if status:
        query += " AND li.status=?"
        params.append(status)
    else:
        query += " AND li.status != 'done'"
    query += " AND li.is_deleted=0"
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No learning items found.")
        return
    rows = sorted(rows, key=lambda r: (
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
        (r["path_name"] or "").lower(),
    ))
    print("=== Learning Items ===")
    current_path = None
    for row in rows:
        path = row["path_name"] or "No path"
        if path != current_path:
            current_path = path
            print(f"\n  [{path}]")
        pri_tag    = f" [{row['priority']}]" if row["priority"] != "medium" else ""
        status_tag = f" ({row['status']})" if row["status"] != "todo" else ""
        url_tag    = f" → {row['resource_url']}" if row["resource_url"] else ""
        print(f"    [{row['id']}]{pri_tag} {row['topic']}{status_tag}{url_tag}")


def show_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    row = conn.execute(
        """SELECT li.id, li.topic, li.resource_url, li.status, li.priority,
                  li.notes, li.created_at, li.completed_at, lp.name as path_name
           FROM learning_items li
           LEFT JOIN learning_paths lp ON li.path_id=lp.id
           WHERE li.id=? AND li.is_deleted=0""",
        (item_id,),
    ).fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return
    print(f"=== Learning Item [{row['id']}] ===")
    print(f"  Topic    : {row['topic']}")
    print(f"  Status   : {row['status']}")
    print(f"  Priority : {row['priority'] or 'medium'}")
    if row["path_name"]:
        print(f"  Path     : {row['path_name']}")
    if row["resource_url"]:
        print(f"  Resource : {row['resource_url']}")
    fp = record_hash({"id": row["id"], "topic": row["topic"], "status": row["status"], "created_at": row["created_at"], "notes": row["notes"]})
    print(f"\n  Created     : {_ts(row['created_at'])}")
    if row["completed_at"]:
        print(f"  Completed   : {row['completed_at']}")
    print(f"  Fingerprint : {fp[:24]}…{fp[-8:]}")
    if row["notes"]:
        print(f"\n  Notes:\n{_indent(row['notes'])}")


def learning_today(conn: sqlite3.Connection) -> None:
    """Show in-progress items sorted by priority."""
    rows = conn.execute(
        """SELECT li.id, li.topic, li.resource_url, li.priority,
                  lp.name as path_name
           FROM learning_items li
           LEFT JOIN learning_paths lp ON li.path_id=lp.id
           WHERE li.status='in-progress' AND li.is_deleted=0""",
    ).fetchall()
    if not rows:
        rows = conn.execute(
            """SELECT li.id, li.topic, li.resource_url, li.priority,
                      lp.name as path_name
               FROM learning_items li
               LEFT JOIN learning_paths lp ON li.path_id=lp.id
               WHERE li.status='todo' AND li.is_deleted=0
               LIMIT 5""",
        ).fetchall()
        if not rows:
            print("No learning items. Add one with: alfred learning-add")
            return
        print("=== Up Next (todo) ===")
    else:
        print("=== Active Learning ===")
    rows = sorted(rows, key=lambda r: PRIORITY_ORDER.get(r["priority"] or "medium", 2))
    for row in rows:
        path    = f" [{row['path_name']}]" if row["path_name"] else ""
        pri_tag = f" [{row['priority']}]" if row["priority"] != "medium" else ""
        url     = f"\n       → {row['resource_url']}" if row["resource_url"] else ""
        print(f"  [{row['id']}]{pri_tag} {row['topic']}{path}{url}")


def update_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    row = conn.execute(
        "SELECT id, topic, resource_url, status, priority, notes FROM learning_items WHERE id=? AND is_deleted=0",
        (item_id,),
    ).fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return
    print(f"=== Update Learning Item [{row['id']}]: {row['topic']} ===")
    print_summary([
        ("Priority",     row["priority"] or "medium"),
        ("Status",       row["status"]),
        ("Topic",        row["topic"]),
        ("Resource URL", row["resource_url"] or ""),
        ("Notes",        row["notes"] or ""),
    ])
    new_priority = ask_priority(row["priority"] or "medium")
    print(f"  Statuses: {', '.join(sorted(VALID_STATUSES))}")
    new_status = ask("  Status", row["status"])
    new_topic  = ask("  Topic",  row["topic"])
    new_url    = ask_clearable("  Resource URL", row["resource_url"] or "")
    new_notes = (
        ask_multiline("Notes")
        if ask("  Edit notes? (y/n)", "n").lower() == "y"
        else (row["notes"] or "")
    )
    if not new_topic:
        print("  Topic cannot be blank. Update cancelled.")
        return
    completed_at = None
    if new_status == "done" and row["status"] != "done":
        completed_at = date.today().strftime("%Y-%m-%d")
    conn.execute(
        """UPDATE learning_items
           SET topic=?, resource_url=?, status=?, priority=?, notes=?,
               completed_at=COALESCE(completed_at, ?)
           WHERE id=?""",
        (new_topic, new_url or None, new_status, new_priority,
         new_notes or None, completed_at, item_id),
    )
    conn.commit()
    print("Learning item updated.")


def start_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    row = conn.execute(
        "SELECT topic FROM learning_items WHERE id=? AND is_deleted=0", (item_id,)
    ).fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return
    conn.execute("UPDATE learning_items SET status='in-progress' WHERE id=?", (item_id,))
    conn.commit()
    print(f"Started: {row['topic']}")


def done_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    row = conn.execute(
        "SELECT topic FROM learning_items WHERE id=? AND is_deleted=0", (item_id,)
    ).fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return
    conn.execute(
        "UPDATE learning_items SET status='done', completed_at=? WHERE id=?",
        (date.today().strftime("%Y-%m-%d"), item_id),
    )
    conn.commit()
    print(f"Done: {row['topic']}")


def delete_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    row = conn.execute(
        "SELECT id, topic, status FROM learning_items WHERE id=? AND is_deleted=0", (item_id,)
    ).fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return
    print("=== Delete Learning Item ===")
    if not confirm_delete(f"[{row['id']}] {row['topic']} — {row['status']}"):
        print("Cancelled.")
        return
    conn.execute("UPDATE learning_items SET is_deleted=1 WHERE id=?", (item_id,))
    conn.commit()
    print(f"Learning item '{row['topic']}' deleted.")


def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + line for line in text.splitlines())

def _ts(v: str | None) -> str:
    return v[:19] if v else "—"
