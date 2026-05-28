# Ronin / Maya / Elena Integration

## System Role Summary

| Agent | Role |
|---|---|
| **Ronin** | Protection / trust layer — filesystem integrity, incident tracking, lockdown |
| **Maya** | Revenue / lead operations — scraper, call list, target config |
| **Elena** | SMS booking / done-for-you lane — Twilio webhook, state machine, client intake |
| **Content systems** | Creation / management / automation — Notion pipeline, presets, briefings |
| **Alfred** | Operator console — unified CLI control plane for all of the above |

---

## What Changed

Three runtime modules added; Ronin namespace corrected.

| File | Type | Purpose |
|---|---|---|
| `src/alfred/ronin_runtime.py` | Core | Ronin cybersecurity runtime — scan, approve, status, lockdown, safe-mode, resume, rebuild-baseline, timeline, incidents, logs |
| `src/alfred/maya_ops.py` | Added | Maya target, set, run, calls, called, rotate, db, clean, reset-day, analyze |
| `src/alfred/elena_ops.py` | Added | Elena health and log visibility (read-only) |
| `src/alfred/cli.py` | Updated | `alfred ronin <subcommand>` nested surface; old flat `ronin-*` commands removed |

---

## Ronin Commands

`alfred ronin` is the canonical cybersecurity surface. All subcommands are nested under it.

| Command | Description |
|---|---|
| `alfred ronin scan [target\|--all-agents]` | Scan a raw path, agent alias (e.g. `alfred`, `maya`), or all agent roots |
| `alfred ronin approve <target>` | Approve a path in the Ronin baseline |
| `alfred ronin status` | Posture: root, CLI, DB, baseline presence + service status + DB counts |
| `alfred ronin lockdown` | Engage Ronin lockdown mode |
| `alfred ronin safe-mode` | Engage Ronin safe mode |
| `alfred ronin resume` | Resume normal operations (exit safe-mode/lockdown) |
| `alfred ronin rebuild-baseline` | Rebuild the integrity baseline |
| `alfred ronin timeline [agent_id] [--limit N]` | Direct SQLite query on events table, agent_id defaults to 1 |
| `alfred ronin incidents [--limit N]` | Direct SQLite query on incidents table |
| `alfred ronin incident <incident_id>` | Incident detail + linked events from DB |
| `alfred ronin logs [--lines N]` | journalctl for ronin.service / ronin-web.service, falls back to log files |

### ronin scan Interface

```
alfred ronin scan /home/admin/alfred-v1       # raw path
alfred ronin scan alfred                       # agent alias → resolves to /home/admin/alfred-v1
alfred ronin scan maya                         # agent alias → resolves to /home/admin/agents/maya_agent1.0
alfred ronin scan elena                        # agent alias → resolves to /home/admin/agents/elena_agent1.0
alfred ronin scan ava                          # agent alias → resolves to /home/admin/agents/ava_agent1.0
alfred ronin scan ronin                        # agent alias → resolves to /home/admin/ronin
alfred ronin scan --all-agents                 # scan all configured agent roots at once
```

- `target` is an optional positional argument; required unless `--all-agents` is set
- Agent aliases are resolved from `data/config/agents.yaml` — any configured agent name is valid
- Raw paths work exactly; unknown names are treated as raw paths
- `--all-agents` deduplicates resolved paths (each path scanned at most once)
- `--all-agents` prints a preflight list, runs each agent sequentially, then prints a clean/flagged/skipped summary
- `--all-agents` exits 0 only if every scan returned exit 0 and nothing was skipped; exits 1 otherwise
- Single-target exit code mirrors Ronin's exact exit code

### Ronin Integration Boundaries

- **Scan**: subprocess `ronin scan <path>` — full Ronin pipeline runs, output is Ronin's
- **Approve**: subprocess `ronin approve <path>` — delegates directly to Ronin CLI
- **Lockdown / safe-mode / resume / rebuild-baseline**: subprocess to Ronin CLI, no Alfred state mutations
- **Status**: read-only inspection of root, CLI, DB, baseline, systemd services
- **Alias resolution**: reads `data/config/agents.yaml` via pyyaml; falls back gracefully if pyyaml unavailable
- **Timeline / incidents**: direct SQLite reads from `/home/admin/ronin/db/ronin_history.db`
- **Services**: `systemctl is-active` (read-only, no mutation)
- **Logs**: `journalctl -u ronin.service` / `journalctl -u ronin-web.service`, then `/home/admin/ronin/logs/api.log`
- **Never**: Alfred does not modify Ronin's DB, restart services, or interpret scan results

---

## Maya Commands

