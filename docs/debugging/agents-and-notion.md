# Agents & Notion — Implementation Notes

## Summary

Two feature areas landed together: **agent inventory** (read-only view of `agents.yaml`) and **Notion pipeline tightening** (honest stubs, correct doctor output, real publish write).

---

## Changed Files

| File | Change |
|---|---|
| `src/alfred/agents.py` | **New** — `list_agents()`, `show_agent()`, `_service_status()` |
| `src/alfred/cli.py` | Added `agent-list` / `agent-show` commands + dispatch |
| `src/alfred/notion/service.py` | Doctor headers, publish dry-run output, list stub notes |
| `src/alfred/notion/commands.py` | Publish success message |
| `data/config/agents.yaml` | Authoritative agent registry |

---

## New Commands

### `alfred agent-list`

```
=== Agent Inventory ===

  alfred  [cli]
    path     : /home/admin/alfred-v1

  maya  [lead-engine]
    path     : /home/admin/agents/maya_agent1.0

  ronin  [security]
    path     : /home/admin/ronin
    services : monitor=ronin.service, web=ronin-web.service
```

### `alfred agent-show ronin`

```
=== Agent: ronin ===

  Type     : security
  Path     : /home/admin/ronin
  Exists   : yes
  Is dir   : yes

  Services:
    monitor    (ronin.service): active
    web        (ronin-web.service): active
```

---

## Logic Locations

| Concern | File | Function |
|---|---|---|
| Load agents.yaml | `agents.py` | `_load_agents()` |
| Check systemctl | `agents.py` | `_service_status()` |
| List all agents | `agents.py` | `list_agents()` |
| Show one agent | `agents.py` | `show_agent()` |
| CLI registration | `cli.py` | `build_parser()` |
| CLI dispatch | `cli.py` | `main()` |
| Notion publish write | `notion/service.py` | `content_publish()` |
| Notion publish cmd | `notion/commands.py` | `cmd_content_publish()` |
| Notion doctor | `notion/service.py` | `run_doctor()` |
| Notion list stubs | `notion/service.py` | `content_list()` |

---

## agents.yaml Schema

```yaml
agents:
  <name>:
    path: "/absolute/path/to/agent"
    type: "cli | lead-engine | content | assistant | security | ..."
    services:            # optional — only for agents with systemd units
      <label>: "<unit-name>.service"
```

All fields except `path` and `type` are optional. `services` is omitted for agents with no systemd units.

---

## Common Failure Modes

| Symptom | Cause | Fix |
|---|---|---|
| `pyyaml is required` | pyyaml not installed | `pip install pyyaml` |
| `agents.yaml not found` | Wrong working dir or file missing | Check `data/config/agents.yaml` exists |
| `agents.yaml must have a top-level 'agents' mapping` | Malformed YAML | Fix YAML structure |
| Service status shows `unknown` | systemctl unavailable or timeout | Expected on non-systemd hosts; safe |
| `Exists: no` in agent-show | Path in agents.yaml doesn't exist on disk | Update agents.yaml or create the path |

---

## Smoke Tests

```bash
# Agent commands (no env vars needed)
alfred agent-list
alfred agent-show ronin
alfred agent-show alfred
alfred agent-show maya

# Notion dry-run (no env vars needed)
alfred notion-create-from-preset --preset basketball --dry-run
alfred notion-publish some-slug --dry-run --url https://example.com

# Notion connectivity (requires NOTION_TOKEN + NOTION_DATA_SOURCE_ID)
alfred notion-doctor
alfred notion-list --limit 5
```

---

## Known Limitations

- `_service_status()` calls `systemctl is-active` — this is read-only but requires systemd. On non-systemd hosts it returns `"unknown"` gracefully.
- `agent-show` does not deep-inspect the agent's code or config — it only checks if the path exists and is a directory.
- `--ready-to-script` and `--published-this-week` in `notion-list` are not yet wired to Notion filters. They print a note and return all records.
- `--url`, `--platform`, `--date` in `notion-publish` are accepted but not written to Notion (fields not yet in schema). The command prints a note for each.

---

## Safe Next Steps

- Wire `--ready-to-script` in `content_list()`: add a Status filter using `{"property": "Status", "status": {"equals": "Ready for Revision"}}`.
- Add a `Platform Executions` sub-database in Notion and update `content_platform_add()` in `service.py`.
- Add `Publish URL`, `Platform(s)`, and `Publish Date` fields to the Notion database, uncomment the lines in `content_publish()`, and remove the `still_needed` notes.
