"""
memory.py — Alfred v1 memory reference links.

A fast local index of important Notion pages, Obsidian notes, and other
references. Alfred does not sync or call Notion/Obsidian APIs in v1.
This is a bookmark layer — you open the link yourself.

Commands: memory-link, memory-list
"""

import sqlite3


VALID_SOURCES = {"notion", "obsidian", "web", "other"}

VALID_AREAS = {
    "alfred", "basketball", "noah-knight", "ronin", "learning", "ops"
}


def ask(prompt_text: str, default: str = "") -> str:
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


def add_memory_link(conn: sqlite3.Connection) -> None:
    """Save a Notion page, Obsidian note, or other reference."""
    print("=== Add Memory Link ===")

    label = ask("Label (human-readable name for this reference)")
    if not label:
        print("Label is required.")
        return

    url_or_path = ask("URL or file path")
    if not url_or_path:
        print("URL or path is required.")
        return

    print(f"Sources: {', '.join(sorted(VALID_SOURCES))}")
    source = ask("Source", "notion")
    if source not in VALID_SOURCES:
        print(f"Warning: '{source}' is not a standard source. Saving anyway.")

    print(f"Areas: {', '.join(sorted(VALID_AREAS))}")
    area = ask("Area", "ops")
    if area not in VALID_AREAS:
        print(f"Warning: '{area}' is not a standard area. Saving anyway.")

    tags = ask("Tags (comma-separated, blank for none)", "")
    notes = ask("Notes", "")

    conn.execute(
        """
        INSERT INTO memory_links (label, url_or_path, source, area, tags, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            label,
            url_or_path,
            source or None,
            area or None,
            tags or None,
            notes or None,
        ),
    )
    conn.commit()
    print(f"Memory link saved: {label}")


def list_memory_links(
    conn: sqlite3.Connection,
    source: str | None = None,
    area: str | None = None,
    tag: str | None = None,
) -> None:
    """
    List saved memory links.
    Optionally filter by source (notion/obsidian/web/other), area, or tag.
    """
    query = """
        SELECT id, label, url_or_path, source, area, tags, notes
        FROM memory_links
        WHERE 1=1
    """
    params: list = []

    if source:
        query += " AND source = ?"
        params.append(source)

    if area:
        query += " AND area = ?"
        params.append(area)

    if tag:
        # Simple substring match on the tags field
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")

    query += " ORDER BY source ASC, area ASC, label ASC"

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No memory links found.")
        return

    print("=== Memory Links ===")
    current_source = None
    for row in rows:
        if row["source"] != current_source:
            current_source = row["source"]
            print(f"\n  [{current_source or 'other'}]")

        area_tag = f" ({row['area']})" if row["area"] else ""
        tags_display = f" #{row['tags']}" if row["tags"] else ""
        notes_display = f" — {row['notes']}" if row["notes"] else ""

        print(f"    [{row['id']}] {row['label']}{area_tag}{tags_display}")
        print(f"         {row['url_or_path']}{notes_display}")
