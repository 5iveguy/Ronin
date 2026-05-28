"""
content.py — Alfred v1 content pipeline tracking.

content_tasks: publishing pipeline items (idea → scripted → filmed → published)

Active commands:
  content-add, content-list, content-show, content-today,
  content-update, content-delete

The content_project-* layer has been deleted. Use project-* for initiative-level
containers. The content_projects DB table is retained for existing linked records
(accessible via LEFT JOIN in list/show queries) but new content tasks are not
assigned to content_projects.
"""

import sqlite3
from datetime import date

from .helpers import (
    ask, ask_clearable, ask_multiline,
    ask_priority, record_hash,
    confirm_delete, print_summary, PRIORITY_ORDER,
)

VALID_STATUSES = {"idea", "scripted", "filmed", "edited", "scheduled", "published"}
VALID_TYPES    = {"video", "short", "post", "script", "thumbnail", "audio", "graphic", "other"}


# ── Content tasks ─────────────────────────────────────────────────────────────

def add_content_task(conn: sqlite3.Connection) -> None:
    print("=== Add Content Task ===")
    title = ask("Title (piece or episode name)")
    if not title:
        print("Title is required.")
        return
    print(f"  Types: {', '.join(sorted(VALID_TYPES))}")
    content_type = ask("Type", "video")
    print(f"  Statuses: {', '.join(sorted(VALID_STATUSES))}")
    status   = ask("Status", "idea")
    priority  = ask_priority("medium")
    scheduled = ask("Scheduled (YYYY-MM-DD, blank for none)", "")
    due_date  = ask("Deadline (YYYY-MM-DD, blank for none)", "")
    notes     = ask_multiline("Notes")
    conn.execute(
        """INSERT INTO content_tasks
           (content_project_id, title, type, status, priority, scheduled, due_date, notes)
           VALUES (NULL, ?, ?, ?, ?, ?, ?, ?)""",
        (title, content_type or None, status, priority, scheduled or None, due_date or None, notes or None),
    )
    conn.commit()
    print(f"Content task '{title}' added.")


def list_content_tasks(
    conn: sqlite3.Connection,
    status: str | None = None,
    area: str | None = None,
    tag: str | None = None,
) -> None:
    """Sorted by priority, then due date."""
    query = """
        SELECT ct.id, ct.title, ct.type, ct.status, ct.priority, ct.due_date,
               cp.title as project_title, cp.area, cp.tags as project_tags
        FROM content_tasks ct
        LEFT JOIN content_projects cp ON ct.content_project_id = cp.id
        WHERE 1=1"""
    params: list = []
    if status:
        query += " AND ct.status=?"
        params.append(status)
    else:
        query += " AND ct.status != 'published'"
    if area:
        query += " AND cp.area=?"
        params.append(area)
    if tag:
        query += " AND cp.tags LIKE ?"
        params.append(f"%{tag}%")
    query += " AND ct.is_deleted=0"
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No content tasks found.")
        return
    rows = sorted(rows, key=lambda r: (
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
        r["due_date"] or "9999",
    ))
    print("=== Content Tasks ===")
    for row in rows:
        pri_tag     = f" [{row['priority']}]" if row["priority"] != "medium" else ""
        due         = f" | due {row['due_date']}" if row["due_date"] else ""
        project_tag = f" [{row['project_title']}]" if row["project_title"] else ""
        type_tag    = f" ({row['type']})" if row["type"] else ""
        print(f"  [{row['id']}]{pri_tag} {row['title']}{type_tag} | {row['status']}{due}{project_tag}")


def show_content_task(conn: sqlite3.Connection, task_id: int) -> None:
    row = conn.execute(
        """SELECT ct.id, ct.title, ct.type, ct.status, ct.priority,
                  ct.scheduled, ct.due_date, ct.published_date, ct.notes,
                  ct.created_at, ct.updated_at,
                  cp.title as project_title, cp.area, cp.tags as project_tags
           FROM content_tasks ct
           LEFT JOIN content_projects cp ON ct.content_project_id = cp.id
           WHERE ct.id=? AND ct.is_deleted=0""",
        (task_id,),
    ).fetchone()
    if not row:
        print(f"Content task {task_id} not found.")
        return
    print(f"=== Content Task [{row['id']}] ===")
    print(f"  Title     : {row['title']}")
    print(f"  Status    : {row['status']}")
    if row["scheduled"]:
        print(f"  Scheduled : {row['scheduled']}")
    if row["due_date"]:
        print(f"  Deadline  : {row['due_date']}")
    print(f"  Type      : {row['type'] or '—'}")
    print(f"  Priority  : {row['priority'] or 'medium'}")
    print(f"  Area      : {row['area'] or '—'}")
    if row["project_title"]:
        print(f"  Project   : {row['project_title']}")
    if row["published_date"]:
        print(f"  Published : {row['published_date']}")
    fp = record_hash({"id": row["id"], "title": row["title"], "status": row["status"], "created_at": row["created_at"], "notes": row["notes"]})
    print(f"\n  Created     : {_ts(row['created_at'])}")
    print(f"  Updated     : {_ts(row['updated_at'])}")
    print(f"  Fingerprint : {fp[:24]}…{fp[-8:]}")
    if row["notes"]:
        print(f"\n  Notes:\n{_indent(row['notes'])}")