| Command | Description |
|---|---|
| `alfred maya-target` | Show industry / state / city / zip / limit from `config/business.json` |
| `alfred maya-set <key> <value>` | Update industry, state, city, zip, or limit. Validates limit as integer, zip as 5-digit or ZIP+4. |
| `alfred maya-run` | Subprocess `python3 cli.py run` from Maya root (300s timeout) |
| `alfred maya-calls [--open] [--website] [--top] [--reviews]` | Display leads with full-list IDX; filters are display-only |
| `alfred maya-called <IDX>` | Mark lead at 1-based full-list IDX as called in `data/leads.json` |
| `alfred maya-rotate` | Re-sort `data/leads.json`: uncalled by score desc, called at end |
| `alfred maya-db` | Storage overview: file paths, sizes, entry counts for all JSON files |
| `alfred maya-clean` | Remove nameless leads and duplicate phones from `data/leads.json` |
| `alfred maya-reset-day` | Set `called=False` on all leads; no leads deleted |
| `alfred maya-analyze` | Stats: rating, reviews, website coverage, score tiers, freshness |

### Maya JSON Storage Boundaries

- **Config**: `data/config/business.json` — 3 keys: industry, city, limit
- **Rich leads** (call-ops): `data/leads.json` — schema: name, phone, address, city, website, rating, reviews, called, last_seen
- **Storage leads** (scraper raw): `storage/data/leads.json` — schema: name, city, phone, source (different, not used for call ops)
- **Today calls**: `storage/data/today_calls.json` — informational only, shown in maya-db
- **state / zip fields**: stored in `business.json` by Alfred. Maya's native `load_business()` normalises the config to `{industry, city, limit}` on every call, so `state` and `zip` will be stripped from `business.json` whenever `maya-run` (or any Maya CLI operation) triggers `load_business()`. Re-set them with `alfred maya-set` after a scraper run if needed.

`maya-called`, `maya-rotate`, `maya-clean`, `maya-reset-day` all write to `data/leads.json` only. No other files are mutated.

---

## Elena Commands

| Command | Description |
|---|---|
| `alfred elena-health` | server.py presence, leads file presence, port 3000 socket check, status breakdown |
| `alfred elena-logs [--lines N]` | journalctl grep for "elena" (usually empty); falls back to recent lead activity from `elena_leads.json` |

### Elena Boundaries

- Elena has no native CLI and no registered systemd unit
- All Alfred Elena commands are read-only
- `elena-health` uses socket connect to 127.0.0.1:3000 (2s timeout) — does not start, stop, or restart Elena
- `elena-logs` does not tail Elena's Flask output directly (no known log file path); shows recent lead activity as a proxy
- Elena's state machine and SMTP/Twilio config are never read or exposed by Alfred

---

## Parser Registration

All commands registered in `src/alfred/cli.py` → `build_parser()`:

- `alfred ronin <subcommand>` — nested subparser registered after agent section, before Notion section
- Maya section: immediately after Ronin
- Elena section: immediately after Maya
## Dispatch Location

`src/alfred/cli.py` → `main()`:

- Ronin dispatch: `if args.command == "ronin"` → reads `args.ronin_subcommand` → dict `_RONIN_DISPATCH`
- Maya dispatch: dict `_MAYA_OPS`, after Ronin block
- Elena dispatch: two inline `if` statements, after Maya

## Module Locations

| Concern | Module |
|---|---|
| Ronin cybersecurity runtime | `src/alfred/ronin_runtime.py` |
| Maya lead ops | `src/alfred/maya_ops.py` |
| Elena visibility | `src/alfred/elena_ops.py` |
| Agent inventory | `src/alfred/agents.py` |

**`ronin_runtime.py` is the only Ronin module. The old `ronin.py` CRUD upgrade tracker has been removed from the CLI entirely. Ronin means the cybersecurity subsystem only.**

---

## Config / State Paths

| What | Path |
|---|---|
| Ronin DB | `/home/admin/ronin/db/ronin_history.db` |
| Ronin baseline | `/home/admin/ronin/security/ronin_baseline.json` |
| Ronin CLI | `/usr/local/bin/ronin` |
| Ronin logs | `/home/admin/ronin/logs/api.log`, `/home/admin/ronin/ronin.log` |
| Agent config | `/home/admin/alfred-v1/data/config/agents.yaml` |
| Maya config | `/home/admin/agents/maya_agent1.0/config/business.json` |
| Maya rich leads | `/home/admin/agents/maya_agent1.0/data/leads.json` |
| Maya storage leads | `/home/admin/agents/maya_agent1.0/storage/data/leads.json` |
| Maya today calls | `/home/admin/agents/maya_agent1.0/storage/data/today_calls.json` |
| Maya CLI | `/home/admin/agents/maya_agent1.0/cli.py` |
| Elena server | `/home/admin/agents/elena_agent1.0/server.py` |
| Elena leads | `/home/admin/agents/elena_agent1.0/elena_leads.json` |

---

## Scan Boundaries

`alfred ronin scan` passes the resolved path directly to `ronin scan <path>`. Alfred does not interpret results — Ronin's full pipeline runs and outputs directly. Alfred does not modify the baseline, approvals, or quarantine as part of this command.

**Alias resolution** (`_load_agent_paths`): reads `data/config/agents.yaml` via pyyaml at call time. If pyyaml is not installed or the file is missing, aliases silently fall back to raw-path treatment in single-target mode. `--all-agents` fails with a clear message if config cannot be loaded.

