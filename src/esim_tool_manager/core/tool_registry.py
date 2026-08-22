"""Loads the declarative tool registry (config/tools.yaml).

This is the extensibility mechanism: adding a new tool eSim depends on
means adding an entry to tools.yaml, not writing new Python code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class ToolSpec:
    name: str
    description: str
    check_cmd: str
    version_regex: str
    min_version: str
    install_cmd: dict = field(default_factory=dict)
    update_cmd: dict = field(default_factory=dict)


def load_registry(config_path: str | Path) -> list[ToolSpec]:
    """Load and validate the tool registry from a YAML file.

    Raises FileNotFoundError if the config is missing, and ValueError if
    a tool entry is missing required fields — fail loudly rather than
    silently skipping a misconfigured tool.
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Tool registry not found at: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    entries = raw.get("tools", [])
    specs: list[ToolSpec] = []
    required_fields = ("name", "description", "check_cmd", "version_regex", "min_version")

    for entry in entries:
        missing = [field_name for field_name in required_fields if field_name not in entry]
        if missing:
            raise ValueError(
                f"Tool entry {entry.get('name', '<unnamed>')} is missing fields: {missing}"
            )
        specs.append(
            ToolSpec(
                name=entry["name"],
                description=entry["description"],
                check_cmd=entry["check_cmd"],
                version_regex=entry["version_regex"],
                min_version=entry["min_version"],
                install_cmd=entry.get("install_cmd", {}),
                update_cmd=entry.get("update_cmd", {}),
            )
        )
    return specs
