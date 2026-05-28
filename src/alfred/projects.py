"""
projects.py — Alfred v1 project tracking.

area     = primary area slug (single value, shown in list output)
tags     = secondary areas / extra labels (comma-separated, shown in show output)
pinned   = floats to top of list views
priority = critical / high / medium / low — sorts within pinned/unpinned groups

Commands: project-add, project-list, project-show, project-update,
          project-done, project-delete
"""

import sqlite3

from .helpers import (
    ask, ask_clearable, ask_area, ask_tags, ask_multiline,
    ask_priority, ask_pinned, format_tags, format_tags_display,
    record_hash,
    confirm_delete, print_summary, VALID_AREAS, PRIORITY_ORDER,
)


VALID_STATUSES = {"active", "paused", "done", "archived"}


def add_project(conn: sqlite3.Connection) -> None:
    print("=== Add Project ===")
    name = ask("Name")
    if not name:
        print("Project name is required.")
        return
    area        = ask_area("ops")
    tags        = ask_tags("")
    priority    = ask_priority("medium")
    pinned      = ask_pinned(False)
    description = ask("Description", "")
    notes       = ask_multiline("Notes")
    conn.execute(
        """INSERT INTO projects
           (name, area, tags, status, priority, pinned, description, notes)
           VALUES (?, ?, ?, 'active', ?, ?, ?, ?)""",
        (name, area or None, tags or None, priority,
         1 if pinned else 0, description or None, notes or None),
    )
    conn.commit()
    print(f"Project '{name}' added.")


def list_projects(
    conn: sqlite3.Connection,
    status: str | None = None,
    area: str | None = None,
    tag: str | None = None,
) -> None:
    """Overview board — status first, task progress, then metadata."""
    query = """SELECT id, name, area, tags, status, priority, pinned, description
               FROM projects WHERE 1=1"""
    params: list = []
    if status:
        query += " AND status = ?"
        params.append(status)
    else:
        query += " AND status NOT IN ('done', 'archived')"
    if area:
        query += " AND area = ?"
        params.append(area)
    if tag:
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")
    query += " AND is_deleted = 0"
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No projects found.")
        return
    rows = sorted(rows, key=lambda r: (
        0 if r["pinned"] else 1,
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
        (r["name"] or "").lower(),
    ))

    # Batch-fetch task counts for all projects
    proj_ids = [r["id"] for r in rows]
    task_counts: dict[int, tuple[int, int]] = {}
    if proj_ids:
        ph  = ",".join("?" * len(proj_ids))
        tcs = conn.execute(
            f"""SELECT project_id,
                       COUNT(*) AS total,
                       SUM(CASE WHEN status='open' THEN 1 ELSE 0 END) AS open_n
                FROM tasks WHERE is_deleted=0 AND project_id IN ({ph})
                GROUP BY project_id""",
            proj_ids,
        ).fetchall()
        for r in tcs:
            task_counts[r["project_id"]] = (r["open_n"] or 0, r["total"] or 0)

    print("=== Projects ===")
    for row in rows:
        delegated, tags_disp = format_tags_display(row["tags"])
        tc         = task_counts.get(row["id"])
        done_n     = (tc[1] - tc[0]) if tc and tc[1] > 0 else 0
        prog_col   = f"{done_n}/{tc[1]}".ljust(5) if tc and tc[1] > 0 else "--   "
        status_col = f"[{row['status'].upper()}]".ljust(10)
        pin_mark   = "📌" if row["pinned"] else "  "
        dlg_mark   = "⚙" if delegated else " "
        title_col  = _trunc(row["name"], 22).ljust(22)
        area_col   = f"area={row['area'] or '—'}".ljust(16)
        id_col     = f"[{row['id']}]".ljust(5)
        raw_tags   = ", ".join(t.strip() for t in tags_disp.split(",") if t.strip())
        tags_str   = f"  tags={_trunc(raw_tags, 28)}" if tags_disp else ""
        pri_str    = f"  pri={row['priority'] or 'medium'}"
        desc_snip  = ""
        if row["description"]:
            desc_snip = f"\n               {_trunc(row['description'], 68)}"
        print(f"{status_col}  {prog_col}  {pin_mark}{dlg_mark}  {id_col}  {title_col}  {area_col}{tags_str}{pri_str}".rstrip() + desc_snip)


