"""
agents.py — Agent inventory backed by data/config/agents.yaml.
Read-only. Never modifies system state.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

_AGENTS_YAML = Path(__file__).resolve().parents[2] / "data" / "config" / "agents.yaml"


def _load_agents() -> dict[str, Any]:
    try:
        import yaml
    except ImportError:
        print("Error: pyyaml is required for agent commands. Run: pip install pyyaml", file=sys.stderr)
        sys.exit(1)

    if not _AGENTS_YAML.exists():
        print(f"Error: agents.yaml not found at {_AGENTS_YAML}", file=sys.stderr)
        sys.exit(1)

    with open(_AGENTS_YAML) as f:
        data = yaml.safe_load(f)

    agents = data.get("agents") if isinstance(data, dict) else None
    if not isinstance(agents, dict):
        print(f"Error: agents.yaml must have a top-level 'agents' mapping.", file=sys.stderr)
        sys.exit(1)

    return agents


def _service_status(service_name: str) -> str:
    try:
        result = subprocess.run(
            ["systemctl", "is-active", service_name],
            capture_output=True, text=True, timeout=3,
        )
        return result.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def list_agents() -> None:
    agents = _load_agents()
    print("=== Agent Inventory ===\n")
    for name, cfg in agents.items():
        if not isinstance(cfg, dict):
            print(f"  {name}  [malformed entry — expected a mapping]")
            continue
        agent_type = cfg.get("type", "unknown")
        path       = cfg.get("path", "(no path)")
        services   = cfg.get("services", {})
        print(f"  {name}  [{agent_type}]")
        print(f"    path     : {path}")
        if isinstance(services, dict) and services:
            svc_pairs = ", ".join(f"{k}={v}" for k, v in services.items())
            print(f"    services : {svc_pairs}")
        print()


def show_agent(name: str) -> None:
    agents = _load_agents()

    if name not in agents:
        known = ", ".join(sorted(agents.keys()))
        print(f"Error: Unknown agent '{name}'.\nKnown agents: {known}", file=sys.stderr)
        sys.exit(1)

    cfg        = agents[name]
    agent_type = cfg.get("type", "unknown")
    path_str   = cfg.get("path", "(no path)")
    services   = cfg.get("services", {})

    path = Path(path_str)

    print(f"\n=== Agent: {name} ===\n")
    print(f"  Type     : {agent_type}")
    print(f"  Path     : {path_str}")

    exists = path.exists()
    is_dir = path.is_dir() if exists else False
    print(f"  Exists   : {'yes' if exists else 'no  ← path not found on disk'}")
    if exists:
        print(f"  Is dir   : {'yes' if is_dir else 'no  ← expected a directory'}")

    if isinstance(services, dict) and services:
        print(f"\n  Services:")
        for unit_key, unit_name in services.items():
            status = _service_status(unit_name)
            print(f"    {unit_key:<10} ({unit_name}): {status}")
    print()
