"""System / OS detection for the eSim Tool Manager.

Provides a single SystemInfo object describing the host environment,
which the rest of the app (platform handlers, reports) relies on.
"""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass


@dataclass
class SystemInfo:
    os_name: str          # e.g. "Linux", "Windows", "Darwin"
    distro_name: str      # e.g. "Ubuntu" (best-effort; "Unknown" if not detectable)
    distro_version: str   # e.g. "25.04"
    architecture: str     # e.g. "x86_64"
    python_version: str   # e.g. "3.12.3"

    def pretty(self) -> str:
        return (
            f"OS:           {self.os_name}\n"
            f"Distro:       {self.distro_name} {self.distro_version}\n"
            f"Architecture: {self.architecture}\n"
            f"Python:       {self.python_version}"
        )


def _read_os_release() -> dict[str, str]:
    """Parse /etc/os-release into a dict. Returns {} if not present (non-Linux)."""
    data: dict[str, str] = {}
    try:
        with open("/etc/os-release", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                data[key] = value.strip('"')
    except FileNotFoundError:
        pass
    return data


def detect_system() -> SystemInfo:
    """Detect the current OS/distro/arch/python version.

    Linux distro detection uses /etc/os-release (standard on Ubuntu and
    most modern distros). Falls back to 'Unknown' fields on other OSes
    or if the file is missing, rather than raising.
    """
    os_name = platform.system()  # "Linux", "Windows", "Darwin"
    architecture = platform.machine() or "unknown"
    python_version = sys.version.split()[0]

    distro_name = "Unknown"
    distro_version = "Unknown"

    if os_name == "Linux":
        os_release = _read_os_release()
        distro_name = os_release.get("NAME", "Unknown")
        distro_version = os_release.get("VERSION_ID", "Unknown")

    return SystemInfo(
        os_name=os_name,
        distro_name=distro_name,
        distro_version=distro_version,
        architecture=architecture,
        python_version=python_version,
    )