**Bulk scan** (`--all-agents`): resolves all `path` values from `agents.yaml`, deduplicates by resolved path (first agent name wins), then calls `ronin scan <path>` for each. Missing paths are logged as skipped and the scan continues. Exit code is 1 if any agent was flagged (non-zero Ronin exit), skipped (path not found), or timed out.

---

## Log / Service Visibility Boundaries

- Alfred reads logs, never writes to them
- `journalctl` calls: `--no-pager`, bounded `-n <lines>`, `--output=short`
- No `--follow` / `-f` mode (no interactive streaming)
- File log fallback: `tail -n <lines>` with 5s timeout
- Service status: `systemctl is-active` only (never start/stop/restart)

---

## Smoke Tests

```bash
# No env vars needed for any of these

alfred ronin status

# scan — raw path
alfred ronin scan /home/admin/alfred-v1

# scan — agent aliases
alfred ronin scan alfred
alfred ronin scan maya
alfred ronin scan elena
alfred ronin scan ava
alfred ronin scan ronin

# scan — bulk
alfred ronin scan --all-agents

# scan — error cases
alfred ronin scan                          # should error: no target and no --all-agents
alfred ronin scan /nonexistent/path        # should error: path not found

alfred ronin incidents
alfred ronin incident inc_1774933889289
alfred ronin timeline 1
alfred ronin logs

alfred maya-target
alfred maya-set industry roofing
alfred maya-set city Phoenix
alfred maya-set limit 40
alfred maya-set limit bad          # should error
alfred maya-set badkey foo         # should error
alfred maya-calls
alfred maya-calls --top
alfred maya-calls --open --website
alfred maya-called 1
alfred maya-called 9999            # should error
alfred maya-rotate
alfred maya-db
alfred maya-clean
alfred maya-reset-day
alfred maya-analyze

alfred elena-health
alfred elena-logs
```

---

## Common Failure Modes

| Symptom | Cause | Fix |
|---|---|---|
| `Error: Ronin DB not found` | DB path moved or Ronin not installed | Verify `/home/admin/ronin/db/ronin_history.db` exists |
| `Error: Ronin CLI not found` | `/usr/local/bin/ronin` missing | Check `which ronin`; reinstall Ronin or update `_RONIN_CLI` |
| `Error: path not found` on ronin scan | Bad path argument or missing agent directory | Use absolute path or verify agent root exists on disk |
| `Error: path not found for agent 'ava'` | Configured agent path doesn't exist | Create the directory or remove the agent from agents.yaml |
| `Error: no agents configured` on --all-agents | agents.yaml missing or pyyaml not installed | Run `pip install pyyaml` and verify agents.yaml exists |
| ronin status services show `unknown` | systemctl unavailable | Expected on non-systemd hosts; non-fatal |
| `Error reading .../business.json` | Maya config malformed | Fix JSON or delete file (defaults will regenerate) |
| `Error: Index N out of range` on maya-called | N > total leads | Run `alfred maya-calls` first to see valid range |
| `No leads. Run: alfred maya-run` | `data/leads.json` missing or empty | Run `alfred maya-run` to scrape |
| `maya-run timed out after 300s` | Scraper hung or network issue | Check Maya scraper logs in Maya root |
| Elena port 3000 not reachable | Elena server not running | Start Elena manually: `python3 server.py` from Elena root |
| `journalctl: no elena-related entries` | Elena has no systemd unit | Normal — falls back to lead activity display |

---

## Debugging Checklist

**Parser wiring**
- `alfred --help` must list `ronin` as a top-level command
- `alfred ronin --help` must list all 11 subcommands
- `alfred ronin scan --help` must show `target` (optional positional) and `--all-agents`

**Missing dependencies**
- `ronin_runtime.py`, `maya_ops.py`, `elena_ops.py` use stdlib only; no pip installs needed
- `alfred ronin scan` requires `/usr/local/bin/ronin` to be executable
- Alias resolution requires `pyyaml`; raw-path scanning works without it

**Config/state path issues**
- Run `alfred maya-db` to verify all Maya JSON file paths
- Run `alfred ronin status` to verify all Ronin paths
- Run `alfred agent-list` to verify all configured agent paths and their disk presence

**Malformed JSON**
- Maya: delete `data/leads.json` and re-run `alfred maya-run`
- Elena: `elena_leads.json` is phone-keyed dict; alfred reads it read-only

**Failed wrappers**
- `maya-run` failure: check `venv/bin/python3` exists in Maya root; verify scraper API key in Maya `.env`
- `alfred ronin scan` failure: check `ronin` CLI is installed and in PATH

**Partial integrations**
- `alfred ronin logs`: if journalctl returns nothing, check `/home/admin/ronin/logs/api.log`
- `elena-logs`: no true log stream available; lead activity is the best proxy

---

## Safe Next Steps

- Wire `alfred ronin logs --follow` if real-time monitoring is needed (opt-in, clearly bounded)
- Add `maya-export` to dump leads to CSV for external CRM import
- Add `elena-booked` to list only BOOKED leads from elena_leads.json
- Add `maya-show <IDX>` to display full lead detail including address
