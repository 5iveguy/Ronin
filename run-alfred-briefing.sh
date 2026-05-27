#!/usr/bin/env bash
set -euo pipefail

cd /home/admin/alfred-v1
source venv/bin/activate
export ANTHROPIC_API_KEY=your_key_here
export TELEGRAM_BOT_TOKEN=your_bot_token_here
export TELEGRAM_CHAT_ID=your_chat_id_here

alfred briefing-run --send
