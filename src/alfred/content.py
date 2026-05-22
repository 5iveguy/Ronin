"""
content.py — Alfred v1 content pipeline tracking.

Manages content projects (series/shows) and content tasks (individual pieces).

Commands: content-add, content-list, content-today, content-update,
          content-project-add, content-project-list
"""

import sqlite3
from datetime import date


VALID_STATUSES = {"idea", "scripted", "filmed", "edited", "scheduled", "published"}

VALID_TYPES = {
    "video", "short", "post", "script", "thumbnail", "audio", "graphic", "other"
}

VALID_AREAS = {
    "alfred", "basketball", "noah-knight", "ronin", "learning", "ops"
}


def ask(prompt_text: str, default: str = "") -> str:
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


# --- Content projects (series / shows) ---

def add_content_project(conn: sqlite3.Connection) -> None:
    """Add a new content series or show."""
    print("=== Add Content Project ===")

    title = ask("Title (e.g., Basketball Breakdowns, Noah Knight S1)")
    if not title:
        print("Title is required.")
        return

    print(f"Areas: {', '.join(sorted(VALID_AREAS))}")
    area = ask("Area", "basketball")
    platform = ask("Platform (YouTube, TikTok, etc.)", "YouTube")
    description = ask("Description", "")
    notes = ask("Notes", "")

    conn.execute(
        """
        INSERT INTO content_projects (title, area, platform, status, description, notes)
        VALUES (?, ?, ?, 'active', ?, ?)
        """,
        (title, area or None, platform or None, description or None, notes or None),
    )
    conn.commit()
    print(f"Content project '{title}' added.")


def list_content_projects(conn: sqlite3.Connection) -> None:
    """List active content projects."""
    cursor = conn.execute(
        """
        SELECT id, title, area, platform, status
        FROM content_projects
        WHERE status != 'done'
        ORDER BY area ASC, title ASC
        """
    )
    rows = cursor.fetchall()

    if not rows:
        print("No active content projects.")
        return

    print("=== Content Projects ===")
    for row in rows:
        platform = f" | {row['platform']}" if row["platform"] else ""
        print(f"  [{row['id']}] {row['title']} ({row['area']}){platform} — {row['status']}")


# --- Content tasks (individual pieces / episodes) ---

def add_content_task(conn: sqlite3.Connection) -> None:
    """Add a new content piece or episode."""
    print("=== Add Content Task ===")

    title = ask("Title (piece or episode name)")
    if not title:
        print("Title is required.")
        return

    print(f"Types: {', '.join(sorted(VALID_TYPES))}")
    content_type = ask("Type", "video")

    print(f"Statuses: {', '.join(sorted(VALID_STATUSES))}")
    status = ask("Status", "idea")
    if status not in VALID_STATUSES:
        print(f"Warning: '{status}' is not a standard status. Saving anyway.")

    due_date = ask("Due date (YYYY-MM-DD, blank for none)", "")
    notes = ask("Notes", "")

    # Optional: link to a content project
    project_id: int | None = None
    list_content_projects(conn)
    project_input = ask("Content project ID (blank for none)", "")
    if project_input.isdigit():
        project_id = int(project_input)

    conn.execute(
        """
        INSERT INTO content_tasks
            (content_project_id, title, type, status, due_date, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            project_id,
            title,
            content_type or None,
            status,
            due_date or None,
            notes or None,
        ),
    )
    conn.commit()
    print(f"Content task '{title}' added.")


def list_content_tasks(
    conn: sqlite3.Connection,
    status: str | None = None,
    area: str | None = None,
) -> None:
    """List content tasks, optionally filtered."""
    query = """
        SELECT ct.id, ct.title, ct.type, ct.status, ct.due_date,
               cp.title as project_title, cp.area
        FROM content_tasks ct
        LEFT JOIN content_projects cp ON ct.content_project_id = cp.id
        WHERE 1=1
    """
    params: list = []

    if status:
        query += " AND ct.status = ?"
        params.append(status)
    else:
        query += " AND ct.status != 'published'"

    if area:
        query += " AND cp.area = ?"
        params.append(area)

    query += " ORDER BY ct.due_date ASC NULLS LAST, ct.created_at ASC"

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No content tasks found.")
        return

    print("=== Content Tasks ===")
    for row in rows:
        due = f" | due {row['due_date']}" if row["due_date"] else ""
        project = f" [{row['project_title']}]" if row["project_title"] else ""
        content_type = f" ({row['type']})" if row["type"] else ""
        print(
            f"  [{row['id']}] {row['title']}{content_type}"
            f" — {row['status']}{due}{project}"
        )


def content_today(conn: sqlite3.Connection) -> None:
    """Show content tasks due today or overdue."""
    today = date.today().strftime("%Y-%m-%d")

    cursor = conn.execute(
        """
        SELECT ct.id, ct.title, ct.type, ct.status, ct.due_date,
               cp.title as project_title, cp.area
        FROM content_tasks ct
        LEFT JOIN content_projects cp ON ct.content_project_id = cp.id
        WHERE ct.status NOT IN ('published')
          AND ct.due_date IS NOT NULL
          AND ct.due_date <= ?
        ORDER BY ct.due_date ASC, ct.created_at ASC
        """,
        (today,),
    )
    rows = cursor.fetchall()

    if not rows:
        print("No content due today.")
        return

    print(f"=== Content Due Today ({today}) ===")
    for row in rows:
        overdue = " [OVERDUE]" if row["due_date"] < today else ""
        project = f" [{row['project_title']}]" if row["project_title"] else ""
        content_type = f" ({row['type']})" if row["type"] else ""
        print(
            f"  [{row['id']}] {row['title']}{content_type}"
            f" — {row['status']}{overdue}{project}"
        )


def update_content_task(conn: sqlite3.Connection, task_id: int) -> None:
    """Interactively update a content task's status, due date, or notes."""
    cursor = conn.execute(
        "SELECT id, title, status, due_date, notes FROM content_tasks WHERE id = ?",
        (task_id,),
    )
    row = cursor.fetchone()
    if not row:
        print(f"Content task {task_id} not found.")
        return

    print(f"=== Update Content Task: [{row['id']}] {row['title']} ===")
    print(f"Statuses: {', '.join(sorted(VALID_STATUSES))}")

    new_status = ask("Status", row["status"])
    new_due = ask("Due date (YYYY-MM-DD)", row["due_date"] or "")
    new_notes = ask("Notes", row["notes"] or "")

    published_date = None
    if new_status == "published":
        published_date = date.today().strftime("%Y-%m-%d")

    conn.execute(
        """
        UPDATE content_tasks
        SET status = ?, due_date = ?, notes = ?,
            published_date = COALESCE(?, published_date),
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            new_status,
            new_due or None,
            new_notes or None,
            published_date,
            task_id,
        ),
    )
    conn.commit()
    print("Content task updated.")
