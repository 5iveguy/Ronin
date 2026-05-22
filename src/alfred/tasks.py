"""
tasks.py — Alfred v1 task management.

General tasks, optionally tied to a project.

Commands: task-add, task-list, task-done
"""

import sqlite3
from datetime import date


VALID_AREAS = {
    "alfred", "basketball", "noah-knight", "ronin", "learning", "ops"
}


def ask(prompt_text: str, default: str = "") -> str:
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


def add_task(conn: sqlite3.Connection) -> None:
    """Interactively add a new task."""
    print("=== Add Task ===")

    title = ask("Task")
    if not title:
        print("Task title is required.")
        return

    print(f"Areas: {', '.join(sorted(VALID_AREAS))}")
    area = ask("Area", "ops")
    if area not in VALID_AREAS:
        print(f"Warning: '{area}' is not a standard area. Saving anyway.")

    due_date = ask("Due date (YYYY-MM-DD, blank for none)", "")
    notes = ask("Notes", "")

    # Optional project link
    project_id: int | None = None
    project_input = ask("Project ID (blank for none)", "")
    if project_input.isdigit():
        project_id = int(project_input)

    conn.execute(
        """
        INSERT INTO tasks (project_id, title, area, status, due_date, notes)
        VALUES (?, ?, ?, 'open', ?, ?)
        """,
        (
            project_id,
            title,
            area or None,
            due_date or None,
            notes or None,
        ),
    )
    conn.commit()
    print(f"Task added: {title}")


def list_tasks(
    conn: sqlite3.Connection,
    area: str | None = None,
    all_tasks: bool = False,
) -> None:
    """
    List open tasks, optionally filtered by area.
    Shows tasks due today or overdue first, then upcoming, then undated.
    Pass all_tasks=True to include done tasks.
    """
    today = date.today().strftime("%Y-%m-%d")

    query = """
        SELECT t.id, t.title, t.area, t.status, t.due_date,
               p.name as project_name
        FROM tasks t
        LEFT JOIN projects p ON t.project_id = p.id
        WHERE 1=1
    """
    params: list = []

    if not all_tasks:
        query += " AND t.status = 'open'"

    if area:
        query += " AND t.area = ?"
        params.append(area)

    query += """
        ORDER BY
            CASE
                WHEN t.due_date IS NOT NULL AND t.due_date < ? THEN 0
                WHEN t.due_date = ? THEN 1
                WHEN t.due_date IS NOT NULL THEN 2
                ELSE 3
            END,
            t.due_date ASC,
            t.created_at ASC
    """
    params.extend([today, today])

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No tasks found.")
        return

    label = "=== All Tasks ===" if all_tasks else "=== Open Tasks ==="
    print(label)

    for row in rows:
        due = ""
        if row["due_date"]:
            if row["due_date"] < today:
                due = f" [OVERDUE: {row['due_date']}]"
            elif row["due_date"] == today:
                due = f" [TODAY]"
            else:
                due = f" | due {row['due_date']}"

        project = f" ({row['project_name']})" if row["project_name"] else ""
        area_tag = f" [{row['area']}]" if row["area"] else ""
        status_tag = f" ✓" if row["status"] == "done" else ""

        print(f"  [{row['id']}]{status_tag} {row['title']}{area_tag}{project}{due}")


def done_task(conn: sqlite3.Connection, task_id: int) -> None:
    """Mark a task as done."""
    cursor = conn.execute(
        "SELECT title FROM tasks WHERE id = ?", (task_id,)
    )
    row = cursor.fetchone()
    if not row:
        print(f"Task {task_id} not found.")
        return

    today = date.today().strftime("%Y-%m-%d")
    conn.execute(
        "UPDATE tasks SET status = 'done', done_at = ? WHERE id = ?",
        (today, task_id),
    )
    conn.commit()
    print(f"Done: {row['title']}")
