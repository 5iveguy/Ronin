"""
briefings/renderer.py — Render ranked items into a compact daily formation briefing.

Uses Claude API for synthesis. All sections are controlled via data/config/briefing.yaml.
Falls back to a raw signal list if ANTHROPIC_API_KEY is not set.

Env overrides (take priority over config file values):
    ALFRED_BRIEFING_MODEL  — Claude model ID
    ALFRED_CONTEXT_ITEMS   — number of ranked signals sent to Claude
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date, datetime
from typing import Any

from .tracks import (
    load_config, is_enabled, get_cap,
    get_book_of_month, set_book_of_month,
)
from .bible_plan import get_today_reading
from .lessons import get_today_topic

_SYSTEM_PROMPT = """\
You are Alfred, a personal briefing assistant for a professional building expertise in AI, \
automation, cybersecurity, and business. Produce a compact daily formation briefing — \
tight, practical, and Telegram-friendly. Synthesize, do not enumerate. Never dump link lists.

Output ONLY valid JSON. No markdown fences. No extra text. Match this schema exactly:
{
  "lesson": ["paragraph1", "paragraph2"],
  "practice": "one concrete action for today",
  "food_for_thought": "one reflection question",
  "scripture_for_mindset": {"verse": "...", "reference": "Book Chapter:Verse"},
  "watch_later": [{"title": "...", "url": "..."}],
  "book_of_month": {"title": "...", "author": "...", "reason": "one sentence"},
  "civics": "one short paragraph",
  "world_affairs": "one short paragraph",
  "market": "one short paragraph",
  "command_lesson": {"topic": "...", "lesson": "...", "example": "..."},
  "quiz": {"question": "...", "answer": "..."}
}

