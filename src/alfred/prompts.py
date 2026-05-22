"""
prompts.py — Alfred v1 prompt run tracking.

Logs prompts you've run with Claude or other tools, along with notes
on what worked. No API calls happen here. This is a record-keeping
layer so you can find and reuse effective prompts.

Commands: prompt-log, prompt-list
"""

import sqlite3


VALID_AREAS = {
    "alfred", "basketball", "noah-knight", "ronin", "learning", "ops"
}

VALID_TOOLS = {"claude", "gpt", "gemini", "other"}


def ask(prompt_text: str, default: str = "") -> str:
    suffix = f" [{default}]: " if default else ": "
    value = input(prompt_text + suffix).strip()
    return value if value else default


def log_prompt(conn: sqlite3.Connection) -> None:
    """
    Record a prompt run — what you asked, which tool, what it was for,
    and brief notes on the output.
    """
    print("=== Log Prompt Run ===")

    label = ask("Label (short name for this prompt, e.g., 'ep-outline-template')")
    if not label:
        print("Label is required.")
        return

    print(f"Areas: {', '.join(sorted(VALID_AREAS))}")
    area = ask("Area", "ops")

    print(f"Tools: {', '.join(sorted(VALID_TOOLS))}")
    tool = ask("Tool", "claude")

    print("Enter the prompt text (blank line to finish):")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    prompt_text = "\n".join(lines)

    output_notes = ask("Output notes (what worked, what to improve)", "")

    conn.execute(
        """
        INSERT INTO prompt_runs (label, area, prompt_text, output_notes, tool)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            label,
            area or None,
            prompt_text or None,
            output_notes or None,
            tool or "claude",
        ),
    )
    conn.commit()
    print(f"Prompt run logged: {label}")


def list_prompts(
    conn: sqlite3.Connection,
    area: str | None = None,
    limit: int = 20,
) -> None:
    """List recent prompt runs, optionally filtered by area."""
    query = """
        SELECT id, label, area, tool, output_notes, created_at
        FROM prompt_runs
        WHERE 1=1
    """
    params: list = []

    if area:
        query += " AND area = ?"
        params.append(area)

    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    cursor = conn.execute(query, params)
    rows = cursor.fetchall()

    if not rows:
        print("No prompt runs logged yet.")
        return

    print("=== Prompt Runs ===")
    for row in rows:
        area_tag = f" [{row['area']}]" if row["area"] else ""
        tool_tag = f" ({row['tool']})" if row["tool"] else ""
        date_tag = f" {row['created_at'][:10]}" if row["created_at"] else ""
        notes = f"\n       {row['output_notes']}" if row["output_notes"] else ""
        print(f"  [{row['id']}]{date_tag} {row['label']}{area_tag}{tool_tag}{notes}")


def show_prompt(conn: sqlite3.Connection, prompt_id: int) -> None:
    """Show the full text of a logged prompt."""
    cursor = conn.execute(
        """
        SELECT id, label, area, tool, prompt_text, output_notes, created_at
        FROM prompt_runs WHERE id = ?
        """,
        (prompt_id,),
    )
    row = cursor.fetchone()
    if not row:
        print(f"Prompt run {prompt_id} not found.")
        return

    print(f"=== Prompt: [{row['id']}] {row['label']} ===")
    print(f"Area   : {row['area'] or '—'}")
    print(f"Tool   : {row['tool'] or '—'}")
    print(f"Logged : {row['created_at'][:10] if row['created_at'] else '—'}")

    if row["prompt_text"]:
        print("\n--- Prompt ---")
        print(row["prompt_text"])

    if row["output_notes"]:
        print("\n--- Output notes ---")
        print(row["output_notes"])
