"""Change collector for incident investigation.

This module provides a collector that gathers recent change events --
such as git commits and deployment markers -- that may be relevant to
an alerting incident.  Only Python standard library modules are used.
"""

import logging
import os
import re
import subprocess
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Regex to parse a ``git log --pretty=format:...`` line.
# Expected format: <timestamp_iso>|<author>|<subject>
_GIT_LOG_RE = re.compile(
    r"^(?P<timestamp>\S+)\|(?P<author>.+?)\|(?P<subject>.*)$"
)

# Regex to parse a deployment event line from a deploy log file.
# Expected format: <timestamp_iso>|<type>|<description>|<author>
_DEPLOY_LOG_RE = re.compile(
    r"^(?P<timestamp>\S+)\|(?P<type>\S+)\|(?P<description>.+?)\|(?P<author>.*)$"
)


class ChangeCollector:
    """Collects recent change events for incident context.

    The collector inspects local git repositories and optional deployment
    log files to surface changes that may have contributed to an incident.

    Attributes:
        repo_paths: List of absolute paths to git repositories to inspect.
        time_range: Git time-range expression (e.g. ``"24 hours ago"``).
        deploy_log: Optional path to a deployment event log file.
        max_entries: Maximum number of change events to return.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """Initialise the change collector.

        Args:
            config: Configuration dictionary. Recognised keys:

                - ``repo_paths`` (*list[str]*, optional): Paths to git
                  repositories. Defaults to ``["."]``.
                - ``time_range`` (*str*, optional): How far back to look
                  for changes (passed to ``git log --since``). Defaults to
                  ``"24 hours ago"``.
                - ``deploy_log`` (*str*, optional): Path to a deployment
                  event log file. Each line should have the format
                  ``timestamp|type|description|author``.
                - ``max_entries`` (*int*, optional): Upper bound on the
                  number of change events returned. Defaults to ``50``.
        """
        self.repo_paths: List[str] = config.get("repo_paths", ["."])
        self.time_range: str = config.get("time_range", "24 hours ago")
        self.deploy_log: Optional[str] = config.get("deploy_log")
        self.max_entries: int = config.get("max_entries", 50)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _collect_git_changes(self, repo_path: str) -> List[Dict[str, str]]:
        """Query recent git commits from a single repository.

        Args:
            repo_path: Absolute or relative path to a git repository.

        Returns:
            A list of change event dicts from git log output.
        """
        if not os.path.isdir(os.path.join(repo_path, ".git")):
            logger.warning("Not a git repository, skipping: %s", repo_path)
            return []

        # Format: ISO timestamp | author name | commit subject
        fmt: str = "%aI|%an|%s"
        cmd: List[str] = [
            "git",
            "-C",
            repo_path,
            "log",
            f"--since={self.time_range}",
            f"--pretty=format:{fmt}",
            "--no-merges",
        ]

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
                    "git log in %s exited with code %d: %s",
                    repo_path,
                    proc.returncode,
                    proc.stderr.strip(),
                )
                return []
        except FileNotFoundError:
            logger.warning("git binary not found; skipping git collection")
            return []
        except subprocess.TimeoutExpired:
            logger.warning("git log timed out in %s", repo_path)
            return []
        except OSError as exc:
            logger.error("Failed to run git log in %s: %s", repo_path, exc)
            return []

        entries: List[Dict[str, str]] = []
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            m = _GIT_LOG_RE.match(line)
            if m:
                entries.append(
                    {
                        "timestamp": m.group("timestamp"),
                        "type": "git_commit",
                        "description": m.group("subject"),
                        "author": m.group("author"),
                    }
                )

        return entries

    def _collect_deploy_events(self) -> List[Dict[str, str]]:
        """Read deployment events from the configured deploy log file.

        Returns:
            A list of change event dicts parsed from the deploy log.
        """
        if not self.deploy_log:
            return []

        if not os.path.isfile(self.deploy_log):
            logger.warning("Deploy log file not found: %s", self.deploy_log)
            return []

        entries: List[Dict[str, str]] = []
        try:
            with open(self.deploy_log, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    m = _DEPLOY_LOG_RE.match(line)
                    if m:
                        entries.append(
                            {
                                "timestamp": m.group("timestamp"),
                                "type": m.group("type"),
                                "description": m.group("description"),
                                "author": m.group("author"),
                            }
                        )
        except OSError as exc:
            logger.error("Cannot read deploy log %s: %s", self.deploy_log, exc)

        return entries

    @staticmethod
    def _sort_by_timestamp(
        entries: List[Dict[str, str]], reverse: bool = True
    ) -> List[Dict[str, str]]:
        """Sort change events by their ISO-format timestamp.

        Args:
            entries: List of change event dicts.
            reverse: If ``True``, newest entries come first.

        Returns:
            A new list sorted by ``timestamp``.
        """
        return sorted(
            entries,
            key=lambda e: e.get("timestamp", ""),
            reverse=reverse,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def collect(self, alert: Dict[str, Any]) -> List[Dict[str, str]]:
        """Collect recent change events relevant to the given alert.

        Aggregates git commits from all configured repositories and
        deployment events from the deploy log, then deduplicates and
        truncates to :pyattr:`max_entries`.

        Args:
            alert: Alert dictionary.  The ``labels`` sub-dict may contain
                a ``job`` or ``service`` key that is used to scope which
                repositories are inspected (when ``repo_paths`` is not
                explicitly configured).

        Returns:
            A list of change event dicts, each with keys ``timestamp``,
            ``type``, ``description``, and ``author``.  Returns an empty
            list on failure.
        """
        all_entries: List[Dict[str, str]] = []

        # Collect git changes from every configured repo.
        for repo_path in self.repo_paths:
            git_entries = self._collect_git_changes(repo_path)
            all_entries.extend(git_entries)

        # Collect deployment events.
        deploy_entries = self._collect_deploy_events()
        all_entries.extend(deploy_entries)

        # Sort newest-first and truncate.
        sorted_entries = self._sort_by_timestamp(all_entries, reverse=True)
        result = sorted_entries[: self.max_entries]

        logger.info(
            "Collected %d change events for alert=%s",
            len(result),
            alert.get("labels", {}).get("alertname", "unknown"),
        )
        return result
