"""
memory.py — Alfred v1 memory reference links.

pinned   = float to top — the main use case: pin handbooks so they're always
           reachable from the terminal without searching
priority = critical / high / medium / low

Commands: memory-link, memory-list, memory-show, memory-update, memory-delete
"""

import sqlite3

from .helpers import (
    ask, ask_clearable, ask_area, ask_tags, ask_multiline,
    ask_priority, ask_pinned, format_tags, format_tags_display,
    urgency_score, record_hash,
    confirm_delete, print_summary, PRIORITY_ORDER,
)


VALID_SOURCES = {"notion", "obsidian", "web", "other"}


def _ask_source(current: str = "notion") -> str:
    print(f"  Sources: {', '.join(sorted(VALID_SOURCES))}")
    raw = ask("  Source", current)
    if raw not in VALID_SOURCES:
        print(f"  Note: '{raw}' is not a standard source. Saving anyway.")
    return raw


def add_memory_link(conn: sqlite3.Connection) -> None:
    print("=== Add Memory Link ===")
    label = ask("Label (human-readable name for this reference)")
    if not label:
        print("Label is required.")
        return
    url_or_path = ask("URL or file path")
    if not url_or_path:
        print("URL or path is required.")
        return
    source   = _ask_source("notion")
    area     = ask_area("ops")
    tags     = ask_tags("")
    priority = ask_priority("medium")
    pinned   = ask_pinned(False)
    notes    = ask_multiline("Notes")
    conn.execute(
        """INSERT INTO memory_links
           (label, url_or_path, source, area, tags, priority, pinned, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (label, url_or_path, source or None, area or None, tags or None,
         priority, 1 if pinned else 0, notes or None),
    )
    conn.commit()
    print(f"Memory link saved: {label}")


def list_memory_links(
    conn: sqlite3.Connection,
    source: str | None = None,
    area: str | None = None,
    tag: str | None = None,
) -> None:
    """Pinned first, then by priority, then by source/area/label."""
    query = """SELECT id, label, url_or_path, source, area, tags, priority, pinned
               FROM memory_links WHERE 1=1"""
    params: list = []
    if source:
        query += " AND source = ?"
        params.append(source)
    if area:
        query += " AND area = ?"
        params.append(area)
    if tag:
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")
    query += " AND is_deleted = 0"
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No memory links found.")
        return
    rows = sorted(rows, key=lambda r: (
        0 if r["pinned"] else 1,
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
        (r["source"] or ""),
        (r["area"] or ""),
        (r["label"] or "").lower(),
    ))
    print("=== Memory Links ===")
    current_source = None
    for row in rows:
        # Restart source grouping if we've moved sections
        src = row["source"] or "other"
        if src != current_source:
            current_source = src
            print(f"\n  [{src}]")
        delegated, tags_disp_str = format_tags_display(row["tags"])
        score     = urgency_score(row["priority"], bool(row["pinned"]))
        delegate  = "⚙ " if delegated else ""
        pin_tag   = " 📌" if row["pinned"] else ""
        pri_tag   = f" [{row['priority']}/{score}]"
        area_tag  = f" ({row['area']})" if row["area"] else ""
        tags_disp = f" +{tags_disp_str}" if tags_disp_str else ""
        print(f"    {delegate}[{row['id']}]{pin_tag}{pri_tag} {row['label']}{area_tag}{tags_disp}")
        print(f"         {row['url_or_path']}")


def show_memory_link(conn: sqlite3.Connection, link_id: int) -> None:
    row = conn.execute(
        """SELECT id, label, url_or_path, source, area, tags, priority, pinned,
                  notes, created_at
           FROM memory_links WHERE id=? AND is_deleted=0""",
        (link_id,),
    ).fetchone()
    if not row:
        print(f"Memory link {link_id} not found.")
        return
    print(f"=== Memory Link [{row['id']}] ===")
    if row["pinned"]:
        print("  📌 PINNED")
    print(f"  Label      : {row['label']}")
    print(f"  URL / Path : {row['url_or_path']}")
    print(f"  Source     : {row['source'] or '—'}")
    print(f"  Area       : {row['area'] or '—'}")
    if format_tags(row["tags"]):
        print(f"  Tags       : {format_tags(row['tags'])}")
    print(f"  Priority   : {row['priority'] or 'medium'}")
    if row["notes"]:
        print(f"\n  Notes:\n{_indent(row['notes'])}")
    fp = record_hash({"id": row["id"], "label": row["label"], "created_at": row["created_at"], "notes": row["notes"]})
    print(f"\n  Created     : {_ts(row['created_at'])}")
    print(f"  Fingerprint : {fp[:24]}…{fp[-8:]}")


def update_memory_link(conn: sqlite3.Connection, link_id: int) -> None:
    row = conn.execute(
        """SELECT id, label, url_or_path, source, area, tags, priority, pinned, notes
           FROM memory_links WHERE id=? AND is_deleted=0""",
        (link_id,),
    ).fetchone()
    if not row:
        print(f"Memory link {link_id} not found.")
        return
    print(f"=== Update Memory Link [{row['id']}]: {row['label']} ===")
    print_summary([
        ("Pinned",   "yes" if row["pinned"] else "no"),
        ("Priority", row["priority"] or "medium"),
        ("Source",   row["source"] or ""),
        ("Area",     row["area"] or ""),
        ("Tags",     format_tags(row["tags"])),
        ("Label",    row["label"]),
        ("URL",      row["url_or_path"]),
        ("Notes",    row["notes"] or ""),
    ])
    new_pinned   = ask_pinned(bool(row["pinned"]))
    new_priority = ask_priority(row["priority"] or "medium")
    new_source   = _ask_source(row["source"] or "notion")
    new_area     = ask_area(row["area"] or "ops")
    new_tags     = ask_tags(row["tags"] or "")
    new_label    = ask("  Label",       row["label"])
    new_url      = ask("  URL or path", row["url_or_path"])
    new_notes = (
        ask_multiline("Notes")
        if ask("  Edit notes? (y/n)", "n").lower() == "y"
        else (row["notes"] or "")
    )
    if not new_label:
        print("  Label cannot be blank. Update cancelled.")
        return
    if not new_url:
        print("  URL/path cannot be blank. Update cancelled.")
        return
    conn.execute(
        """UPDATE memory_links
           SET label=?, url_or_path=?, source=?, area=?, tags=?,
               priority=?, pinned=?, notes=?
           WHERE id=?""",
        (new_label, new_url, new_source or None, new_area or None,
         new_tags or None, new_priority, 1 if new_pinned else 0,
         new_notes or None, link_id),
    )
    conn.commit()
    print("Memory link updated.")


def delete_memory_link(conn: sqlite3.Connection, link_id: int) -> None:
    row = conn.execute(
        "SELECT id, label, url_or_path, source FROM memory_links WHERE id=? AND is_deleted=0",
        (link_id,),
    ).fetchone()
    if not row:
        print(f"Memory link {link_id} not found.")
        return
    print("=== Delete Memory Link ===")
    label = f"[{row['id']}] {row['label']} ({row['source']})\n       {row['url_or_path']}"
    if not confirm_delete(label):
        print("Cancelled.")
        return
    conn.execute("UPDATE memory_links SET is_deleted=1 WHERE id=?", (link_id,))
    conn.commit()
    print(f"Memory link '{row['label']}' deleted.")


def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + line for line in text.splitlines())

def _ts(v: str | None) -> str:
    return v[:19] if v else "—"
