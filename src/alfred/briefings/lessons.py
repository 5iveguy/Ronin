"""
briefings/lessons.py — Daily command/networking lesson topic rotation.

12 topic categories rotate on a daily basis. The current topic is passed to
Claude as context; Claude generates the actual lesson text and example commands.

State lives in data/config/briefing_state.json under the 'command_lesson' key.
"""

from __future__ import annotations

from datetime import date

LESSON_TOPICS: list[str] = [
    "Terminal and shell basics — commands, flags, and how the shell works",
    "Linux navigation — cd, ls, pwd, find, and directory tree structure",
    "File operations — cp, mv, rm, mkdir, tar, and permission-safe transfers",
    "Text processing — grep, find, sed, and awk for practical filtering",
    "SSH, scp, rsync, and Linux permissions (chmod, chown, groups, sudo)",
    "Browser-based web research — search operators, dev tools, and URL structure",
    "curl — practical HTTP/API fetching and debugging from the terminal",
    "Command formatting, quoting, piping, and output redirection",
    "Networking fundamentals — IP addresses, ping, traceroute, and DNS resolution",
    "Secure web habits on Linux — HTTPS, certs, VPN awareness, and safe defaults",
    "Nmap basics — host discovery, port scanning, service detection, safe local practice",
    "Wireshark basics — packet capture, display filters, and reading network traffic",
]

TOPIC_COUNT = len(LESSON_TOPICS)  # 12


def get_today_topic() -> tuple[int, str]:
    """
    Return (1-based display number, topic string).
    Advances the topic index once per calendar day on the first call of the day.
    State lives in briefing_state.json under 'command_lesson'.
    """
    from .tracks import load_state, save_state

    state = load_state()
    today = date.today().isoformat()
    ts = state.setdefault(
        "command_lesson",
        {"topic_index": -1, "last_advanced_date": None, "done_today_date": None},
    )

    if ts.get("last_advanced_date") != today:
        current = ts.get("topic_index", -1)
        ts["topic_index"] = (current + 1) % TOPIC_COUNT
        ts["last_advanced_date"] = today
        save_state(state)

    idx = ts["topic_index"]
    return idx + 1, LESSON_TOPICS[idx]
