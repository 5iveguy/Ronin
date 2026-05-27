"""
briefings/telegram.py — Send briefing content to Telegram.

Setup:
    export TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
    export TELEGRAM_CHAT_ID=987654321

FUTURE (WhatsApp): add get_whatsapp_config() in config.py + send_whatsapp() here.
FUTURE (social):   Hermes could call content-create after parsing high-score items.
                   Alfred must explicitly expose that workflow first.
"""

from __future__ import annotations
import sys

try:
    import requests as _req
    _REQUESTS = True
except ImportError:
    _REQUESTS = False

from .config import get_telegram_config

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_LEN      = 4000


def send_briefing(text: str, verbose: bool = False) -> bool:
    """Send briefing text to Telegram. Returns True on success."""
    config = get_telegram_config()
    if config is None:
        print("Telegram not configured.\n  export TELEGRAM_BOT_TOKEN=...\n  export TELEGRAM_CHAT_ID=...", file=sys.stderr)
        return False
    if not _REQUESTS:
        print("'requests' required. Run: pip install requests", file=sys.stderr)
        return False
    token, chat_id = config
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN] + "\n\n…[truncated — see data/briefings/daily/]"
    try:
        resp = _req.post(TELEGRAM_API.format(token=token),
                         json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
                         timeout=15)
        resp.raise_for_status()
        if verbose: print(f"  [telegram] sent OK → chat_id={chat_id}")
        return True
    except Exception as exc:
        print(f"  Telegram send failed: {exc}", file=sys.stderr)
        return False
