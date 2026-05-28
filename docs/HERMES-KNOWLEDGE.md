# Hermes Knowledge Base

Purpose:
This file tracks operator capability for Alfred and future Hermes-guided growth.
It is the central knowledge-state file for skills, confidence, and next drills.
It is not a second task system, not a second handbook, and not a duplicate workflow layer.

## How this fits Alfred

- `docs/HANDBOOK.md` = Alfred system and workflow reference
- live CLI help = current command truth
- `docs/HERMES-KNOWLEDGE.md` = operator skill state and growth map

## Update rules

1. Update this file after real work, debugging, shipping, or drills.
2. Move skills upward only when repeatable in real usage.
3. Keep entries concrete and command-level where possible.
4. Do not store long tutorials here; store capability state and next edges.
5. Keep terminology aligned with Alfred’s live command model.

## Skill: Git - Daily Loop
Last updated: 2026-05-27

Context:
Core version-control rhythm for Alfred changes.

I can do confidently:
- Check repo state with `git status`
- Stage changes with `git add .`
- Commit with a short clear message
- Push current work to the private remote
- Read simple history with `git log --oneline`

I'm 50/50 on:
- Knowing when to amend vs create a new commit
- Undoing the last commit safely
- Reading more detailed log graphs

I don't know yet:
- Interactive rebase
- Release tagging strategy
- Strong recovery patterns for bigger Git mistakes

Next drills:
- Practice one clean `status -> add -> commit -> push` cycle daily
- Read `git log --oneline --graph --decorate` after each session

## Skill: GitHub + SSH
Last updated: 2026-05-27

Context:
Trust path between local machine and private GitHub repos.

I can do confidently:
- Generate an ed25519 SSH key
- Show the public key
- Add the public key to GitHub
- Test auth with `ssh -T git@github.com`
- Push to a private repo over SSH

I'm 50/50 on:
- Diagnosing auth vs branch-name problems
- Explaining the public/private key relationship clearly

I don't know yet:
- Managing multiple GitHub identities with `~/.ssh/config`
- Rotating keys cleanly across machines

Next drills:
- Rehearse full SSH setup from memory
- Check `git remote -v` before pushing

## Skill: Shell - Navigation and Inspection
Last updated: 2026-05-27

Context:
Base shell fluency for working inside Alfred safely and quickly.

I can do confidently:
- Move through directories with `cd`
- Check location with `pwd`
- List files with `ls` and `ls -al`
- Read files with `cat`, `head`, and `tail`

I'm 50/50 on:
- Choosing the best inspection command quickly
- Using pipes and redirects smoothly

I don't know yet:
- Strong shell composition habits
- Reusable shell helpers for frequent operator flows

Next drills:
- Move from `~` to `~/alfred-v1/docs` without tab completion
- Inspect the same file with `cat`, `head`, and `tail`

## Skill: grep - Text Search
Last updated: 2026-05-27

Context:
Fast text search for code, logs, and docs.

I can do confidently:
- Search a file for a string
- Use `grep -i`
- Use `grep -n`
- Search recursively with `grep -R`
- Exclude matches with `grep -v`

I'm 50/50 on:
- Regex anchors like `^` and `$`
- Keeping searches targeted instead of noisy

I don't know yet:
- Strong regex fluency
- Advanced search patterns across larger repos

Next drills:
- Find every use of `task-board` with line numbers
- Find every mention of `Fingerprint` under `src/`

## Skill: find - File Discovery
Last updated: 2026-05-27

Context:
File discovery and targeted inspection.

I can do confidently:
- Find files by name with `find . -name`
- Filter by `-type f` and `-type d`
- Limit depth with `-maxdepth`
- Find recent files with `-mtime`

I'm 50/50 on:
- Combining `find` with `-exec`
- Knowing when `find` is better than recursive grep

I don't know yet:
- Complex compound predicates
- Safe cleanup flows using `-delete`

Next drills:
- Find all Markdown files in docs
- Find all Python files under `src/alfred`

## Skill: grep + find combos
Last updated: 2026-05-27

Context:
Targeted repo searching with less noise.

