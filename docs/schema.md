# Alfred v1 — Database Schema Reference

> Version: 1.2 — 2026-05-27  
> Authoritative column-level reference for `data/alfred.db`.  
> Source of truth: `src/alfred/db.py` — update both together.  
> All tables use **soft delete** (`is_deleted = 0`). Records are never physically removed.

---

## Table Index

| Table | Module | Purpose |
|-------|--------|---------|
| `projects` | `projects.py` | Initiative containers — stage, ownership, direction |
| `tasks` | `tasks.py` | Execution layer — active, scheduled, delegated work |
| `content_tasks` | `content.py` | SQLite content artifact pipeline (local tracking) |
| `learning_paths` | `learning.py` | Learning path containers |
| `learning_items` | `learning.py` | Individual learning topics and resources |
| `ronin_upgrades` | — (legacy table, retained for existing data) | Security upgrade ideation records; no active CLI surface |
| `memory_links` | `memory.py` | Reference links (Notion, Obsidian, web) |
| `prompt_runs` | `prompts.py` | Prompt run log |
| `content_projects` | — | Legacy table, retained for existing data. No active CLI. Use `projects` for new initiatives. |

---

## `projects`

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
name        TEXT NOT NULL
area        TEXT                           -- primary area slug (e.g. "ops")
tags        TEXT                           -- comma-separated secondary labels
status      TEXT DEFAULT 'active'          -- active | paused | done | archived
priority    TEXT DEFAULT 'medium'          -- critical | high | medium | low
pinned      INTEGER DEFAULT 0              -- 1 = float to top of list views
scheduled   TEXT                           -- planned execution start (YYYY-MM-DD)
description TEXT
notes       TEXT
is_deleted  INTEGER DEFAULT 0
created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

---

## `tasks`

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
project_id  INTEGER                        -- FK → projects.id (nullable)
title       TEXT NOT NULL
area        TEXT                           -- primary area slug
tags        TEXT                           -- comma-separated; display-state tags: blocked, delegated, waiting, in-progress
status      TEXT DEFAULT 'open'            -- open | done
priority    TEXT DEFAULT 'medium'          -- critical | high | medium | low
pinned      INTEGER DEFAULT 0
scheduled   TEXT                           -- planned execution start (YYYY-MM-DD)
due_date    TEXT                           -- user-facing label: "deadline" (YYYY-MM-DD)
done_at     TEXT
notes       TEXT
is_deleted  INTEGER DEFAULT 0
created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

**Display-state tags** (presentation layer — derived from `tags` column, not stored as `status`):

| Tag value | Display state | Board bucket |
|-----------|--------------|-------------|
| `blocked` | BLOCKED | BLOCKED |
| `delegated` | DELEGATED | WAITING |
| `waiting` | WAITING | WAITING |
| `in-progress` | IN PROGRESS | IN PROGRESS |
| *(none)* | OPEN | OPEN |

**Note on `due_date` naming:** The DB column is `due_date` for historical reasons. All user-facing surfaces display it as `Deadline`. See `HANDBOOK.md` canonical vocabulary section.

---

## `content_tasks`

SQLite-side content artifact tracker. Independent from the Notion pipeline — no automatic sync.

```sql
id                  INTEGER PRIMARY KEY AUTOINCREMENT
content_project_id  INTEGER                        -- FK → content_projects.id (nullable, legacy)
title               TEXT NOT NULL
type                TEXT
status              TEXT DEFAULT 'idea'             -- idea | scripted | filmed | edited | scheduled | published
priority            TEXT DEFAULT 'medium'
scheduled           TEXT                            -- planned execution start (YYYY-MM-DD)
due_date            TEXT                            -- user-facing label: "deadline"
published_date      TEXT
notes               TEXT
is_deleted          INTEGER DEFAULT 0
created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

**Note:** `content_tasks` and the Notion pipeline use separate status systems. See `HANDBOOK.md` — "Two separate content status systems".

---

## `learning_paths`

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
name        TEXT NOT NULL
description TEXT
status      TEXT DEFAULT 'active'           -- active | paused | done | archived
priority    TEXT DEFAULT 'medium'
pinned      INTEGER DEFAULT 0
is_deleted  INTEGER DEFAULT 0
created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

---

## `learning_items`

```sql
id           INTEGER PRIMARY KEY AUTOINCREMENT
path_id      INTEGER                         -- FK → learning_paths.id
topic        TEXT NOT NULL
resource_url TEXT
status       TEXT DEFAULT 'todo'             -- todo | in-progress | done
priority     TEXT DEFAULT 'medium'
notes        TEXT
is_deleted   INTEGER DEFAULT 0
created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
completed_at TEXT
```

---

## `ronin_upgrades`

Legacy table — retained for existing data. No active CLI surface. Actionable security work goes in tasks with `area=ronin`.

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
area        TEXT                            -- detection | scoring | automation | hardening | reporting | networking | general
tags        TEXT
title       TEXT NOT NULL
priority    TEXT DEFAULT 'medium'           -- critical | high | medium | low
pinned      INTEGER DEFAULT 0
status      TEXT DEFAULT 'idea'             -- idea | planned | in-progress | done
next_action TEXT
notes       TEXT
is_deleted  INTEGER DEFAULT 0
created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

---

## `memory_links`

```sql
id           INTEGER PRIMARY KEY AUTOINCREMENT
label        TEXT NOT NULL
url_or_path  TEXT NOT NULL
source       TEXT DEFAULT 'other'           -- notion | obsidian | web | other
area         TEXT
tags         TEXT
priority     TEXT DEFAULT 'medium'
pinned       INTEGER DEFAULT 0
notes        TEXT
is_deleted   INTEGER DEFAULT 0
created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

---

## `prompt_runs`

```sql
id           INTEGER PRIMARY KEY AUTOINCREMENT
label        TEXT
area         TEXT
tags         TEXT
prompt_text  TEXT
output_notes TEXT
tool         TEXT DEFAULT 'claude'
priority     TEXT DEFAULT 'medium'
pinned       INTEGER DEFAULT 0
is_deleted   INTEGER DEFAULT 0
created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

---

## `content_projects` (legacy)

Retained for existing linked records. No active CLI commands. Use `projects` table for all new initiatives.

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
title       TEXT NOT NULL
area        TEXT
tags        TEXT
platform    TEXT
status      TEXT DEFAULT 'active'
priority    TEXT DEFAULT 'medium'
pinned      INTEGER DEFAULT 0
description TEXT
notes       TEXT
is_deleted  INTEGER DEFAULT 0
created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

---

## Cross-cutting conventions

**Area model:**
- `area` — single primary slug (one word: `ops`, `content`, `ronin`). Navigation and filtering.
- `tags` — comma-separated secondary labels. Extended findability.
- Valid primary areas: `alfred`, `basketball`, `content`, `instagram`, `learning`, `music-video`, `ops`, `ronin`, `tiktok`, `vlog`
- Run `alfred area-list` to print current valid areas.

**Priority:**
- Values: `critical` | `high` | `medium` | `low`
- Urgency score: 1–19. Used for sort order. `critical + pinned + overdue = 19`.

**Delegation tag:**
- The `alfred` tag is a reserved delegation marker in the `tags` column.
- In list views it renders as `⚙` and is stripped from the tag string.
- In show/detail views it is displayed in full.

**`scheduled` field:**
- Available on `tasks`, `projects`, and `content_tasks`.
- Stores when execution is planned (YYYY-MM-DD). Distinct from `due_date` (deadline).
- Both fields are independent — a record may have either, both, or neither.
