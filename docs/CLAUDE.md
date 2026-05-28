# Alfred v1 — Docs Layer Guide

> This file orients Claude Code and agents operating inside the `docs/` context.  
> Master system prompt: `/CLAUDE.md` (repo root)  
> Full operator handbook: `HANDBOOK.md`

---

## What lives in `docs/`

| File | Purpose |
|------|---------|
| `HANDBOOK.md` | Complete operator reference — all commands, modules, workflows, and config |
| `schema.md` | DB column-level reference for `data/alfred.db` |
| `workflows.md` | Practical playbooks for common operator workflows |
| `HERMES-KNOWLEDGE.md` | Operator skill state and Hermes integration growth map |
| `debugging/` | Subsystem-specific debug notes and integration boundaries |

---

## Documentation truthfulness rule

Every doc must reflect reality. If behavior changes:
- Update `HANDBOOK.md` command reference and relevant sections
- Update `schema.md` if DB columns change
- Update `HERMES-KNOWLEDGE.md` skill state after real workflow use
- Remove stale examples, old field names, and placeholder warnings

The operator trusts docs as the source of truth. Stale docs break that trust.

---

## Update triggers

| What changed | What to update |
|---|---|
| New or modified command | HANDBOOK command reference + help text in `cli.py` |
| DB column added/removed | `schema.md` + `db.py` + `conftest.py` |
| Notion pipeline behavior changed | HANDBOOK Notion section + `debugging/agents-and-notion.md` |
| New agent or config path | HANDBOOK agent ecosystem table + `agents.yaml` |
| Skill practiced or verified | `HERMES-KNOWLEDGE.md` corresponding skill section |