I can do confidently:
- Combine `find` with `grep` for targeted searches
- Search only `.py` or `.md` files when needed

I'm 50/50 on:
- Choosing `grep -R` vs `find ... -exec grep`
- Writing clean combos under pressure

I don't know yet:
- Reusable search helpers and xargs patterns

Next drills:
- Search only Python files for `project-list`
- Search only Markdown files for `GOTHAM STATE`

## Skill: Alfred - Operator Workflow
Last updated: 2026-05-27

Context:
Using Alfred in its intended layered model.

I can do confidently:
- Use `alfred hq` as the morning opener
- Use `alfred project-list` for overview
- Use `alfred task-list` for linear execution
- Use `alfred task-board` for grouped active work

I'm 50/50 on:
- Designing new commands that stay cohesive with the active model
- Auditing help text and output consistency

I don't know yet:
- Final Hermes integration model
- Broader automation patterns around Alfred

Next drills:
- Explain the role of `hq`, `project-list`, `task-list`, and `task-board`
- After each Alfred change, verify help text and one real output surface

## Skill: Verification and Hardening
Last updated: 2026-05-27

Context:
Final-pass review for quality, function, and trust.

I can do confidently:
- Run a hard final check mentally
- Verify visible command behavior after a change
- Look for consistency issues across related surfaces

I'm 50/50 on:
- Building a repeatable hardening checklist
- Catching edge cases before real use

I don't know yet:
- A stable final-review ritual I never skip
- A mature verification framework across code, docs, and workflows

Next drills:
- After a change, verify code path, help text, visible output, and one edge case
- Refine a tiny final-pass checklist after each use

## Skill: Hermes — Content Pipeline
Last updated: 2026-05-27

Context:
Understanding and operating the Hermes-integrated Notion content pipeline.
Hermes is the orchestration and enrichment layer — it reads Alfred config,
enriches content metadata, and moves records through the production lifecycle.

I can do confidently:
- Create content ideas using presets: `alfred notion-create-from-preset --preset basketball --title X`
- List and filter the Notion pipeline: `alfred notion-list --high-priority`, `--ready-to-script`, `--published-this-week`
- Mark content published: `alfred notion-publish <id> --url X --platform X --date X`
- Verify Notion setup: `alfred notion-doctor`
- Understand the lifecycle: Idea → Ready for Revision → Scripted → In Production → Published
- Read and edit `data/config/hermes.yaml` for preset and workflow config

I'm 50/50 on:
- Adding a new preset to `hermes.yaml` without breaking existing ones
- Understanding exactly which Notion columns must exist for which writes to succeed
- The difference between SQLite `content_tasks` statuses and Notion pipeline statuses in practice
- When to use `notion-create` vs `notion-create-from-preset`

I don't know yet:
- The full Hermes agent integration model (how an external Hermes agent calls Alfred commands)
- How `generation_fields` (script, animaker_scenes, edit_plan, shorts_variants) are populated in practice
- How to wire a new automation step into the Hermes workflow config
- The V2 path for `notion-platform-add` (Platform Executions sub-database)

Next drills:
- Create one content idea end-to-end: `notion-create-from-preset` → `notion-list --ready-to-script` → `notion-publish`
- Run `alfred notion-doctor` and verify each optional production pipeline field
- Add a new preset to `hermes.yaml` and test with `--dry-run`
- Explain what happens at each lifecycle stage and which command moves a record forward

## Skill: Staleness Discipline
Last updated: 2026-05-27

Context:
Keeping knowledge, docs, and debug notes accurate over time.

I can do confidently:
- Recognize when a "Known Limitations" section might be stale after code changes
- Check actual code behavior before trusting docs
- Update docs when behavior changes

I'm 50/50 on:
- Building a habit of checking debug docs after each feature implementation
- Knowing which docs to update and in what order

I don't know yet:
- A reliable checklist for "docs to touch whenever I ship a feature"

Next drills:
- After every Notion command change: verify `debugging/agents-and-notion.md` Known Limitations
- After every DB change: update `docs/schema.md` and `tests/conftest.py`
