"""
briefings/config.py — All path logic and env resolution for the briefing system.

ALFRED DATA LAYOUT
------------------
  data/
    sources/youtube_channels.yaml
    sources/web_sources.yaml
    config/hermes.yaml
    briefings/inbox/
    briefings/daily/YYYY-MM-DD/
      sources.json   — fetched + normalized items
      ranked.json    — filtered/scored items
      briefing.md    — final markdown
  logs/hermes/

Alfred writes only to data/ and logs/.
Hermes calls `alfred briefing-*` commands — it does not write directly.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path


def _repo_root() -> Path:
    # config.py is at: <root>/src/alfred/briefings/config.py
    # parents[0]=briefings/ [1]=alfred/ [2]=src/ [3]=root
    return Path(__file__).resolve().parents[3]


REPO_ROOT     = _repo_root()
DATA_DIR      = REPO_ROOT / "data"
LOGS_DIR      = REPO_ROOT / "logs"
SOURCES_DIR   = DATA_DIR / "sources"
CONFIG_DIR    = DATA_DIR / "config"
BRIEFINGS_DIR = DATA_DIR / "briefings"
INBOX_DIR     = BRIEFINGS_DIR / "inbox"
DAILY_DIR     = BRIEFINGS_DIR / "daily"
HERMES_LOG    = LOGS_DIR / "hermes"

YOUTUBE_CHANNELS_FILE = SOURCES_DIR / "youtube_channels.yaml"
WEB_SOURCES_FILE      = SOURCES_DIR / "web_sources.yaml"
HERMES_CONFIG_FILE    = CONFIG_DIR  / "hermes.yaml"


def daily_dir(run_date: date | None = None) -> Path:
    d = run_date or date.today()
    return DAILY_DIR / d.strftime("%Y-%m-%d")

def sources_json(run_date: date | None = None) -> Path:
    return daily_dir(run_date) / "sources.json"

def ranked_json(run_date: date | None = None) -> Path:
    return daily_dir(run_date) / "ranked.json"

def briefing_md(run_date: date | None = None) -> Path:
    return daily_dir(run_date) / "briefing.md"

def ensure_daily_dir(run_date: date | None = None) -> Path:
    path = daily_dir(run_date)
    path.mkdir(parents=True, exist_ok=True)
    return path

def ensure_inbox_dir() -> Path:
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    return INBOX_DIR

def ensure_log_dir() -> Path:
    HERMES_LOG.mkdir(parents=True, exist_ok=True)
    return HERMES_LOG


def get_telegram_config() -> tuple[str, str] | None:
    """
    Return (bot_token, chat_id) from env, or None if not configured.
    FUTURE: add get_whatsapp_config() here following the same pattern.
    """
    token   = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if token and chat_id:
        return token, chat_id
    return None
