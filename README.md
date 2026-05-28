# Alfred v1

Personal CLI orchestration system — projects, tasks, content, learning, prompts,
agent visibility, lead ops, daily briefings, websites, and Shopify from one entry point.

```bash
alfred hq            # morning opener — all agents + GOTHAM STATE
alfred project-list  # overview layer — projects with task progress
alfred task-board    # execution layer — grouped board
alfred briefing-run --send  # daily briefing → Telegram
```

## Install

```bash
pip install -e .
```

Optional extras:

```bash
pip install -e ".[briefings]"  # daily briefing pipeline (feedparser + anthropic)
pip install -e ".[youtube]"    # YouTube upload
pip install -e ".[websites]"   # static site builder
pip install -e ".[dev]"        # pytest + dev tools
```

## First run

```bash
alfred init-db       # initialize database and print SHA256 baseline
alfred area-list     # print valid area slugs
alfred agent-list    # verify agent registry
```

## Docs

- `docs/HANDBOOK.md` — full command reference and system model
- `docs/schema.md` — database schema reference
- `docs/workflows.md` — daily operator playbooks
