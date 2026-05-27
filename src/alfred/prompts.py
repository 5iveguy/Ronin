"""
prompts.py — Alfred v1 prompt run tracking.

pinned   = pin a template you use constantly (e.g., episode outline prompt)
priority = critical / high / medium / low

Commands: prompt-log, prompt-list, prompt-show, prompt-update, prompt-delete
"""

import sqlite3

from .helpers import (
    ask, ask_area, ask_tags, ask_multiline,
    ask_priority, ask_pinned, format_tags, format_tags_display,
    urgency_score, record_hash,
    confirm_delete, print_summary, PRIORITY_ORDER,
)

VALID_TOOLS = {"claude", "gpt", "gemini", "perplexity", "other"}


def log_prompt(conn: sqlite3.Connection) -> None:
    print("=== Log Prompt Run ===")
    label = ask("Label (short name, e.g., 'ep-outline-template')")
    if not label:
        print("Label is required.")
        return
    area         = ask_area("ops")
    tags         = ask_tags("")
    priority     = ask_priority("medium")
    pinned       = ask_pinned(False)
    print(f"  Tools: {', '.join(sorted(VALID_TOOLS))}")
    tool         = ask("  Tool", "claude")
    prompt_text  = ask_multiline("Prompt text")
    output_notes = ask("Output notes (what worked, what to improve)", "")
    conn.execute(
        """INSERT INTO prompt_runs
           (label, area, tags, prompt_text, output_notes, tool, priority, pinned)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (label, area or None, tags or None, prompt_text or None,
         output_notes or None, tool or "claude", priority, 1 if pinned else 0),
    )
    conn.commit()
    print(f"Prompt run logged: {label}")


def list_prompts(
    conn: sqlite3.Connection,
    area: str | None = None,
    tag: str | None = None,
    limit: int = 20,
) -> None:
    """Pinned first, then by priority, then by date."""
    query = "SELECT id, label, area, tags, tool, priority, pinned, output_notes, created_at FROM prompt_runs WHERE 1=1"
    params: list = []
    if area:
        query += " AND area=?"
        params.append(area)
    if tag:
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")
    query += " AND is_deleted=0 ORDER BY created_at DESC"
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No prompt runs logged yet.")
        return
    rows = sorted(rows, key=lambda r: (
        0 if r["pinned"] else 1,
        PRIORITY_ORDER.get(r["priority"] or "medium", 2),
    ))[:limit]
    print("=== Prompt Runs ===")
    for row in rows:
        delegated, tags_disp = format_tags_display(row["tags"])
        score      = urgency_score(row["priority"], bool(row["pinned"]))
        delegate   = "⚙ " if delegated else ""
        pin_tag    = " 📌" if row["pinned"] else ""
        pri_tag    = f" [{row['priority']}/{score}]"
        area_tag   = f" [{row['area']}]" if row["area"] else ""
        tags_tag   = f" +{tags_disp}" if tags_disp else ""
        tool_tag   = f" ({row['tool']})" if row["tool"] else ""
        date_tag   = f" {row['created_at'][:10]}" if row["created_at"] else ""
        notes_snip = f"\n       {row['output_notes'][:80]}" if row["output_notes"] else ""
        print(f"  {delegate}[{row['id']}]{pin_tag}{pri_tag}{date_tag} {row['label']}{area_tag}{tags_tag}{tool_tag}{notes_snip}")


def show_prompt(conn: sqlite3.Connection, prompt_id: int) -> None:
    row = conn.execute(
        """SELECT id, label, area, tags, tool, priority, pinned,
                  prompt_text, output_notes, created_at
           FROM prompt_runs WHERE id=? AND is_deleted=0""",
        (prompt_id,),
    ).fetchone()
    if not row:
        print(f"Prompt run {prompt_id} not found.")
        return
    print(f"=== Prompt [{row['id']}]: {row['label']} ===")
    if row["pinned"]:
        print("  📌 PINNED")
    print(f"  Area     : {row['area'] or '—'}")
    if format_tags(row["tags"]):
        print(f"  Tags     : {format_tags(row['tags'])}")
    print(f"  Priority : {row['priority'] or 'medium'}")
    print(f"  Tool     : {row['tool'] or '—'}")
    print(f"  Logged   : {row['created_at'][:10] if row['created_at'] else '—'}")
    if row["prompt_text"]:
        print("\n  --- Prompt ---")
        for line in row["prompt_text"].splitlines():
            print(f"  {line}")
    if row["output_notes"]:
        print("\n  --- Output notes ---")
        for line in row["output_notes"].splitlines():
            print(f"  {line}")
    fp = record_hash({"id": row["id"], "label": row["label"], "created_at": row["created_at"], "prompt_text": row["prompt_text"]})
    print(f"\n  Fingerprint : {fp[:24]}…{fp[-8:]}")


def update_prompt(conn: sqlite3.Connection, prompt_id: int) -> None:
    row = conn.execute(
        """SELECT id, label, area, tags, tool, priority, pinned, prompt_text, output_notes
           FROM prompt_runs WHERE id=? AND is_deleted=0""",
        (prompt_id,),
    ).fetchone()
    if not row:
        print(f"Prompt run {prompt_id} not found.")
        return
    print(f"=== Update Prompt [{row['id']}]: {row['label']} ===")
    print_summary([
        ("Pinned",       "yes" if row["pinned"] else "no"),
        ("Priority",     row["priority"] or "medium"),
        ("Area",         row["area"] or ""),
        ("Tags",         format_tags(row["tags"])),
        ("Tool",         row["tool"] or ""),
        ("Label",        row["label"]),
        ("Prompt text",  row["prompt_text"] or ""),
        ("Output notes", row["output_notes"] or ""),
    ])
    new_pinned   = ask_pinned(bool(row["pinned"]))
    new_priority = ask_priority(row["priority"] or "medium")
    new_area     = ask_area(row["area"] or "ops")
    new_tags     = ask_tags(row["tags"] or "")
    print(f"  Tools: {', '.join(sorted(VALID_TOOLS))}")
    new_tool     = ask("  Tool",  row["tool"] or "claude")
    new_label    = ask("  Label", row["label"])
    new_prompt_text = (
        ask_multiline("Prompt text")
        if ask("  Edit prompt text? (y/n)", "n").lower() == "y"
        else (row["prompt_text"] or "")
    )
    new_output_notes = ask("  Output notes", row["output_notes"] or "")
    if not new_label:
        print("  Label cannot be blank. Update cancelled.")
        return
    conn.execute(
        """UPDATE prompt_runs
           SET label=?, area=?, tags=?, tool=?, priority=?, pinned=?,
               prompt_text=?, output_notes=?
           WHERE id=?""",
        (new_label, new_area or None, new_tags or None, new_tool or "claude",
         new_priority, 1 if new_pinned else 0,
         new_prompt_text or None, new_output_notes or None, prompt_id),
    )
    conn.commit()
    print("Prompt run updated.")


def delete_prompt(conn: sqlite3.Connection, prompt_id: int) -> None:
    row = conn.execute(
        "SELECT id, label, area, tool FROM prompt_runs WHERE id=? AND is_deleted=0",
        (prompt_id,),
    ).fetchone()
    if not row:
        print(f"Prompt run {prompt_id} not found.")
        return
    print("=== Delete Prompt Run ===")
    area_tag = f" [{row['area']}]" if row["area"] else ""
    tool_tag = f" ({row['tool']})" if row["tool"] else ""
    if not confirm_delete(f"[{row['id']}] {row['label']}{area_tag}{tool_tag}"):
        print("Cancelled.")
        return
    conn.execute("UPDATE prompt_runs SET is_deleted=1 WHERE id=?", (prompt_id,))
    conn.commit()
    print(f"Prompt run '{row['label']}' deleted.")
