"""Linux (Debian/Ubuntu, apt-based) platform handler."""

from __future__ import annotations

import platform as py_platform

from esim_tool_manager.platform.base import PlatformHandler


class LinuxAptHandler(PlatformHandler):
    @property
    def package_manager_key(self) -> str:
        return "apt"

    def is_supported(self) -> bool:
        return py_platform.system() == "Linux"


def get_platform_handler() -> PlatformHandler | None:
    """Return the appropriate handler for the current OS, or None if
    unsupported. v1 scope is Linux/apt only — Windows/mac are future work,
    not silently treated as Linux.
    """
    handler = LinuxAptHandler()
    if handler.is_supported():
        return handler
    return None
