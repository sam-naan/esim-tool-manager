"""Core orchestration: checking tool status against the registry.

Only predefined commands from the registry are ever executed — never
arbitrary or user-supplied shell strings. This keeps install/check
actions auditable and safe.
"""

from __future__ import annotations

import logging
import re
import shlex
import subprocess
from dataclasses import dataclass
from enum import Enum

from esim_tool_manager.core.tool_registry import ToolSpec


class ToolStatus(str, Enum):
    OK = "OK"
    OUTDATED = "Outdated"
    MISSING = "Missing"
    UNKNOWN = "Unknown"  # check command ran but version couldn't be parsed


@dataclass
class ToolCheckResult:
    name: str
    status: ToolStatus
    installed_version: str | None
    min_version: str | None
    detail: str = ""


def _run_check_command(cmd: str, timeout: int = 10) -> tuple[bool, str]:
    """Run a version/presence check command safely.

    Returns (ran_successfully, combined_output). A non-zero exit code or
    missing binary is treated as "not installed" rather than raising.
    """
    try:
        result = subprocess.run(
            shlex.split(cmd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (result.stdout or "") + (result.stderr or "")
        return result.returncode == 0, output
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False, ""


def _numeric_core(version: str) -> str:
    """Strip pre-release/build suffixes (e.g. '2.5-rc1', '2.5a', '2.5+build3')
    down to the leading dotted-numeric core ('2.5'). Comparison is done on
    this core only — pre-release tags are noted separately, not silently
    folded into the numeric comparison (that would misrank e.g. '2.5' vs
    '2.5rc1' as equal when a pre-release is arguably "less" than the
    final release).
    """
    match = re.match(r"[0-9]+(?:\.[0-9]+)*", version)
    return match.group(0) if match else version


def _has_prerelease_suffix(version: str) -> bool:
    core = _numeric_core(version)
    return version.strip() != core


def _compare_versions(installed: str, minimum: str) -> tuple[bool, str]:
    """Return (is_compatible, note).

    Comparing dotted numeric version cores, e.g. '2.10' > '2.9'. Handles
    unequal segment counts by treating missing trailing segments as 0
    (so '2.5' == '2.5.0'). If either string has no parseable numeric
    core, compatibility can't be determined — this is reported rather
    than assumed either way.
    """
    if minimum == "TODO_VERIFY":
        # No verified minimum yet — treat presence as sufficient rather
        # than guessing a threshold, but flag it so it isn't mistaken
        # for a verified pass.
        return True, "minimum version not yet verified"

    installed_core = _numeric_core(installed)
    minimum_core = _numeric_core(minimum)

    installed_parts = [int(p) for p in installed_core.split(".") if p.isdigit()]
    minimum_parts = [int(p) for p in minimum_core.split(".") if p.isdigit()]

    if not installed_parts or not minimum_parts:
        return False, "version string not numeric; could not compare"

    length = max(len(installed_parts), len(minimum_parts))
    installed_parts += [0] * (length - len(installed_parts))
    minimum_parts += [0] * (length - len(minimum_parts))

    is_compatible = installed_parts >= minimum_parts
    note = ""
    if _has_prerelease_suffix(installed):
        note = "installed version has a pre-release/build suffix"
    return is_compatible, note


def check_tool(spec: ToolSpec) -> ToolCheckResult:
    """Check a single tool's installation status and version."""
    ran_ok, output = _run_check_command(spec.check_cmd)

    if not ran_ok:
        return ToolCheckResult(
            name=spec.name,
            status=ToolStatus.MISSING,
            installed_version=None,
            min_version=spec.min_version,
            detail="Not found on PATH or check command failed",
        )

    match = re.search(spec.version_regex, output)
    if not match:
        return ToolCheckResult(
            name=spec.name,
            status=ToolStatus.UNKNOWN,
            installed_version=None,
            min_version=spec.min_version,
            detail="Installed, but version string could not be parsed",
        )

    installed_version = match.group(1)
    is_compatible, note = _compare_versions(installed_version, spec.min_version)

    return ToolCheckResult(
        name=spec.name,
        status=ToolStatus.OK if is_compatible else ToolStatus.OUTDATED,
        installed_version=installed_version,
        min_version=spec.min_version,
        detail=note,
    )


def check_all(specs: list[ToolSpec]) -> list[ToolCheckResult]:
    return [check_tool(spec) for spec in specs]


@dataclass
class InstallResult:
    name: str
    attempted: bool
    succeeded: bool
    message: str


def install_tool(
    spec: ToolSpec,
    handler,
    dry_run: bool = False,
    assume_yes: bool = False,
    logger=None,
) -> InstallResult:
    """Install a single tool using only its registry-defined command for
    the current platform. Never constructs or accepts arbitrary shell
    strings — if no command is defined for this platform, it's reported
    as unsupported rather than guessed at.

    Flow: check current status -> skip if already OK -> look up the
    predefined install command -> (dry-run: print and stop) ->
    (confirm unless assume_yes) -> run -> re-check -> report.
    """
    log = logger or logging.getLogger("esim_tool_manager")

    current = check_tool(spec)
    if current.status == ToolStatus.OK:
        log.info(f"{spec.name}: already installed and compatible, skipping")
        return InstallResult(spec.name, attempted=False, succeeded=True, message="Already OK")

    if handler is None:
        msg = "No supported platform handler for this OS"
        log.warning(f"{spec.name}: {msg}")
        return InstallResult(spec.name, attempted=False, succeeded=False, message=msg)

    cmd = spec.install_cmd.get(handler.package_manager_key)
    if not cmd:
        msg = f"No install command defined for '{handler.package_manager_key}' in registry"
        log.warning(f"{spec.name}: {msg}")
        return InstallResult(spec.name, attempted=False, succeeded=False, message=msg)

    if dry_run:
        log.info(f"{spec.name}: [dry-run] would run: {cmd}")
        return InstallResult(spec.name, attempted=False, succeeded=True, message=f"Dry-run: {cmd}")

    if not assume_yes:
        answer = input(f"Install {spec.name}? Command: {cmd}\nProceed? [y/N]: ").strip().lower()
        if answer != "y":
            log.info(f"{spec.name}: install skipped by user")
            return InstallResult(spec.name, attempted=False, succeeded=False, message="Skipped by user")

    log.info(f"{spec.name}: starting installation: {cmd}")
    try:
        result = subprocess.run(
            shlex.split(cmd),
            capture_output=True,
            text=True,
            timeout=600,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        log.error(f"{spec.name}: installation failed to run: {e}")
        return InstallResult(spec.name, attempted=True, succeeded=False, message=str(e))

    if result.returncode != 0:
        log.error(f"{spec.name}: installation command exited {result.returncode}")
        log.debug(f"{spec.name}: stderr: {result.stderr.strip()[:2000]}")
        return InstallResult(
            spec.name, attempted=True, succeeded=False,
            message=f"Exit code {result.returncode}",
        )

    # Re-check to confirm the install actually worked, rather than trusting
    # the package manager's exit code alone.
    post = check_tool(spec)
    if post.status == ToolStatus.OK:
        log.info(f"{spec.name}: installation succeeded, version {post.installed_version}")
        return InstallResult(spec.name, attempted=True, succeeded=True, message="Installed")
    else:
        log.warning(f"{spec.name}: command succeeded but post-install check status is {post.status.value}")
        return InstallResult(
            spec.name, attempted=True, succeeded=False,
            message=f"Post-install check: {post.status.value}",
        )


def install_all(
    specs: list[ToolSpec],
    handler,
    dry_run: bool = False,
    assume_yes: bool = False,
    logger=None,
) -> list[InstallResult]:
    return [
        install_tool(spec, handler, dry_run=dry_run, assume_yes=assume_yes, logger=logger)
        for spec in specs
    ]
