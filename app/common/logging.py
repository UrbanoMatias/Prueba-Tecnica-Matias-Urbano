"""
Central logging configuration for CLI scripts and FastAPI.
"""

import logging
import sys
from typing import Literal

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

_CONFIGURED = False


def configure_logging(level: str | LogLevel = "INFO") -> None:
    """
    Configure root logger once with a consistent stdout format.

    Args:
        level: Logging level name (case-insensitive).
    """
    global _CONFIGURED
    if _CONFIGURED:
        return

    normalized = str(level).upper()
    numeric_level = getattr(logging, normalized, logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(numeric_level)
    root.handlers.clear()
    root.addHandler(handler)

    # Reduce noise from verbose third-party loggers in normal operation.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """
    Return a module logger, ensuring logging is configured.

    Args:
        name: Logger name, typically ``__name__``.
    """
    if not _CONFIGURED:
        configure_logging()
    return logging.getLogger(name)
