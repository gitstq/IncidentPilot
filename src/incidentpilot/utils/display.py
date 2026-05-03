"""Terminal display utilities for IncidentPilot.

Provides colored output, banners, tables, and step progress indicators.
All functions respect the NO_COLOR environment variable and tty detection.
"""

import os
import sys
from typing import List, Optional


class Colors:
    """ANSI color code constants for terminal output.

    Attributes:
        RESET: Reset all styles.
        RED: Red foreground.
        GREEN: Green foreground.
        YELLOW: Yellow foreground.
        BLUE: Blue foreground.
        MAGENTA: Magenta foreground.
        CYAN: Cyan foreground.
        BOLD: Bold text.
        DIM: Dimmed text.
    """

    RESET = "\033[0m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    BOLD = "\033[1m"
    DIM = "\033[2m"


def _supports_color() -> bool:
    """Check whether the current terminal supports colored output.

    Returns:
        True if colors are supported, False otherwise.
    """
    if os.environ.get("NO_COLOR"):
        return False
    if not sys.stdout.isatty():
        return False
    return True


def _colorize(text: str, color: str) -> str:
    """Wrap *text* with the given ANSI *color* code.

    If the terminal does not support colors the text is returned unchanged.

    Args:
        text: The string to colorize.
        color: An ANSI escape sequence from the Colors class.

    Returns:
        The colorized string, or the original string when colors are disabled.
    """
    if _supports_color():
        return f"{color}{text}{Colors.RESET}"
    return text


def print_banner(version: str = "1.0.0") -> None:
    """Display the IncidentPilot ASCII art banner.

    Args:
        version: The version string to display in the banner.
    """
    banner_lines = [
        "╔══════════════════════════════════════════════╗",
        f"║  🚨 IncidentPilot v{version:<24} ║",
        "║  AI-Powered Incident Investigation Engine    ║",
        "╚══════════════════════════════════════════════╝",
    ]
    for line in banner_lines:
        if _supports_color():
            print(_colorize(line, Colors.CYAN))
        else:
            print(line)


def print_success(msg: str) -> None:
    """Print a success message with a green checkmark prefix.

    Args:
        msg: The message to display.
    """
    prefix = _colorize("[OK]", Colors.GREEN)
    print(f"{prefix} {msg}")


def print_error(msg: str) -> None:
    """Print an error message with a red cross prefix.

    Args:
        msg: The message to display.
    """
    prefix = _colorize("[ERROR]", Colors.RED)
    print(f"{prefix} {msg}", file=sys.stderr)


def print_warning(msg: str) -> None:
    """Print a warning message with a yellow exclamation prefix.

    Args:
        msg: The message to display.
    """
    prefix = _colorize("[WARN]", Colors.YELLOW)
    print(f"{prefix} {msg}")


def print_info(msg: str) -> None:
    """Print an informational message with a blue info prefix.

    Args:
        msg: The message to display.
    """
    prefix = _colorize("[INFO]", Colors.BLUE)
    print(f"{prefix} {msg}")


def print_step(current: int, total: int, description: str) -> None:
    """Print a workflow step indicator.

    Displays the step in the format ``[current/total] description``
    with the step number highlighted.

    Args:
        current: The current step number (1-based).
        total: The total number of steps.
        description: A human-readable description of the step.

    Raises:
        ValueError: If *current* or *total* is not a positive integer,
                    or if *current* exceeds *total*.
    """
    if current < 1 or total < 1:
        raise ValueError("current and total must be positive integers")
    if current > total:
        raise ValueError("current must not exceed total")

    step_str = _colorize(f"[{current}/{total}]", Colors.BOLD)
    print(f"  {step_str} {description}")


def print_table(headers: List[str], rows: List[List[str]]) -> None:
    """Print a simple aligned table to stdout.

    Column widths are automatically calculated from the longest cell in
    each column.

    Args:
        headers: A list of column header strings.
        rows: A list of rows, where each row is a list of strings.

    Raises:
        ValueError: If *headers* is empty or if any row has a different
                    length than *headers*.
    """
    if not headers:
        raise ValueError("headers must not be empty")

    # Validate row lengths
    col_count = len(headers)
    for idx, row in enumerate(rows):
        if len(row) != col_count:
            raise ValueError(
                f"Row {idx} has {len(row)} columns, expected {col_count}"
            )

    # Determine column widths
    col_widths: List[int] = []
    for col_idx in range(col_count):
        max_width = len(headers[col_idx])
        for row in rows:
            cell_len = len(row[col_idx]) if col_idx < len(row) else 0
            if cell_len > max_width:
                max_width = cell_len
        col_widths.append(max_width)

    def _format_row(cells: List[str]) -> str:
        parts: List[str] = []
        for col_idx, cell in enumerate(cells):
            parts.append(cell.ljust(col_widths[col_idx]))
        return " | ".join(parts)

    # Print header separator, header, and row separator
    separator = "-+-".join("-" * w for w in col_widths)
    if _supports_color():
        print(_colorize(_format_row(headers), Colors.BOLD))
        print(_colorize(separator, Colors.DIM))
    else:
        print(_format_row(headers))
        print(separator)

    # Print data rows
    for row in rows:
        print(_format_row(row))
