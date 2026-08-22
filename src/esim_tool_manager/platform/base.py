"""Abstract interface for OS-specific install/update mechanics.

Keeping this behind an interface means core/tool_manager.py never needs
to know whether it's talking to apt, a future winget handler, etc.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class PlatformHandler(ABC):
    @property
    @abstractmethod
    def package_manager_key(self) -> str:
        """Key used to look up commands in a ToolSpec's install_cmd/update_cmd
        dict, e.g. 'apt'. A tool's registry entry may not define a command
        for every platform — callers must handle that being absent."""
        raise NotImplementedError

    @abstractmethod
    def is_supported(self) -> bool:
        """Whether this handler applies to the currently running system."""
        raise NotImplementedError
