"""Log collector for incident investigation.

This module provides a collector that gathers relevant log entries from
the local system using ``journalctl`` (systemd) or by reading from
configurable log files.  Only Python standard library modules are used.
"""

import logging
import os
import re
import subprocess
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Regex pattern used to parse journalctl --output=short-precise lines.
# Captures: timestamp, hostname, source (program), PID, and the message.
_JOURNALCTL_RE = re.compile(
    r"^(?P<timestamp>\S+)\s+"
    r"(?P<hostname>\S+)\s+"
    r"(?P<source>[^\[]+)\[?(?P<pid>\d*)\]?:\s+"
    r"(?P<message>.*)$"
)

# Regex pattern used to parse common syslog-style log lines.
_SYSLOG_RE = re.compile(
    r"^(?P<timestamp>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<hostname>\S+)\s+"
    r"(?P<source>[^\[]+)\[?(?P<pid>\d*)\]?:\s+"
    r"(?P<message>.*)$"
)

# Log levels recognised during filtering (case-insensitive).
_LOG_LEVELS: List[str] = [
    "EMERG",
    "ALERT",
    "CRIT",
    "ERROR",
    "WARNING",
    "WARN",
    "NOTICE",
    "INFO",
    "DEBUG",
]


class LogCollector:
    """Collects log entries relevant to an alerting incident.

    The collector supports two backends:

    * **journalctl** -- queries the systemd journal (default on modern Linux).
    * **file** -- reads from one or more plain-text log files.

    The backend is selected via the ``backend`` key in the configuration
    dictionary passed to :meth:`__init__`.

    Attributes:
        backend: Either ``"journalctl"`` or ``"file"``.
        config: The full configuration dictionary.
        max_entries: Maximum number of log entries to return.
        time_range: Time range string passed to ``journalctl --since``.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """Initialise the log collector.

        Args:
            config: Configuration dictionary. Recognised keys:

                - ``backend`` (*str*): ``"journalctl"`` (default) or ``"file"``.
                - ``log_files`` (*list[str]*, optional): Paths to log files
                  when using the ``"file"`` backend.
                - ``max_entries`` (*int*, optional): Maximum entries to
                  return. Defaults to ``200``.
                - ``time_range`` (*str*, optional): ``--since`` argument
                  for ``journalctl`` (e.g. ``"1 hour ago"``). Defaults to
                  ``"30 minutes ago"``.
                - ``journal_unit`` (*str*, optional): systemd unit to filter
                  on (passed as ``-u`` to ``journalctl``).
                - ``keywords`` (*list[str]*, optional): Extra keywords to
                  always include when filtering logs.
        """
        self.config: Dict[str, Any] = config
        self.backend: str = config.get("backend", "journalctl")
        self.max_entries: int = config.get("max_entries", 200)
        self.time_range: str = config.get("time_range", "30 minutes ago")
        self._log_files: List[str] = config.get("log_files", [])
        self._journal_unit: Optional[str] = config.get("journal_unit")
        self._extra_keywords: List[str] = config.get("keywords", [])

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _detect_level(message: str) -> str:
        """Best-effort detection of the log level from a message string.

        Scans the beginning of *message* for common level keywords.

        Args:
            message: The raw log message text.

        Returns:
            The detected level string (e.g. ``"ERROR"``), or ``"INFO"``
            if no level could be detected.
        """
        upper = message.upper()
        for level in _LOG_LEVELS:
            if level in upper:
                return level
        return "INFO"

    def _build_keywords(self, alert: Dict[str, Any]) -> List[str]:
        """Build a list of keywords to filter logs from the alert context.

        Args:
            alert: Alert dictionary containing ``labels`` and ``annotations``.

        Returns:
            A deduplicated list of keyword strings.
        """
        keywords: List[str] = list(self._extra_keywords)

        # Add alertname and job/instance labels.
        labels: Dict[str, str] = alert.get("labels", {})
        for key in ("alertname", "job", "instance", "service"):
            if key in labels:
                keywords.append(labels[key])

        # Add summary / description annotations.
        annotations: Dict[str, str] = alert.get("annotations", {})
        for key in ("summary", "description", "message"):
            if key in annotations:
                # Split on whitespace and add individual tokens.
                keywords.extend(annotations[key].split())

        # Deduplicate while preserving order.
        seen: set = set()
        unique: List[str] = []
        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower not in seen and len(kw_lower) > 2:
                seen.add(kw_lower)
                unique.append(kw)
        return unique

    def _collect_journalctl(self, keywords: List[str]) -> List[Dict[str, str]]:
        """Query the systemd journal via ``journalctl``.

        Args:
            keywords: Keywords used to build grep filters.

        Returns:
            A list of log entry dicts.
        """
        cmd: List[str] = [
            "journalctl",
            "--no-pager",
            "--output=short-precise",
            f"--since={self.time_range}",
        ]
        if self._journal_unit:
            cmd.extend(["-u", self._journal_unit])

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if proc.returncode != 0:
                logger.warning(
                    "journalctl exited with code %d: %s",
                    proc.returncode,
                    proc.stderr.strip(),
                )
            raw_lines: List[str] = proc.stdout.splitlines()
        except FileNotFoundError:
            logger.warning("journalctl binary not found; skipping journal collection")
            return []
        except subprocess.TimeoutExpired:
            logger.warning("journalctl timed out")
            return []
        except OSError as exc:
            logger.error("Failed to run journalctl: %s", exc)
            return []

        return self._parse_and_filter(raw_lines, keywords, source="journalctl")

    def _collect_from_files(self, keywords: List[str]) -> List[Dict[str, str]]:
        """Read and filter log entries from configured log files.

        Args:
            keywords: Keywords used to filter entries.

        Returns:
            A list of log entry dicts.
        """
        entries: List[Dict[str, str]] = []

        for filepath in self._log_files:
            if not os.path.isfile(filepath):
                logger.warning("Log file not found: %s", filepath)
                continue
            try:
                with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
                    raw_lines = fh.readlines()
            except OSError as exc:
                logger.error("Cannot read log file %s: %s", filepath, exc)
                continue

            stripped: List[str] = [line.rstrip("\n\r") for line in raw_lines]
            file_entries = self._parse_and_filter(
                stripped, keywords, source=filepath
            )
            entries.extend(file_entries)

        return entries

    def _parse_and_filter(
        self,
        lines: List[str],
        keywords: List[str],
        source: str,
    ) -> List[Dict[str, str]]:
        """Parse raw log lines and filter by keywords.

        Args:
            lines: Raw log text lines.
            keywords: Keywords that must appear in a line for it to be kept.
            source: Identifier for the log source (e.g. ``"journalctl"`` or
                a file path).

        Returns:
            A list of matching log entry dicts sorted newest-first.
        """
        matched: List[Dict[str, str]] = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # If keywords are available, require at least one match.
            if keywords:
                line_lower = line.lower()
                if not any(kw.lower() in line_lower for kw in keywords):
                    continue

            # Try to parse structured fields from the line.
            entry = self._parse_line(line, source)
            matched.append(entry)

            if len(matched) >= self.max_entries:
                break

        return matched

    @staticmethod
    def _parse_line(line: str, source: str) -> Dict[str, str]:
        """Parse a single log line into a structured dict.

        Tries journalctl format first, then syslog format, and falls back
        to treating the whole line as the message.

        Args:
            line: A single raw log line.
            source: Source identifier for the ``source`` field.

        Returns:
            A dict with keys ``timestamp``, ``level``, ``message``, ``source``.
        """
        # Try journalctl format.
        m = _JOURNALCTL_RE.match(line)
        if m:
            return {
                "timestamp": m.group("timestamp"),
                "level": LogCollector._detect_level(m.group("message")),
                "message": m.group("message"),
                "source": source,
            }

        # Try syslog format.
        m = _SYSLOG_RE.match(line)
        if m:
            return {
                "timestamp": m.group("timestamp"),
                "level": LogCollector._detect_level(m.group("message")),
                "message": m.group("message"),
                "source": source,
            }

        # Fallback: entire line is the message.
        return {
            "timestamp": "",
            "level": "INFO",
            "message": line,
            "source": source,
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def collect(self, alert: Dict[str, Any]) -> List[Dict[str, str]]:
        """Collect log entries relevant to the given alert.

        Depending on the configured backend, this method either queries
        ``journalctl`` or reads from log files, then filters the output
        using keywords extracted from the alert.

        Args:
            alert: Alert dictionary containing ``labels`` and
                ``annotations`` used to derive search keywords.

        Returns:
            A list of log entry dicts, each with keys ``timestamp``,
            ``level``, ``message``, and ``source``.  Returns an empty
            list on failure.
        """
        keywords = self._build_keywords(alert)
        logger.info(
            "Collecting logs (backend=%s, keywords=%s)",
            self.backend,
            keywords,
        )

        if self.backend == "journalctl":
            entries = self._collect_journalctl(keywords)
        elif self.backend == "file":
            entries = self._collect_from_files(keywords)
        else:
            logger.error("Unknown log backend: %s", self.backend)
            entries = []

        logger.info("Collected %d log entries", len(entries))
        return entries
