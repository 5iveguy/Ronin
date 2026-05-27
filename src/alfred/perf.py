"""
perf.py — Lightweight CLI timing check for Alfred commands.

Thresholds account for Python subprocess startup overhead (~1-3s baseline).
  non-build : ok <4.0s  warn <8.0s   slow >=8.0s
  build     : ok <6.0s  warn <12.0s  slow >=12.0s
"""
from __future__ import annotations

import subprocess
import sys
import time

from .db import db_hash, DB_PATH

_CLI_OK     = 4.00
_CLI_WARN   = 8.00
_BUILD_OK   = 6.00
_BUILD_WARN = 12.00


def _grade(elapsed: float, *, is_build: bool = False) -> str:
    ok_limit   = _BUILD_OK   if is_build else _CLI_OK
    warn_limit = _BUILD_WARN if is_build else _CLI_WARN
    if elapsed < ok_limit:
        return "ok"
    if elapsed < warn_limit:
        return "warn"
    return "slow"


def _time_command(argv: list[str]) -> tuple[float, int | None]:
    """Run a subcommand via the current interpreter; return (elapsed, returncode).
    returncode=None signals timeout or launch failure."""
    t0 = time.perf_counter()
    try:
        result = subprocess.run(
            [sys.executable, "-m", "alfred.cli"] + argv,
            capture_output=True,
            timeout=30,
        )
        elapsed = time.perf_counter() - t0
        return elapsed, result.returncode
    except subprocess.TimeoutExpired:
        return 30.0, None
    except Exception:
        return -1.0, None


def cmd_perf(args) -> None:
    build_project = getattr(args, "project", None) or ""
    if not build_project:
        try:
            from .websites.registry import list_projects
            build_project = next(iter(list_projects()), "")
        except Exception:
            pass

    checks: list[tuple[str, list[str], bool]] = [
        ("task-list",    ["task-list"],   False),
        ("website-list", ["website-list"], False),
    ]
    if build_project:
        checks.append(("website-build sample", ["website-build", build_project], True))
    checks.append(("--help", ["--help"], False))

    # Dot-fill width: longest label + at least 4 dots
    fill_w = max(len(c[0]) for c in checks) + 4

    print("\nPERF CHECK\n")

    nonzero: list[tuple[str, int]] = []
    for label, argv, is_build in checks:
        elapsed, returncode = _time_command(argv)
        dots = "." * (fill_w - len(label))
        if returncode is None:
            print(f"- {label} {dots} timeout   [timeout]")
            continue
        grade  = _grade(elapsed, is_build=is_build)
        rc_str = f"   exit={returncode}" if returncode != 0 else ""
        if returncode != 0:
            nonzero.append((label, returncode))
        print(f"- {label} {dots} {elapsed:.2f}s   {grade}{rc_str}")

    print()
    if nonzero:
        items = ", ".join(f"{lbl} exit={rc}" for lbl, rc in nonzero)
        print(f"  !! Nonzero exit codes: {items}")
    else:
        print("  No nonzero exit codes.")

    digest = db_hash()
    if digest:
        print(f"  db  {digest[:16]}…{digest[-8:]}  {DB_PATH}")
    print()
