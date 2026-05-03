"""General-purpose helper utilities for IncidentPilot.

Provides logging configuration, timestamp formatting, text truncation,
duration formatting, and severity-to-color mapping.
"""

import logging
import os
import time
from typing import Optional


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """Configure and return the root IncidentPilot logger.

    Sets up console (and optional file) logging with a consistent format.
    If the logger is already configured this function is a no-op to avoid
    duplicate handlers.

    Args:
        level: The logging level (e.g. ``logging.DEBUG``).
        log_file: Optional path to a log file.  When provided a
            ``FileHandler`` is added alongside the console handler.
        format_string: Custom format string.  Defaults to a human-readable
            format including timestamp, level, and message.

    Returns:
        The configured ``logging.Logger`` instance named ``"incidentpilot"``.
    """
    logger = logging.getLogger("incidentpilot")

    if logger.handlers:
        # Already configured – avoid duplicate handlers
        return logger

    if format_string is None:
        format_string = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    formatter = logging.Formatter(format_string)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Optional file handler
    if log_file:
        try:
            log_dir = os.path.dirname(log_file)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError as exc:
            logger.warning("Could not create log file %s: %s", log_file, exc)

    logger.setLevel(level)
    return logger


def get_timestamp() -> str:
    """Return the current UTC time as an ISO-8601 string.

    Returns:
        A string like ``"2025-06-01T12:34:56Z"``.
    """
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def truncate_text(text: str, max_length: int) -> str:
    """Truncate *text* to at most *max_length* characters.

    If the text exceeds *max_length* it is truncated and an ellipsis
    (``...``) is appended so the total length equals *max_length*.

    Args:
        text: The source string.
        max_length: Maximum number of characters in the result (must be >= 4
            if truncation is needed).

    Returns:
        The original string if it fits, or a truncated version ending with
        ``...``.

    Raises:
        ValueError: If *max_length* is less than 0.
    """
    if max_length < 0:
        raise ValueError("max_length must be non-negative")
    if len(text) <= max_length:
        return text
    if max_length <= 3:
        return text[:max_length]
    return text[: max_length - 3] + "..."


def format_duration(seconds: float) -> str:
    """Format a duration given in seconds into a human-readable string.

    Examples:
        >>> format_duration(0)
        '0s'
        >>> format_duration(45)
        '45s'
        >>> format_duration(125)
        '2m 5s'
        >>> format_duration(3725)
        '1h 2m 5s'

    Args:
        seconds: The duration in seconds.  Must be non-negative.

    Returns:
        A formatted string such as ``"1h 2m 5s"``.
    """
    if seconds < 0:
        seconds = 0.0

    total_seconds = int(seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)

    parts: list[str] = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")

    return " ".join(parts)


def severity_color(severity: str) -> str:
    """Return an ANSI color code appropriate for the given severity level.

    The mapping is:

    - ``critical`` / ``fatal`` -> red
    - ``error`` -> red
    - ``warning`` / ``warn`` -> yellow
    - ``info`` -> blue
    - ``debug`` -> dim/gray
    - anything else -> reset

    Args:
        severity: A case-insensitive severity label.

    Returns:
        An ANSI escape sequence string.
    """
    from .display import Colors  # noqa: WPS433 (delayed import to avoid cycles)

    mapping = {
        "critical": Colors.RED + Colors.BOLD,
        "fatal": Colors.RED + Colors.BOLD,
        "error": Colors.RED,
        "warning": Colors.YELLOW,
        "warn": Colors.YELLOW,
        "info": Colors.BLUE,
        "debug": Colors.DIM,
    }

    return mapping.get(severity.lower(), Colors.RESET)
