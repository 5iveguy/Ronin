"""
alfred.helpbot — Future multi-channel HelpBot for GetAssista.

STATUS: Architecture placeholder. Not yet active.

DESIGN PRINCIPLES
-----------------
- Alfred is the authority on business knowledge, tone, and support rules.
- Channel adapters (Telegram, Discord, WhatsApp) are thin wrappers.
- All retrieval, routing, and escalation logic lives inside Alfred.
- Channels call alfred.helpbot.service — they do not own business logic.

PLANNED STRUCTURE
-----------------
  alfred/helpbot/
    knowledge.py  ← FAQ store, retrieval, confidence scoring
    router.py     ← intent detection, escalation rules, fallback policy
    service.py    ← main entry point for all channel adapters
    channels/
      telegram.py ← Telegram bot adapter
      discord.py  ← Discord slash commands adapter
      whatsapp.py ← WhatsApp Business API adapter

FUTURE USER MEMORY (lightweight, opt-in)
-----------------------------------------
  data/helpbot/users/{user_id}.json:
    display_name, preferred_topics, tone_preference, unresolved_questions
  Scoped to GetAssista service interactions only.

ESCALATION POLICY
-----------------
  confidence < 0.6 → "I'll get back to you within 24 hours."
  outside hours    → office-hours message
  all escalations  → logged to data/helpbot/escalations.jsonl

TO ACTIVATE
-----------
  1. Build data/helpbot/faq.yaml with Q&A content.
  2. Implement knowledge.py search logic.
  3. Build one channel adapter (Telegram is simplest).
  4. Add helpbot commands to alfred/cli.py.
  5. Set HELPBOT_TELEGRAM_TOKEN env var.
"""
