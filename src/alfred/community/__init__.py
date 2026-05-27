"""
alfred.community — Future community and social interaction surfaces.

STATUS: Architecture placeholder. Not yet active.

PLANNED FEATURES
----------------
- Discord server Q&A and community interaction
- Lightweight user memory for recurring members (opt-in)
- Social publishing hooks (cross-posting content to platforms)

USER PROFILES (opt-in, lightweight)
-------------------------------------
  data/community/users/{platform_id}.json:
    {display_name, platform, preferred_topics, tone_preference, first_seen, interaction_count}
  Not surveillance. A preference store to improve relevance.

DISCORD BOT NOTES
-----------------
  - Register via Discord Developer Portal
  - Required intents: guilds, message_content
  - Preferred: slash commands (/ask, /help, /topic)
  - Minimal permissions: send messages, read messages, use slash commands
  - Route all answers through alfred.helpbot.service

SOCIAL PUBLISHING
-----------------
  Future: alfred community-publish --platform twitter --record <slug>
  Alfred must explicitly own each publishing path before automation touches it.

TO ACTIVATE
-----------
  1. Build alfred/community/profiles.py
  2. Add community commands to alfred/cli.py
  3. Set COMMUNITY_DISCORD_TOKEN env var
"""