def content_today(conn: sqlite3.Connection) -> None:
    today = date.today().strftime("%Y-%m-%d")
    rows = conn.execute(
        """SELECT ct.id, ct.title, ct.type, ct.status, ct.priority, ct.due_date,
                  cp.title as project_title, cp.area
           FROM content_tasks ct
           LEFT JOIN content_projects cp ON ct.content_project_id = cp.id
           WHERE ct.status NOT IN ('published') AND ct.is_deleted=0
             AND ct.due_date IS NOT NULL AND ct.due_date <= ?
           ORDER BY ct.due_date ASC, ct.created_at ASC""",
        (today,),
    ).fetchall()
    if not rows:
        print("No content due today.")
        return
    print(f"=== Content Due Today ({today}) ===")
    for row in rows:
        overdue     = " [OVERDUE]" if row["due_date"] < today else ""
        project_tag = f" [{row['project_title']}]" if row["project_title"] else ""
        type_tag    = f" ({row['type']})" if row["type"] else ""
        pri_tag     = f" [{row['priority']}]" if row["priority"] != "medium" else ""
        print(f"  [{row['id']}]{pri_tag} {row['title']}{type_tag} | {row['status']}{overdue}{project_tag}")


def update_content_task(conn: sqlite3.Connection, task_id: int) -> None:
    row = conn.execute(
        "SELECT id, title, type, status, priority, scheduled, due_date, notes FROM content_tasks WHERE id=? AND is_deleted=0",
        (task_id,),
    ).fetchone()
    if not row:
        print(f"Content task {task_id} not found.")
        return
    print(f"=== Update Content Task [{row['id']}]: {row['title']} ===")
    print_summary([
        ("Priority",  row["priority"] or "medium"),
        ("Status",    row["status"]),
        ("Scheduled", row["scheduled"] or ""),
        ("Deadline",  row["due_date"] or ""),
        ("Type",      row["type"] or ""),
        ("Title",     row["title"]),
        ("Notes",     row["notes"] or ""),
    ])
    new_priority = ask_priority(row["priority"] or "medium")
    print(f"  Statuses: {', '.join(sorted(VALID_STATUSES))}")
    new_status = ask("  Status", row["status"])
    print(f"  Types: {', '.join(sorted(VALID_TYPES))}")
    new_type   = ask("  Type",   row["type"] or "video")
    new_sched  = ask_clearable("  Scheduled (YYYY-MM-DD)", row["scheduled"] or "")
    new_due    = ask_clearable("  Deadline (YYYY-MM-DD)", row["due_date"] or "")
    new_title  = ask("  Title",  row["title"])
    new_notes = (
        ask_multiline("Notes")
        if ask("  Edit notes? (y/n)", "n").lower() == "y"
        else (row["notes"] or "")
    )
    if not new_title:
        print("  Title cannot be blank. Update cancelled.")
        return
    published_date = None
    if new_status == "published":
        published_date = date.today().strftime("%Y-%m-%d")
    conn.execute(
        """UPDATE content_tasks
           SET title=?, type=?, status=?, priority=?, scheduled=?, due_date=?, notes=?,
               published_date=COALESCE(?, published_date), updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (new_title, new_type or None, new_status, new_priority,
         new_sched or None, new_due or None, new_notes or None, published_date, task_id),
    )
    conn.commit()
    print("Content task updated.")


def delete_content_task(conn: sqlite3.Connection, task_id: int) -> None:
    row = conn.execute(
        "SELECT id, title, type, status FROM content_tasks WHERE id=? AND is_deleted=0",
        (task_id,),
    ).fetchone()
    if not row:
        print(f"Content task {task_id} not found.")
        return
    print("=== Delete Content Task ===")
    type_tag = f" ({row['type']})" if row["type"] else ""
    if not confirm_delete(f"[{row['id']}] {row['title']}{type_tag} — {row['status']}"):
        print("Cancelled.")
        return
    conn.execute(
        "UPDATE content_tasks SET is_deleted=1, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (task_id,),
    )
    conn.commit()
    print(f"Content task '{row['title']}' deleted.")


def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + line for line in text.splitlines())

def _ts(v: str | None) -> str:
    return v[:19] if v else "—"
