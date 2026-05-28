# Alfred v1 — Workflow Guide

> Practical operator playbooks for the most common Alfred workflows.  
> For command reference: `HANDBOOK.md`. For DB schema: `schema.md`.

---

## Morning Opener

Run this first, before opening tasks or checking anything else.

```bash
alfred hq                           # all agents + GOTHAM STATE in one view
alfred briefing-run --send          # full briefing pipeline → Telegram
```

`alfred hq` shows:
- Ronin security posture (incidents + service status)
- Alfred task state (critical/high counts, overdue, today's tasks)
- Maya lead engine (uncalled count, target)
- Elena booking agent (lead count, port status)
- Briefing pipeline (last run date, Bible track state)
- DB SHA256 fingerprint (baseline integrity check)

---

## Daily Execution Loop

```bash
alfred task-board                   # grouped by state: OPEN / IN PROGRESS / WAITING / BLOCKED
alfred task-list                    # flat linear list if you prefer that view
alfred task-list --all              # include completed tasks
```

**Triage order:** BLOCKED → OPEN (critical) → OPEN (high) → IN PROGRESS → WAITING

Mark work in progress by adding the `in-progress` tag via `alfred task-update <id>`.  
Mark blocked by adding the `blocked` tag.

---

## Project Deep-Dive

```bash
alfred project-list                 # overview layer — stage, task progress
alfred project-show <id>            # full detail + SHA256 fingerprint
alfred task-list --area ops         # tasks filtered to that area
alfred task-board --tag client:drake  # board filtered to a client
```

---

## Content Pipeline (Notion — Hermes-integrated)

The Notion content pipeline is separate from local SQLite `content_tasks`. It is the production pipeline for scripted content going through enrichment → scripting → publishing.

### Creating a new idea

```bash
alfred notion-create-from-preset --preset basketball --title "LeBron's Legacy"
alfred notion-create-from-preset --preset movies --title "Dune 3 Review" --priority High
alfred notion-create-from-preset --preset short-form --title "Quick take on X" --platform TikTok
```

Available presets: `basketball`, `movies`, `tv`, `podcasts`, `short-form`

### Checking the pipeline

```bash
alfred notion-list                          # all items
alfred notion-list --high-priority          # Priority = High
alfred notion-list --ready-to-script        # Status = Ready for Revision (Hermes-enriched, awaiting script)
alfred notion-list --published-this-week    # published in last 7 days
alfred notion-list --search "LeBron"        # title fragment search
```

### Publishing

```bash
alfred notion-publish <identifier>
alfred notion-publish <identifier> --url https://youtu.be/abc --platform youtube --date 2026-05-27
```

> **Note:** `--url`, `--platform`, `--date` write to Notion only if the matching columns exist.  
> Run `alfred notion-doctor` first to verify your Notion database setup.

### Platform adaptation plan (v1)

```bash
alfred notion-platform-add <identifier> --platform tiktok
```

Prints a platform adaptation guide. Does not write to Notion in v1.

---

## Content Pipeline (SQLite — local artifact tracking)

For tracking local content artifacts independently of Notion.

```bash
alfred content-add
alfred content-list [--status scripted]
alfred content-show <id>
alfred content-update <id>
alfred content-delete <id>
```

Status values: `idea → scripted → filmed → edited → scheduled → published`

> These statuses are independent from the Notion pipeline statuses.  
> No automatic sync between them.

---

## Lead Session (Maya)

```bash
alfred maya-target                  # confirm current industry/city/limit

# If scraping a new target:
alfred maya-set industry plumber
alfred maya-set city "Los Angeles"
alfred maya-run                     # triggers scraper (up to 300s)
# ⚠ Re-set state/zip after maya-run — Maya strips them on each run:
# alfred maya-set state CA
# alfred maya-set zip 90210

alfred maya-calls --open --top      # prioritized uncalled list
alfred maya-called 3                # mark lead 3 as called
alfred maya-rotate                  # re-sort: uncalled first
```

---

## Security Posture Check (Ronin)

Ronin = Personal Integrity & Operational Monitoring System. The Operator decides. Ronin enforces.

```bash
alfred hq                           # GOTHAM STATE + incident count at a glance
alfred ronin status                 # CLI, DB, baseline, service status
alfred ronin incidents              # any new incidents since last check
alfred ronin scan alfred            # scan this repo
alfred ronin scan --all-agents      # scan entire agent fleet
```

GOTHAM STATE ladder: `RED` (critical or Ronin offline) → `ELEVATED` (overdue or ≥3 high) → `WATCH` (high tasks open) → `CLEAR`

---

## DB Integrity Verification

```bash
alfred hq                           # DB SHA256 shown in footer
alfred perf                         # benchmark commands + DB SHA256
```

Compare the hash against your last known good baseline. If it changes unexpectedly, use `alfred ronin scan alfred` to inspect.

Record fingerprints (`alfred task-show <id>`) provide per-record tamper detection via SHA256 of key fields.

---

## Learning Workflow

```bash
alfred learning-today               # active in-progress items
alfred learning-list --status todo  # backlog
alfred learning-start <id>          # mark in-progress
alfred learning-done <id>           # mark complete
```

---

## Briefing Configuration

```bash
alfred briefing-config-show                # current model, track states, caps
alfred briefing-track-show                 # all tracks + on/off/done
alfred briefing-track-enable bible         # turn on a track
alfred briefing-track-disable plex         # turn off a track
alfred briefing-track-done market          # mark done for today
alfred briefing-book-set "Book" "Author"   # set book of the month
```

---

## Workflow Design Rules

These rules keep Alfred operationally coherent:

1. **Tasks are the execution layer.** If it requires action, it should be a task.
2. **Projects are containers, not execution surfaces.** Use them for stage/progress visibility, not actionable tracking.
3. **Content records are publishing artifacts**, not a second project system.
4. **Tags differentiate, status executes.** Don't use tags to simulate status.
5. **Security work belongs in tasks.** Use `task-add` with `area=ronin` for all actionable security items.
6. **Notion pipeline is separate from SQLite.** No sync exists. Pick the right surface for the task.
7. **`alfred hq` first.** Run it before the work session to establish situational awareness.
