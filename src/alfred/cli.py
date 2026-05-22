"""
cli.py — Alfred v1 command-line interface.

All commands are registered here. Logic lives in each module.
Add new commands by:
  1. Adding the argparse subparser in build_parser()
  2. Adding the dispatch case in main()
  3. Adding any new tables to db.py init_db()
"""

import argparse

from .db import get_connection, init_db
from .projects import add_project, list_projects, update_project, done_project
from .content import (
    add_content_project,
    list_content_projects,
    add_content_task,
    list_content_tasks,
    content_today,
    update_content_task,
)
from .tasks import add_task, list_tasks, done_task
from .learning import (
    add_learning_path,
    list_learning_paths,
    add_learning_item,
    list_learning_items,
    learning_today,
    start_learning_item,
    done_learning_item,
)
from .ronin import (
    add_ronin_upgrade,
    list_ronin_upgrades,
    update_ronin_upgrade,
    done_ronin_upgrade,
)
from .memory import add_memory_link, list_memory_links
from .prompts import log_prompt, list_prompts, show_prompt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="alfred",
        description="Alfred — personal CLI orchestration system",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── system ──────────────────────────────────────────────────────────────

    sub.add_parser("init-db", help="Initialize the Alfred database")

    # ── projects ─────────────────────────────────────────────────────────────

    sub.add_parser("project-add", help="Add a new project")

    pl = sub.add_parser("project-list", help="List active projects")
    pl.add_argument("--area", help="Filter by area")
    pl.add_argument("--status", help="Filter by status (active/paused/done/archived)")

    pu = sub.add_parser("project-update", help="Update a project")
    pu.add_argument("project_id", type=int)

    pd = sub.add_parser("project-done", help="Mark a project as done")
    pd.add_argument("project_id", type=int)

    # ── content ──────────────────────────────────────────────────────────────

    sub.add_parser("content-project-add", help="Add a new content series or show")
    sub.add_parser("content-project-list", help="List content projects")
    sub.add_parser("content-add", help="Add a new content piece or episode")

    cl = sub.add_parser("content-list", help="List content tasks")
    cl.add_argument("--area", help="Filter by area")
    cl.add_argument("--status", help="Filter by status")

    sub.add_parser("content-today", help="Show content due today")

    cu = sub.add_parser("content-update", help="Update a content task")
    cu.add_argument("task_id", type=int)

    # ── tasks ────────────────────────────────────────────────────────────────

    sub.add_parser("task-add", help="Add a new task")

    tl = sub.add_parser("task-list", help="List open tasks")
    tl.add_argument("--area", help="Filter by area")
    tl.add_argument("--all", dest="all_tasks", action="store_true",
                    help="Include done tasks")

    td = sub.add_parser("task-done", help="Mark a task as done")
    td.add_argument("task_id", type=int)

    # ── learning ─────────────────────────────────────────────────────────────

    sub.add_parser("learning-path-add", help="Add a new learning path")
    sub.add_parser("learning-path-list", help="List learning paths")
    sub.add_parser("learning-add", help="Add a new learning topic or resource")

    ll = sub.add_parser("learning-list", help="List learning items")
    ll.add_argument("--status", help="Filter by status (todo/in-progress/done)")

    sub.add_parser("learning-today", help="Show active learning items")

    ls = sub.add_parser("learning-start", help="Mark a learning item as in-progress")
    ls.add_argument("item_id", type=int)

    ld = sub.add_parser("learning-done", help="Mark a learning item as done")
    ld.add_argument("item_id", type=int)

    # ── ronin ────────────────────────────────────────────────────────────────

    sub.add_parser("ronin-add", help="Log a RONIN upgrade idea or plan")

    rl = sub.add_parser("ronin-list", help="List RONIN upgrades")
    rl.add_argument("--area", help="Filter by area")
    rl.add_argument("--priority", help="Filter by priority (high/medium/low)")
    rl.add_argument("--status", help="Filter by status")

    ru = sub.add_parser("ronin-update", help="Update a RONIN upgrade")
    ru.add_argument("upgrade_id", type=int)

    rd = sub.add_parser("ronin-done", help="Mark a RONIN upgrade as done")
    rd.add_argument("upgrade_id", type=int)

    # ── memory ───────────────────────────────────────────────────────────────

    sub.add_parser("memory-link", help="Save a Notion, Obsidian, or web reference")

    ml = sub.add_parser("memory-list", help="List memory references")
    ml.add_argument("--source", help="Filter by source (notion/obsidian/web/other)")
    ml.add_argument("--area", help="Filter by area")
    ml.add_argument("--tag", help="Filter by tag")

    # ── prompts ──────────────────────────────────────────────────────────────

    sub.add_parser("prompt-log", help="Log a prompt run")

    prl = sub.add_parser("prompt-list", help="List recent prompt runs")
    prl.add_argument("--area", help="Filter by area")
    prl.add_argument("--limit", type=int, default=20, help="Number of results")

    prs = sub.add_parser("prompt-show", help="Show full prompt text")
    prs.add_argument("prompt_id", type=int)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # ── system ───────────────────────────────────────────────────────────────

    if args.command == "init-db":
        init_db()
        print("Alfred database initialized.")
        return

    # All other commands need a DB connection
    conn = get_connection()

    try:
        # ── projects ─────────────────────────────────────────────────────────

        if args.command == "project-add":
            add_project(conn)

        elif args.command == "project-list":
            list_projects(conn, status=getattr(args, "status", None),
                          area=getattr(args, "area", None))

        elif args.command == "project-update":
            update_project(conn, args.project_id)

        elif args.command == "project-done":
            done_project(conn, args.project_id)

        # ── content ──────────────────────────────────────────────────────────

        elif args.command == "content-project-add":
            add_content_project(conn)

        elif args.command == "content-project-list":
            list_content_projects(conn)

        elif args.command == "content-add":
            add_content_task(conn)

        elif args.command == "content-list":
            list_content_tasks(conn,
                               status=getattr(args, "status", None),
                               area=getattr(args, "area", None))

        elif args.command == "content-today":
            content_today(conn)

        elif args.command == "content-update":
            update_content_task(conn, args.task_id)

        # ── tasks ─────────────────────────────────────────────────────────────

        elif args.command == "task-add":
            add_task(conn)

        elif args.command == "task-list":
            list_tasks(conn,
                       area=getattr(args, "area", None),
                       all_tasks=getattr(args, "all_tasks", False))

        elif args.command == "task-done":
            done_task(conn, args.task_id)

        # ── learning ──────────────────────────────────────────────────────────

        elif args.command == "learning-path-add":
            add_learning_path(conn)

        elif args.command == "learning-path-list":
            list_learning_paths(conn)

        elif args.command == "learning-add":
            add_learning_item(conn)

        elif args.command == "learning-list":
            list_learning_items(conn, status=getattr(args, "status", None))

        elif args.command == "learning-today":
            learning_today(conn)

        elif args.command == "learning-start":
            start_learning_item(conn, args.item_id)

        elif args.command == "learning-done":
            done_learning_item(conn, args.item_id)

        # ── ronin ─────────────────────────────────────────────────────────────

        elif args.command == "ronin-add":
            add_ronin_upgrade(conn)

        elif args.command == "ronin-list":
            list_ronin_upgrades(conn,
                                area=getattr(args, "area", None),
                                status=getattr(args, "status", None),
                                priority=getattr(args, "priority", None))

        elif args.command == "ronin-update":
            update_ronin_upgrade(conn, args.upgrade_id)

        elif args.command == "ronin-done":
            done_ronin_upgrade(conn, args.upgrade_id)

        # ── memory ────────────────────────────────────────────────────────────

        elif args.command == "memory-link":
            add_memory_link(conn)

        elif args.command == "memory-list":
            list_memory_links(conn,
                              source=getattr(args, "source", None),
                              area=getattr(args, "area", None),
                              tag=getattr(args, "tag", None))

        # ── prompts ───────────────────────────────────────────────────────────

        elif args.command == "prompt-log":
            log_prompt(conn)

        elif args.command == "prompt-list":
            list_prompts(conn,
                         area=getattr(args, "area", None),
                         limit=getattr(args, "limit", 20))

        elif args.command == "prompt-show":
            show_prompt(conn, args.prompt_id)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