def show_project(conn: sqlite3.Connection, project_id: int) -> None:
    row = conn.execute(
        """SELECT id, name, area, tags, status, priority, pinned, scheduled,
                  description, notes, created_at, updated_at
           FROM projects WHERE id = ? AND is_deleted = 0""",
        (project_id,),
    ).fetchone()
    if not row:
        print(f"Project {project_id} not found.")
        return
    print(f"=== Project [{row['id']}] ===")
    if row["pinned"]:
        print(f"  📌 PINNED")
    print(f"  Name        : {row['name']}")
    print(f"  Status      : {row['status']}")
    if row["scheduled"]:
        print(f"  Scheduled   : {row['scheduled']}")
    print(f"  Priority    : {row['priority'] or 'medium'}")
    print(f"  Area        : {row['area'] or '—'}")
    if format_tags(row["tags"]):
        print(f"  Tags        : {format_tags(row['tags'])}")
    if row["description"]:
        print(f"  Description : {row['description']}")
    fp = record_hash({"id": row["id"], "name": row["name"], "updated_at": row["updated_at"], "notes": row["notes"]})
    print(f"\n  Created     : {_ts(row['created_at'])}")
    print(f"  Updated     : {_ts(row['updated_at'])}")
    print(f"  Fingerprint : {fp[:24]}…{fp[-8:]}")
    if row["notes"]:
        print(f"\n  Notes:\n{_indent(row['notes'])}")


def update_project(conn: sqlite3.Connection, project_id: int) -> None:
    row = conn.execute(
        """SELECT id, name, area, tags, status, priority, pinned, scheduled, description, notes
           FROM projects WHERE id = ? AND is_deleted = 0""",
        (project_id,),
    ).fetchone()
    if not row:
        print(f"Project {project_id} not found.")
        return
    print(f"=== Update Project [{row['id']}]: {row['name']} ===")
    print_summary([
        ("Pinned",      "yes" if row["pinned"] else "no"),
        ("Priority",    row["priority"] or "medium"),
        ("Status",      row["status"]),
        ("Scheduled",   row["scheduled"] or ""),
        ("Area",        row["area"] or ""),
        ("Tags",        format_tags(row["tags"])),
        ("Name",        row["name"]),
        ("Description", row["description"] or ""),
        ("Notes",       row["notes"] or ""),
    ])
    print(f"  Statuses: {', '.join(sorted(VALID_STATUSES))}")
    new_pinned      = ask_pinned(bool(row["pinned"]))
    new_priority    = ask_priority(row["priority"] or "medium")
    new_status      = ask("  Status",      row["status"])
    new_sched       = ask_clearable("  Scheduled (YYYY-MM-DD)", row["scheduled"] or "")
    new_area        = ask_area(row["area"] or "ops")
    new_tags        = ask_tags(row["tags"] or "")
    new_name        = ask("  Name",        row["name"])
    new_description = ask_clearable("  Description", row["description"] or "")
    new_notes = (
        ask_multiline("Notes")
        if ask("  Edit notes? (y/n)", "n").lower() == "y"
        else (row["notes"] or "")
    )
    if not new_name:
        print("  Name cannot be blank. Update cancelled.")
        return
    conn.execute(
        """UPDATE projects
           SET name=?, area=?, tags=?, status=?, priority=?, pinned=?,
               scheduled=?, description=?, notes=?, updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (new_name, new_area or None, new_tags or None, new_status,
         new_priority, 1 if new_pinned else 0,
         new_sched or None, new_description or None, new_notes or None, project_id),
    )
    conn.commit()
    print("Project updated.")


def done_project(conn: sqlite3.Connection, project_id: int) -> None:
    row = conn.execute(
        "SELECT name FROM projects WHERE id=? AND is_deleted=0", (project_id,)
    ).fetchone()
    if not row:
        print(f"Project {project_id} not found.")
        return
    conn.execute(
        "UPDATE projects SET status='done', updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (project_id,),
    )
    conn.commit()
    print(f"Project '{row['name']}' marked done.")


def delete_project(conn: sqlite3.Connection, project_id: int) -> None:
    row = conn.execute(
        "SELECT id, name, area, status FROM projects WHERE id=? AND is_deleted=0",
        (project_id,),
    ).fetchone()
    if not row:
        print(f"Project {project_id} not found.")
        return
    print("=== Delete Project ===")
    label = f"[{row['id']}] {row['name']} | area: {row['area'] or '—'} | {row['status']}"
    if not confirm_delete(label):
        print("Cancelled.")
        return
    conn.execute(
        "UPDATE projects SET is_deleted=1, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (project_id,),
    )
    conn.commit()
    print(f"Project '{row['name']}' deleted.")


def _trunc(text: str, width: int) -> str:
    """Truncate with ellipsis marker when text exceeds width."""
    if len(text) <= width:
        return text
    return text[:width - 1] + "…"

def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + line for line in text.splitlines())

def _ts(v: str | None) -> str:
    return v[:19] if v else "—"
