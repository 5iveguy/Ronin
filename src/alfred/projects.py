"""
projects.py — Alfred v1 project tracking.

Commands: project-add, project-list, project-update, project-done
"""

import sqlite3
from datetime import date


VALID_AREAS = {
    "alfred", "basketball", "noah-knight", "ronin", "learning", "ops"
}

VALID_STATUSES = {"active", "paused", "done", "archived"}


def ask(prompt_text: str, default: str = "") -> str:
    """Prompt the user for input with an optional default."""
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


def add_project(conn: sqlite3.Connection) -> None:
    """Interactively add a new project."""
    print("=== Add Project ===")

    name = ask("Name")
    if not name:
        print("Project name is required.")
        return

    print(f"Areas: {', '.join(sorted(VALID_AREAS))}")
    area = ask("Area", "ops")
    if area not in VALID_AREAS:
        print(f"Warning: '{area}' is not a standard area. Saving anyway.")

    description = ask("Description", "")
    notes = ask("Notes", "")

    conn.execute(
        """
        INSERT INTO projects (name, area, status, description, notes)
        VALUES (?, ?, 'active', ?, ?)
        """,
        (name, area or None, description or None, notes or None),
    )
    conn.commit()
    print(f"Project '{name}' added.")


def list_projects(
    conn: sqlite3.Connection,
    status: str | None = None,
    area: str | None = None,
) -> None:
    """List projects, optionally filtered by status or area."""
    query = "SELECT id, name, area, status, description FROM projects WHERE 1=1"
    params: list = []

    if status:
        query += " AND status = ?"
        params.append(status)
    else:
        query += " AND status NOT IN ('done', 'archived')"

    if area:
        query += " AND area = ?"
        params.append(area)

    query += " ORDER BY area ASC, name ASC"

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No projects found.")
        return

    print("=== Projects ===")
    current_area = None
    for row in rows:
        if row["area"] != current_area:
            current_area = row["area"]
            print(f"\n  [{current_area or 'no area'}]")
        desc = f" — {row['description']}" if row["description"] else ""
        status_tag = f" ({row['status']})" if row["status"] != "active" else ""
        print(f"    [{row['id']}] {row['name']}{status_tag}{desc}")


def update_project(conn: sqlite3.Connection, project_id: int) -> None:
    """Interactively update a project's status or notes."""
    cursor = conn.execute(
        "SELECT id, name, area, status, notes FROM projects WHERE id = ?",
        (project_id,),
    )
    row = cursor.fetchone()
    if not row:
        print(f"Project {project_id} not found.")
        return

    print(f"=== Update Project: [{row['id']}] {row['name']} ===")
    print(f"Statuses: {', '.join(sorted(VALID_STATUSES))}")

    new_status = ask("Status", row["status"])
    new_notes = ask("Notes", row["notes"] or "")

    conn.execute(
        """
        UPDATE projects
        SET status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (new_status, new_notes or None, project_id),
    )
    conn.commit()
    print("Project updated.")


def done_project(conn: sqlite3.Connection, project_id: int) -> None:
    """Mark a project as done."""
    cursor = conn.execute(
        "SELECT name FROM projects WHERE id = ?", (project_id,)
    )
    row = cursor.fetchone()
    if not row:
        print(f"Project {project_id} not found.")
        return

    conn.execute(
        "UPDATE projects SET status = 'done', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (project_id,),
    )
    conn.commit()
    print(f"Project '{row['name']}' marked done.")
