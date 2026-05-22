"""
learning.py — Alfred v1 learning tracker.

Tracks cyber security curriculum topics and resources.
Lightweight: no scheduling engine, no spaced repetition, no LMS.
Just a list of what you're learning, with status and notes.

Commands: learning-add, learning-list, learning-today, learning-done,
          learning-path-add, learning-path-list
"""

import sqlite3
from datetime import date


VALID_STATUSES = {"todo", "in-progress", "done"}

# Suggested topic areas for the cyber security curriculum.
# Not enforced — just reference for the prompt.
SUGGESTED_TOPICS = [
    "Linux fundamentals",
    "Linux administration",
    "Networking (TCP/IP, DNS, routing)",
    "Firewalls and network security",
    "Security monitoring and log analysis",
    "Python for security automation",
    "Incident handling",
    "System hardening",
    "Trust and baseline scoring",
    "Automation workflows",
]


def ask(prompt_text: str, default: str = "") -> str:
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


# --- Learning paths ---

def add_learning_path(conn: sqlite3.Connection) -> None:
    """Add a named learning path or track."""
    print("=== Add Learning Path ===")

    name = ask("Path name (e.g., Linux Fundamentals, Network Security)")
    if not name:
        print("Name is required.")
        return

    description = ask("Description", "")

    conn.execute(
        "INSERT INTO learning_paths (name, description, status) VALUES (?, ?, 'active')",
        (name, description or None),
    )
    conn.commit()
    print(f"Learning path '{name}' added.")


def list_learning_paths(conn: sqlite3.Connection) -> None:
    """List active learning paths."""
    cursor = conn.execute(
        """
        SELECT lp.id, lp.name, lp.status,
               COUNT(li.id) as total,
               SUM(CASE WHEN li.status = 'done' THEN 1 ELSE 0 END) as done_count
        FROM learning_paths lp
        LEFT JOIN learning_items li ON li.path_id = lp.id
        WHERE lp.status != 'done'
        GROUP BY lp.id
        ORDER BY lp.name ASC
        """
    )
    rows = cursor.fetchall()

    if not rows:
        print("No active learning paths.")
        return

    print("=== Learning Paths ===")
    for row in rows:
        progress = f" ({row['done_count']}/{row['total']} done)" if row["total"] else ""
        print(f"  [{row['id']}] {row['name']}{progress}")


# --- Learning items ---

def add_learning_item(conn: sqlite3.Connection) -> None:
    """Add a new learning topic or resource."""
    print("=== Add Learning Item ===")
    print("Suggested topics:")
    for t in SUGGESTED_TOPICS:
        print(f"  - {t}")
    print()

    topic = ask("Topic")
    if not topic:
        print("Topic is required.")
        return

    resource_url = ask("Resource URL (blank for none)", "")
    notes = ask("Notes", "")

    # Optional: link to a learning path
    path_id: int | None = None
    list_learning_paths(conn)
    path_input = ask("Learning path ID (blank for none)", "")
    if path_input.isdigit():
        path_id = int(path_input)

    conn.execute(
        """
        INSERT INTO learning_items (path_id, topic, resource_url, status, notes)
        VALUES (?, ?, ?, 'todo', ?)
        """,
        (path_id, topic, resource_url or None, notes or None),
    )
    conn.commit()
    print(f"Learning item '{topic}' added.")


def list_learning_items(
    conn: sqlite3.Connection,
    status: str | None = None,
) -> None:
    """List learning items, optionally filtered by status."""
    query = """
        SELECT li.id, li.topic, li.status, li.resource_url,
               lp.name as path_name
        FROM learning_items li
        LEFT JOIN learning_paths lp ON li.path_id = lp.id
        WHERE 1=1
    """
    params: list = []

    if status:
        query += " AND li.status = ?"
        params.append(status)
    else:
        query += " AND li.status != 'done'"

    query += " ORDER BY li.status ASC, lp.name ASC, li.created_at ASC"

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No learning items found.")
        return

    print("=== Learning Items ===")
    current_path = None
    for row in rows:
        path = row["path_name"] or "No path"
        if path != current_path:
            current_path = path
            print(f"\n  [{path}]")
        url = f" → {row['resource_url']}" if row["resource_url"] else ""
        status_tag = f" ({row['status']})" if row["status"] != "todo" else ""
        print(f"    [{row['id']}] {row['topic']}{status_tag}{url}")


def learning_today(conn: sqlite3.Connection) -> None:
    """Show all in-progress learning items — your active curriculum."""
    cursor = conn.execute(
        """
        SELECT li.id, li.topic, li.resource_url, li.notes,
               lp.name as path_name
        FROM learning_items li
        LEFT JOIN learning_paths lp ON li.path_id = lp.id
        WHERE li.status = 'in-progress'
        ORDER BY lp.name ASC, li.created_at ASC
        """
    )
    rows = cursor.fetchall()

    if not rows:
        # Fall back to todo items if nothing is in progress
        cursor = conn.execute(
            """
            SELECT li.id, li.topic, li.resource_url, li.notes,
                   lp.name as path_name
            FROM learning_items li
            LEFT JOIN learning_paths lp ON li.path_id = lp.id
            WHERE li.status = 'todo'
            ORDER BY lp.name ASC, li.created_at ASC
            LIMIT 5
            """
        )
        rows = cursor.fetchall()

        if not rows:
            print("No learning items. Add one with: alfred learning-add")
            return

        print("=== Up Next (todo) ===")
    else:
        print("=== Active Learning ===")

    for row in rows:
        path = f" [{row['path_name']}]" if row["path_name"] else ""
        url = f"\n       → {row['resource_url']}" if row["resource_url"] else ""
        print(f"  [{row['id']}] {row['topic']}{path}{url}")


def start_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    """Mark a learning item as in-progress."""
    cursor = conn.execute(
        "SELECT topic FROM learning_items WHERE id = ?", (item_id,)
    )
    row = cursor.fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return

    conn.execute(
        "UPDATE learning_items SET status = 'in-progress' WHERE id = ?",
        (item_id,),
    )
    conn.commit()
    print(f"Started: {row['topic']}")


def done_learning_item(conn: sqlite3.Connection, item_id: int) -> None:
    """Mark a learning item as done."""
    cursor = conn.execute(
        "SELECT topic FROM learning_items WHERE id = ?", (item_id,)
    )
    row = cursor.fetchone()
    if not row:
        print(f"Learning item {item_id} not found.")
        return

    today = date.today().strftime("%Y-%m-%d")
    conn.execute(
        "UPDATE learning_items SET status = 'done', completed_at = ? WHERE id = ?",
        (today, item_id),
    )
    conn.commit()
    print(f"Done: {row['topic']}")
