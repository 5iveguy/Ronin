"""
briefings/bible_plan.py — 365-day canonical Bible reading plan (Genesis → Revelation).

State lives in data/config/briefing_state.json under the 'bible' key (via tracks module).
The reading automatically advances once per calendar day on the first call of the day.
All 1189 chapters covered; each day gets 3 or 4 chapters.
"""

from __future__ import annotations

from datetime import date

from .tracks import PLAN_DAYS, load_state, save_state

# Canonical order: (book name, chapter count)
BOOKS: list[tuple[str, int]] = [
    # Old Testament
    ("Genesis", 50), ("Exodus", 40), ("Leviticus", 27), ("Numbers", 36),
    ("Deuteronomy", 34), ("Joshua", 24), ("Judges", 21), ("Ruth", 4),
    ("1 Samuel", 31), ("2 Samuel", 24), ("1 Kings", 22), ("2 Kings", 25),
    ("1 Chronicles", 29), ("2 Chronicles", 36), ("Ezra", 10), ("Nehemiah", 13),
    ("Esther", 10), ("Job", 42), ("Psalms", 150), ("Proverbs", 31),
    ("Ecclesiastes", 12), ("Song of Solomon", 8), ("Isaiah", 66),
    ("Jeremiah", 52), ("Lamentations", 5), ("Ezekiel", 48), ("Daniel", 12),
    ("Hosea", 14), ("Joel", 3), ("Amos", 9), ("Obadiah", 1), ("Jonah", 4),
    ("Micah", 7), ("Nahum", 3), ("Habakkuk", 3), ("Zephaniah", 3),
    ("Haggai", 2), ("Zechariah", 14), ("Malachi", 4),
    # New Testament
    ("Matthew", 28), ("Mark", 16), ("Luke", 24), ("John", 21), ("Acts", 28),
    ("Romans", 16), ("1 Corinthians", 16), ("2 Corinthians", 13),
    ("Galatians", 6), ("Ephesians", 6), ("Philippians", 4), ("Colossians", 4),
    ("1 Thessalonians", 5), ("2 Thessalonians", 3), ("1 Timothy", 6),
    ("2 Timothy", 4), ("Titus", 3), ("Philemon", 1), ("Hebrews", 13),
    ("James", 5), ("1 Peter", 5), ("2 Peter", 3), ("1 John", 5),
    ("2 John", 1), ("3 John", 1), ("Jude", 1), ("Revelation", 22),
]

TOTAL_CHAPTERS = sum(c for _, c in BOOKS)  # 1189


def _build_plan() -> list[str]:
    all_chapters: list[tuple[str, int]] = [
        (book, ch) for book, count in BOOKS for ch in range(1, count + 1)
    ]
    # 1189 = 365×3 + 94 → 94 days get 4 chapters, 271 get 3
    extras = TOTAL_CHAPTERS - PLAN_DAYS * 3
    step   = PLAN_DAYS / extras
    plan: list[str] = []
    pos = 0
    for day in range(PLAN_DAYS):
        size = 4 if int((day + 1) / step) > int(day / step) else 3
        plan.append(_format_passage(all_chapters[pos:pos + size]))
        pos += size
    return plan


def _format_passage(chapters: list[tuple[str, int]]) -> str:
    groups: list[tuple[str, list[int]]] = []
    for book, ch in chapters:
        if groups and groups[-1][0] == book:
            groups[-1][1].append(ch)
        else:
            groups.append((book, [ch]))
    parts = []
    for book, chs in groups:
        parts.append(f"{book} {chs[0]}" if len(chs) == 1 else f"{book} {chs[0]}–{chs[-1]}")
    return "; ".join(parts)


_PLAN: list[str] = _build_plan()


def get_today_reading() -> str:
    """
    Return today's Bible passage string.
    Auto-advances the day counter once per calendar day on the first call.
    State lives in briefing_state.json under the 'bible' key.
    """
    state = load_state()
    today = date.today().isoformat()
    ts    = state.setdefault(
        "bible",
        {"day": 0, "last_advanced_date": None, "done_today_date": None},
    )

    if ts.get("last_advanced_date") != today:
        ts["day"] = (ts.get("day", 0) % PLAN_DAYS) + 1
        ts["last_advanced_date"] = today
        save_state(state)

    day = ts["day"]
    return f"Day {day}/{PLAN_DAYS} — {_PLAN[day - 1]}"