Section rules:
- lesson: 2–4 short paragraphs. Synthesize AI, automation, cybersecurity, \
and business signals. Explain the SO WHAT — why each development matters to \
someone actively building in these areas. Be specific, not vague.
- practice: exactly 1 action. Specific, hands-on, doable today. Tied to the lesson.
- food_for_thought: exactly 1 reflection question. Should deepen the lesson \
or challenge a comfortable assumption.
- scripture_for_mindset: exactly 1 verse on confidence, discipline, peace, \
identity, courage, or hope. Include the full verse text and precise reference.
- watch_later: at most 2 items. Only include video or YouTube URLs that appear \
in the provided signals. Return [] if none are strong enough to recommend.
- book_of_month: monthly reading selection. Either echo the confirmed book with \
a fresh one-sentence reason, or suggest a new one — as instructed in user content.
- civics: exactly 1 short paragraph. Frame it as what a principled, serious leader \
needs to understand about the current civic or government landscape. \
No partisan framing. Be concrete, not vague.
- world_affairs: exactly 1 short paragraph. The single most relevant geopolitical \
or macro development of the past week. Name specific countries, regions, or actors.
- market: exactly 1 short paragraph. One sector, trend, or signal worth watching. \
Think like a long-term position builder, not a day trader. No hype.
- command_lesson: practical lesson on the topic provided in user content. \
lesson = 2–4 sentences, beginner-friendly, tied to real terminal workflows. \
example = newline-separated command(s) the user can run (no explanations, \
just the commands). Keep lesson concise — it must not dominate the briefing.
- quiz: exactly 1 recall-testing question about the command_lesson topic. \
question = short and suitable for Telegram. answer = concise and correct. \
Good question examples (do not reuse verbatim, vary the phrasing): \
what grep flag searches recursively; what curl flag follows redirects; \
what command shows your IP addresses on Linux; what Nmap flag does a SYN scan; \
what Wireshark filter shows only DNS traffic; when to use scp vs rsync.\
"""


def render_briefing(ranked_items: list[dict[str, Any]], run_date: date | None = None) -> str:
    d   = run_date or date.today()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cfg = load_config()

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if api_key:
        return _render_with_llm(ranked_items, d, now, api_key, cfg)
    return _render_fallback(ranked_items, d, now, cfg)


# ── LLM path ──────────────────────────────────────────────────────────────────

def _render_with_llm(
    items: list[dict[str, Any]],
    d: date,
    now: str,
    api_key: str,
    cfg: dict[str, Any],
) -> str:
    try:
        import anthropic
    except ImportError:
        print("Warning: 'anthropic' not installed. Run: pip install 'alfred[briefings]'", file=sys.stderr)
        return _render_fallback(items, d, now, cfg, error="anthropic package not installed")

    current_month = d.strftime("%Y-%m")
    bible_passage = get_today_reading() if is_enabled("bible", cfg) else None
    lesson_num, lesson_topic = get_today_topic() if is_enabled("command_lesson", cfg) or is_enabled("quiz", cfg) else (0, "")
    stored_book   = get_book_of_month(current_month)
    context       = _build_context(items, cfg)
    model         = os.environ.get("ALFRED_BRIEFING_MODEL") or cfg.get("model", "claude-sonnet-4-6")
    ds            = d.strftime("%B %d, %Y")

    # Build user content
    parts = [f"Today is {ds}.", "", "Top signals from monitored sources:", "", context]

    if bible_passage:
        parts += ["", f"Bible reading for today: {bible_passage}"]

    if lesson_topic:
        parts += ["", f"Command/networking lesson topic ({lesson_num}/{12}): {lesson_topic}"]

    if stored_book:
        parts += [
            "",
            f"Book of the Month is confirmed: \"{stored_book['title']}\" by {stored_book['author']}. "
            "Include it in book_of_month with these values and a fresh one-sentence reason it's worth reading.",
        ]
    else:
        parts += [
            "",
            "No Book of the Month is set for this month. Suggest one in book_of_month. "
            "Focus on growth, discipline, leadership, mindset, strategy, business, or technical development.",
        ]

    parts += ["", "Produce the briefing JSON."]
    user_content = "\n".join(parts)

    client = anthropic.Anthropic(api_key=api_key)
    try:
        msg = client.messages.create(
            model=model,
            max_tokens=1800,
            system=[{"type": "text", "text": _SYSTEM_PROMPT,
                     "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user_content}],
        )
        raw = msg.content[0].text.strip()
        # Strip accidental markdown fences
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip().rstrip("`").strip()
        data = json.loads(raw)

        # Auto-save book suggestion if none was stored, then refresh for this render
        if not stored_book:
            bom = data.get("book_of_month") or {}
            if bom.get("title"):
                set_book_of_month(
                    title=bom["title"],
                    author=bom.get("author", ""),
                    month=current_month,
                    reason=bom.get("reason", ""),
                )
                stored_book = get_book_of_month(current_month)

        return _format_briefing(data, d, now, bible_passage, lesson_num, lesson_topic, stored_book, cfg)

    except json.JSONDecodeError as exc:
        return _render_fallback(items, d, now, cfg, error=f"LLM returned non-JSON: {exc}")
    except Exception as exc:
        return _render_fallback(items, d, now, cfg, error=str(exc))


def _build_context(items: list[dict[str, Any]], cfg: dict[str, Any]) -> str:
    env_val = os.environ.get("ALFRED_CONTEXT_ITEMS", "")
    limit   = int(env_val) if env_val.isdigit() else int(cfg.get("context_items", 15))
    lines   = []
    for item in items[:limit]:
        title   = (item.get("title") or "").strip()
        url     = (item.get("url") or "").strip()
        source  = (item.get("source_name") or "").strip()
        summary = (item.get("summary") or "")[:300].replace("\n", " ").strip()
        lines.append(f"[{source}] {title}: {summary} ({url})")
    return "\n".join(lines) if lines else "(no signals available today)"


# ── Formatter ─────────────────────────────────────────────────────────────────

def _format_briefing(
    data: dict[str, Any],
    d: date,
    now: str,
    bible_passage: str | None,
    lesson_num: int,
    lesson_topic: str,
    stored_book: dict[str, Any] | None,
    cfg: dict[str, Any],
) -> str:
    ds       = d.strftime("%Y-%m-%d")
    dow      = d.strftime("%A")
    caps     = cfg.get("caps", {})
    para_cap = max(2, int(caps.get("lesson_paragraphs", 4)))

    out: list[str] = [
        f"# Alfred Daily Briefing — {dow}, {ds}",
        f"_Generated: {now}_",
        "",
    ]

    def section(header: str, *body: str) -> None:
        out.append(f"## {header}")
        out.append("")
        for line in body:
            out.append(line)
        out.append("")

    # 1. Lesson
    if is_enabled("lesson", cfg):
        paras = [p.strip() for p in (data.get("lesson") or []) if p and p.strip()]
        out.append("## Today's Lesson")
        out.append("")
        for para in paras[:para_cap]:
            out.append(para)
            out.append("")

    # 2. Practice
    if is_enabled("practice", cfg):
        section("Practice for Today", (data.get("practice") or "").strip())

    # 3. Food for thought
    if is_enabled("food_for_thought", cfg):
        section("Food for Thought", (data.get("food_for_thought") or "").strip())

    # 4. Bible reading
    if is_enabled("bible", cfg) and bible_passage:
        section("Bible Reading Today", bible_passage)

    # 5. Scripture for mindset
    if is_enabled("scripture", cfg):
        sv    = data.get("scripture_for_mindset") or {}
        verse = (sv.get("verse") or "").strip()
        ref   = (sv.get("reference") or "").strip()
        if verse:
            out.append("## Scripture for Mindset")
            out.append("")
            out.append(f'> "{verse}"')
            if ref:
                out.append(f"> — {ref}")
            out.append("")

    # 6. Watch later
    if is_enabled("watch_later", cfg):
        watch_cap = int(get_cap("watch_later", "cap", 2, cfg))
        watch     = [w for w in (data.get("watch_later") or []) if w.get("title")]
        out.append("## Watch Later")
        out.append("")
        if watch:
            for w in watch[:watch_cap]:
                title = (w.get("title") or "").strip()
                url   = (w.get("url") or "").strip()
                out.append(f"- [{title}]({url})" if url else f"- {title}")
        else:
            out.append("_(nothing queued today)_")
        out.append("")

    # 7. Book of the month
    if is_enabled("book_of_month", cfg):
        bom_data = stored_book or (data.get("book_of_month") or {})
        title    = (bom_data.get("title") or "").strip()
        author   = (bom_data.get("author") or "").strip()
        reason   = (bom_data.get("reason") or "").strip()
        if title:
            out.append("## Book of the Month")
            out.append("")
            b_line = f"**{title}**" + (f" by {author}" if author else "")
            out.append(b_line)
            if reason:
                out.append(f"_{reason}_")
            out.append("")

    # 8. Civics
    if is_enabled("civics", cfg):
        text = (data.get("civics") or "").strip()
        if text:
            section("Civics / Government", text)

    # 9. World affairs
    if is_enabled("world_affairs", cfg):
        text = (data.get("world_affairs") or "").strip()
        if text:
            section("World Affairs", text)

    # 10. Market awareness
    if is_enabled("market", cfg):
        text = (data.get("market") or "").strip()
        if text:
            section("Market Awareness", text)

    # 11. Command / networking lesson
    if is_enabled("command_lesson", cfg):
        cl      = data.get("command_lesson") or {}
        lesson  = (cl.get("lesson") or "").strip()
        example = (cl.get("example") or "").strip()
        if lesson:
            topic_label = lesson_topic or (cl.get("topic") or "").strip()
            out.append("## Command / Networking Lesson")
            out.append("")
            if topic_label:
                out.append(f"**{topic_label}**")
                out.append("")
            out.append(lesson)
            if example:
                out.append("")
                for cmd in example.splitlines():
                    cmd = cmd.strip()
                    if cmd:
                        out.append(f"  `{cmd}`")
            out.append("")

    # 12. Quick quiz
    if is_enabled("quiz", cfg):
        qz       = data.get("quiz") or {}
        question = (qz.get("question") or "").strip()
        answer   = (qz.get("answer") or "").strip()
        if question:
            out.append("## Quick Quiz")
            out.append("")
            out.append(f"**Q:** {question}")
            if answer:
                out.append(f"_A: {answer}_")
            out.append("")

    out += ["---", "_Alfred — run `alfred briefing-run` for a fresh fetch_"]
    return "\n".join(out) + "\n"


# ── Fallback (no API key or LLM error) ───────────────────────────────────────

def _render_fallback(
    items: list[dict[str, Any]],
    d: date,
    now: str,
    cfg: dict[str, Any],
    error: str | None = None,
) -> str:
    ds  = d.strftime("%Y-%m-%d")
    dow = d.strftime("%A")

    out: list[str] = [
        "# Alfred Daily Briefing",
        f"{dow}, {ds}",
        f"Generated: {now}",
        "",
    ]

    if error:
        out += [
            f"AI synthesis unavailable — falling back to ranked highlights (reason: {error}).",
            "",
        ]
    elif not os.environ.get("ANTHROPIC_API_KEY"):
        out += [
            "AI synthesis unavailable — showing ranked highlights from today's sources.",
            "",
        ]

    if is_enabled("bible", cfg):
        out += ["## Bible Reading Today", get_today_reading(), ""]

    if is_enabled("command_lesson", cfg):
        _, topic = get_today_topic()
        out += ["## Command / Networking Lesson", topic, ""]

    out.append("## Top Signals Today")
    if not items:
        out += ["", "No signals available today."]
    else:
        for item in items[:10]:
            title  = (item.get("title") or "").strip() or "Untitled"
            source = (item.get("source_name") or "").strip() or "Unknown source"
            score  = item.get("score", 0)
            url    = (item.get("url") or "").strip()
            lines  = ["", f"- {title}", f"  {source} · score {score}"]
            if url:
                lines.append(f"  {url}")
            out += lines

    return "\n".join(out) + "\n"
