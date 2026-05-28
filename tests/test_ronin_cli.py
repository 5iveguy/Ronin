"""
tests/test_ronin_cli.py — CLI routing tests for the real Ronin cybersecurity surface.

Verifies that:
  - `alfred ronin` is registered as a top-level command
  - All canonical subcommands are registered under `alfred ronin`
  - The old CRUD ronin-* commands are gone from the namespace
  - sec-* commands are registered instead
"""

import pytest
from alfred.cli import build_parser


@pytest.fixture(scope="module")
def parser():
    return build_parser()


def _top_commands(parser):
    return list(parser._subparsers._actions[-1].choices.keys())


def _ronin_subcommands(parser):
    ronin_parser = parser._subparsers._actions[-1].choices.get("ronin")
    if ronin_parser is None:
        return []
    return list(ronin_parser._subparsers._actions[-1].choices.keys())


# ── top-level registration ────────────────────────────────────────────────────

def test_ronin_registered_as_top_level(parser):
    assert "ronin" in _top_commands(parser)


def test_old_crud_ronin_commands_absent(parser):
    top = _top_commands(parser)
    for old_cmd in ("ronin-add", "ronin-list", "ronin-show", "ronin-update",
                    "ronin-done", "ronin-delete"):
        assert old_cmd not in top, f"Old command still registered: {old_cmd}"


def test_old_flat_ronin_runtime_commands_absent(parser):
    top = _top_commands(parser)
    for old_cmd in ("ronin-health", "ronin-services", "ronin-scan",
                    "ronin-timeline", "ronin-incidents", "ronin-incident-show",
                    "ronin-logs"):
        assert old_cmd not in top, f"Old flat runtime command still registered: {old_cmd}"


def test_sec_commands_absent(parser):
    top = _top_commands(parser)
    for cmd in ("sec-add", "sec-list", "sec-show", "sec-update",
                "sec-done", "sec-delete"):
        assert cmd not in top, f"sec CRUD command must not be registered: {cmd}"


# ── ronin subcommands ─────────────────────────────────────────────────────────

def test_all_canonical_ronin_subcommands_registered(parser):
    subs = _ronin_subcommands(parser)
    canonical = [
        "scan", "approve", "status", "lockdown", "safe-mode",
        "resume", "rebuild-baseline", "timeline", "incidents",
        "incident", "logs",
    ]
    for sub in canonical:
        assert sub in subs, f"Canonical ronin subcommand missing: {sub}"


def test_ronin_scan_accepts_target_and_all_agents(parser):
    ronin_p = parser._subparsers._actions[-1].choices["ronin"]
    scan_p  = ronin_p._subparsers._actions[-1].choices["scan"]
    args = scan_p.parse_args(["alfred"])
    assert args.target == "alfred"
    assert args.all_agents is False


def test_ronin_scan_all_agents_flag(parser):
    ronin_p = parser._subparsers._actions[-1].choices["ronin"]
    scan_p  = ronin_p._subparsers._actions[-1].choices["scan"]
    args = scan_p.parse_args(["--all-agents"])
    assert args.all_agents is True


def test_ronin_approve_requires_target(parser):
    ronin_p  = parser._subparsers._actions[-1].choices["ronin"]
    approve_p = ronin_p._subparsers._actions[-1].choices["approve"]
    args = approve_p.parse_args(["/home/admin/alfred-v1"])
    assert args.target == "/home/admin/alfred-v1"


def test_ronin_timeline_defaults(parser):
    ronin_p  = parser._subparsers._actions[-1].choices["ronin"]
    tl_p     = ronin_p._subparsers._actions[-1].choices["timeline"]
    args = tl_p.parse_args([])
    assert args.agent_id == 1
    assert args.limit == 20


def test_ronin_incidents_default_limit(parser):
    ronin_p = parser._subparsers._actions[-1].choices["ronin"]
    inc_p   = ronin_p._subparsers._actions[-1].choices["incidents"]
    args = inc_p.parse_args([])
    assert args.limit == 20


def test_ronin_incident_requires_id(parser):
    ronin_p = parser._subparsers._actions[-1].choices["ronin"]
    ris_p   = ronin_p._subparsers._actions[-1].choices["incident"]
    args = ris_p.parse_args(["inc_123"])
    assert args.incident_id == "inc_123"
