# Alfred Notion Content Operations — System Guide

> **Primary interface:** `content-create`, `content-update`, `content-list`,
> `content-publish`, `content-platform-add` — standalone terminal commands.
> Also available as `alfred notion-*` commands.

---

## 1. System Overview

Alfred's Notion module is a terminal-first content operations CLI.
It manages your content pipeline in Notion from the command line,
without a browser, without a dashboard, without a web app.

### Architecture layers (top to bottom)

```
cli.py / entrypoints.py   ← CLI surface (notion-* / content-* commands)
        ↓
commands.py               ← CLI handlers (argparse → service calls)
        ↓
service.py                ← Business logic (create, update, publish, list, doctor)
        ↓
preset_service.py         ← Hermes preset creation
        ↓
resolver.py               ← Identifier → Notion page ID
        ↓
client.py                 ← Raw Notion API calls (create_page, update_page, query)
        ↓
schema.py                 ← 33 registered fields (PROP, PROP_TYPE, build_properties)
```

---

## 2. Environment setup

```bash
export NOTION_TOKEN="secret_..."
export NOTION_DATA_SOURCE_ID="<database-id>"  # preferred
# OR
export NOTION_DATABASE_ID="<database-id>"     # fallback

alfred notion-doctor   # verify connectivity and column presence
```

---

## 3. Content lifecycle

```
Idea → Ready for Revision → Scripted → In Production → Published
 ↑            ↑                ↑              ↑
Alfred     Hermes enrich    Claude gen    Production tools
creates    + status bump    + script      (Animaker, Canva)
```

---

## 4. Core commands

```bash
# Create
alfred notion-create-from-preset --preset basketball --title "LeBron's Legacy"
alfred notion-create-from-preset --preset movies --title "Dune 3 Review" --priority High
alfred notion-create [title] [--series X] [--priority X] [--dry-run]

# List / search
alfred notion-list
alfred notion-list --high-priority
alfred notion-list --ready-to-script
alfred notion-list --published-this-week
alfred notion-list --search "LeBron"

# Update
alfred notion-update <identifier> [--title X] [--priority X]

# Publish
alfred notion-publish <identifier> --url https://youtu.be/abc --platform youtube --date 2026-05-27

# Platform plan (v1 — plan only, no Notion write)
alfred notion-platform-add <identifier> --platform tiktok

# Verify setup
alfred notion-doctor [--verbose]
alfred notion-platforms
```

Identifiers are Notion page IDs or slugs (from the `Slug / Handle` field).

---

## 5. Available presets

| Preset | Type | Default series | Default priority |
|--------|------|---------------|-----------------|
| `basketball` | YouTube Long | Hot Take | High |
| `movies` | YouTube Long | Review | Medium |
| `tv` | YouTube Long | Recap | Medium |
| `podcasts` | Podcast Episode | Discussion | Medium |
| `short-form` | TikTok / IG Reel | Short Form | Medium |

Add new presets in `data/config/hermes.yaml` under `content.presets`.

---

## 6. Standalone console scripts

The Notion commands are also registered as standalone executables:

```bash
content-create [title]
content-list
content-update <identifier>
content-publish <identifier>
content-platform-add <identifier>
content-doctor
```

These are registered in `pyproject.toml` `[project.scripts]` and point to
`alfred.notion.entrypoints`. They're equivalent to `alfred notion-*`.

---

## 7. Field write dependencies

`notion-publish --url`, `--platform`, and `--date` write to Notion only if the
matching columns (`Publish URL`, `Platform(s)`, `Publish Date`) exist in your
database. Run `alfred notion-doctor` to verify before production use.

`notion-platform-add` is v1 plan-only — it prints a platform adaptation plan
but does not write to Notion. See `content_platform_add()` in `service.py`
for the V2 implementation path (requires a Platform Executions sub-database).

---

## 8. Key files

| File | Purpose |
|------|---------|
| `commands.py` | argparse → service call bridge |
| `entrypoints.py` | `content-*` standalone console script entry points |
| `service.py` | All business logic: create, update, list, publish, doctor |
| `preset_service.py` | Hermes preset creation from `hermes.yaml` |
| `resolver.py` | Resolve slug/ID → Notion page ID |
| `client.py` | Raw Notion API: `create_page`, `update_page`, `query_database` |
| `schema.py` | `PROP` dict, `PROP_TYPE`, `build_properties()`, `WORKFLOW_STATUSES` |
| `platforms.py` | Platform profiles (YouTube, TikTok, IG Reel, etc.) |
| `output.py` | Terminal formatting for list/show output |
