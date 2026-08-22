"""Structured logging for the eSim Tool Manager.

Every CLI run gets its own timestamped log file under logs/, plus
console output at a friendlier level. This is what makes install/check
actions auditable after the fact.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

_LOGGER_NAME = "esim_tool_manager"


def setup_logger(logs_dir: str | Path, console_level: int = logging.INFO) -> logging.Logger:
    """Configure and return the shared logger.

    Idempotent-ish: if called more than once in a process (e.g. tests),
    clears existing handlers first rather than stacking duplicate
    handlers that would double-log every message.
    """
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_file = logs_dir / f"{timestamp}.log"

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(logging.Formatter("%(levelname)-7s %(message)s"))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.debug(f"Log file: {log_file}")
    return logger


def get_logger() -> logging.Logger:
    """Fetch the shared logger without reconfiguring it. Call setup_logger()
    once at CLI startup first; this is for use inside core modules."""
    return logging.getLogger(_LOGGER_NAME)
