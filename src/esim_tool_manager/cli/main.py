"""CLI entry point for the eSim Tool Manager.

Day-1 scope: `esim-tool list` — shows system info + registered tool status.
Day-2 scope: `esim-tool check` — detailed per-tool version/compatibility table.
Day-3 scope: `esim-tool install` — guarded install + structured logging.
Day-4 scope: `esim-tool doctor` — combined environment health report.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from esim_tool_manager.core.system_info import detect_system
from esim_tool_manager.core.tool_manager import ToolStatus, check_all, install_all
from esim_tool_manager.core.tool_registry import load_registry
from esim_tool_manager.logging_utils.logger import setup_logger
from esim_tool_manager.platform.linux_handler import get_platform_handler

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = REPO_ROOT / "config" / "tools.yaml"
DEFAULT_LOGS_DIR = REPO_ROOT / "logs"


def cmd_list() -> int:
    system = detect_system()
    print("eSim Tool Manager")
    print("-----------------")
    print(system.pretty())
    print()

    try:
        specs = load_registry(DEFAULT_CONFIG)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error loading tool registry: {e}", file=sys.stderr)
        return 1

    results = check_all(specs)

    print("Tools:")
    name_width = max(len(r.name) for r in results) + 2
    for r in results:
        version = r.installed_version or "-"
        print(f"{r.name.ljust(name_width)}{r.status.value.ljust(10)}{version}")

    return 0


def _load_results():
    try:
        specs = load_registry(DEFAULT_CONFIG)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error loading tool registry: {e}", file=sys.stderr)
        return None
    return check_all(specs)


def _format_results_table(results) -> str:
    """Shared table renderer used by both `check` and `doctor`, so the
    two commands can't silently drift into different layouts/logic."""
    name_w = max(len(r.name) for r in results) + 2
    status_w = max(len(r.status.value) for r in results) + 2
    status_w = max(status_w, len("Status") + 2)
    installed_w = max((len(r.installed_version or "-") for r in results), default=0)
    installed_w = max(installed_w, len("Installed")) + 2
    required_w = max((len(r.min_version or "-") for r in results), default=0)
    required_w = max(required_w, len("Required")) + 2

    lines = []
    header = (
        f"{'Tool'.ljust(name_w)}{'Status'.ljust(status_w)}"
        f"{'Installed'.ljust(installed_w)}{'Required'.ljust(required_w)}Notes"
    )
    lines.append(header)
    lines.append("-" * len(header))

    for r in results:
        installed = r.installed_version or "-"
        required = r.min_version or "-"
        notes = r.detail or ""
        lines.append(
            f"{r.name.ljust(name_w)}{r.status.value.ljust(status_w)}"
            f"{installed.ljust(installed_w)}{required.ljust(required_w)}{notes}"
        )
    return "\n".join(lines)


def cmd_check() -> int:
    results = _load_results()
    if results is None:
        return 1

    print("eSim Tool Compatibility Check")
    print("==============================")
    print()
    print(_format_results_table(results))

    exit_code = 1 if any(
        r.status in (ToolStatus.MISSING, ToolStatus.OUTDATED, ToolStatus.UNKNOWN)
        for r in results
    ) else 0

    print()
    ok_count = sum(1 for r in results if r.status == ToolStatus.OK)
    print(f"{ok_count}/{len(results)} tools OK.")
    return exit_code


def cmd_install(args: argparse.Namespace) -> int:
    logger = setup_logger(DEFAULT_LOGS_DIR)

    try:
        specs = load_registry(DEFAULT_CONFIG)
    except (FileNotFoundError, ValueError) as e:
        logger.error(f"Error loading tool registry: {e}")
        return 1

    if args.tool:
        specs = [s for s in specs if s.name == args.tool]
        if not specs:
            logger.error(f"No such tool in registry: {args.tool}")
            return 1

    handler = get_platform_handler()
    if handler is None:
        logger.warning("No supported platform handler for this OS (v1 supports Linux/apt only)")

    results = install_all(
        specs, handler, dry_run=args.dry_run, assume_yes=args.yes, logger=logger
    )

    print()
    print("Install Summary")
    print("===============")
    exit_code = 0
    for r in results:
        marker = "OK" if r.succeeded else "FAILED"
        if not r.succeeded:
            exit_code = 1
        print(f"{r.name.ljust(16)}{marker.ljust(8)}{r.message}")

    return exit_code


def cmd_doctor() -> int:
    """Single-command full environment health report: system info +
    tool table + overall verdict. This is the intended demo command —
    one run tells the evaluator everything the tool does."""
    system = detect_system()
    results = _load_results()
    if results is None:
        return 1

    print("eSim Environment Health Check")
    print("==============================")
    print()
    print(system.pretty())
    print()
    print(_format_results_table(results))
    print()

    ok_count = sum(1 for r in results if r.status == ToolStatus.OK)
    missing = [r.name for r in results if r.status == ToolStatus.MISSING]
    outdated = [r.name for r in results if r.status == ToolStatus.OUTDATED]
    unknown = [r.name for r in results if r.status == ToolStatus.UNKNOWN]

    print(f"Tools OK:      {ok_count}/{len(results)}")
    if missing:
        print(f"Missing:       {', '.join(missing)}")
    if outdated:
        print(f"Outdated:      {', '.join(outdated)}")
    if unknown:
        print(f"Unparseable:   {', '.join(unknown)}")

    print()
    if ok_count == len(results):
        print("Overall Health: OK")
        return 0
    else:
        print("Overall Health: NEEDS ATTENTION")
        print("Run 'esim-tool install' to fix missing/outdated tools.")
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="esim-tool")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("list", help="Show system info and tool status")
    subparsers.add_parser("check", help="Detailed compatibility check")
    subparsers.add_parser("doctor", help="Full environment health report")

    install_parser = subparsers.add_parser("install", help="Install missing tools")
    install_parser.add_argument("tool", nargs="?", help="Install a single tool by name (default: all)")
    install_parser.add_argument("--dry-run", action="store_true", help="Show what would run, without executing")
    install_parser.add_argument("--yes", action="store_true", help="Skip confirmation prompts")

    args = parser.parse_args()
    command = args.command or "list"

    if command == "list":
        return cmd_list()
    elif command == "check":
        return cmd_check()
    elif command == "install":
        return cmd_install(args)
    elif command == "doctor":
        return cmd_doctor()
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
