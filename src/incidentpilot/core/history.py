"""Investigation history manager for IncidentPilot.

Persists investigation results to a local JSON file and provides
querying, filtering, and statistical summary capabilities.
"""

import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class HistoryManager:
    """Manage investigation history stored in a JSON file.

    The default storage location is ``~/.incidentpilot/history.json``.
    All file I/O errors are caught and logged so that history failures
    never crash the main application.

    Args:
        history_dir: Directory that holds the history JSON file.
            Defaults to ``~/.incidentpilot``.
        history_file: Basename of the history file.
            Defaults to ``history.json``.
    """

    DEFAULT_DIR = os.path.join(os.path.expanduser("~"), ".incidentpilot")
    DEFAULT_FILE = "history.json"

    def __init__(
        self,
        history_dir: Optional[str] = None,
        history_file: Optional[str] = None,
    ) -> None:
        self._history_dir: str = history_dir or self.DEFAULT_DIR
        self._history_path: str = os.path.join(
            self._history_dir, history_file or self.DEFAULT_FILE
        )
        self._records: List[Dict[str, Any]] = []
        self._ensure_dir()
        self._load()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_dir(self) -> None:
        """Create the history directory if it does not exist."""
        try:
            os.makedirs(self._history_dir, exist_ok=True)
        except OSError:
            pass  # will be handled at write time

    def _load(self) -> None:
        """Load history records from the JSON file.

        If the file does not exist or cannot be parsed the internal
        record list is left empty.
        """
        if not os.path.isfile(self._history_path):
            self._records = []
            return
        try:
            with open(self._history_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                self._records = data
            else:
                self._records = []
        except (OSError, json.JSONDecodeError):
            self._records = []

    def _save(self) -> None:
        """Persist the current record list to the JSON file."""
        try:
            self._ensure_dir()
            with open(self._history_path, "w", encoding="utf-8") as fh:
                json.dump(self._records, fh, indent=2, ensure_ascii=False)
        except OSError as exc:
            # History is best-effort – never raise
            print(f"[WARN] Could not save history: {exc}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def save(self, result: Dict[str, Any]) -> bool:
        """Save an investigation result to history.

        A timestamp (``saved_at``) is automatically added to the record.

        Args:
            result: A dictionary representing the investigation result.
                Expected keys include at least ``category``, ``severity``,
                and ``summary``, but any dict is accepted.

        Returns:
            True if the record was saved successfully, False otherwise.
        """
        try:
            record = dict(result)
            record["saved_at"] = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
            )
            self._records.append(record)
            self._save()
            return True
        except Exception:
            return False

    def list_records(
        self,
        limit: int = 20,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return history records, optionally filtered by severity.

        Results are returned in reverse chronological order (newest first).

        Args:
            limit: Maximum number of records to return.  Must be >= 1.
            severity: If provided, only records whose ``severity`` field
                matches (case-insensitive) are returned.

        Returns:
            A list of record dictionaries.
        """
        if limit < 1:
            limit = 1

        records = self._records

        if severity is not None:
            sev_lower = severity.lower()
            records = [
                r
                for r in records
                if r.get("severity", "").lower() == sev_lower
            ]

        # Newest first
        records = list(reversed(records))
        return records[:limit]

    def find_related(
        self,
        category: str,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Find past incidents related to the given *category*.

        Matching is case-insensitive and checks the ``category`` field
        of each record.

        Args:
            category: The category to search for.
            limit: Maximum number of related records to return.

        Returns:
            A list of matching record dictionaries, newest first.
        """
        if limit < 1:
            limit = 1

        cat_lower = category.lower()
        related = [
            r
            for r in self._records
            if r.get("category", "").lower() == cat_lower
            or (isinstance(r.get("alert"), dict) and r["alert"].get("category", "").lower() == cat_lower)
        ]
        related = list(reversed(related))
        return related[:limit]

    def get_stats(self, days: int = 30) -> Dict[str, Any]:
        """Return summary statistics for recent history.

        Args:
            days: How many days back to consider.  Must be >= 1.

        Returns:
            A dictionary with the following keys:

            - ``total``: total number of records in the time window
            - ``by_severity``: dict mapping severity to count
            - ``categories``: dict mapping category to count
            - ``oldest``: ISO timestamp of the oldest record in the window
            - ``newest``: ISO timestamp of the newest record in the window
        """
        if days < 1:
            days = 1

        cutoff = datetime.now(timezone.utc).timestamp() - days * 86400

        recent: List[Dict[str, Any]] = []
        for record in self._records:
            saved_at = record.get("saved_at", "")
            try:
                ts = datetime.strptime(saved_at, "%Y-%m-%dT%H:%M:%SZ").replace(
                    tzinfo=timezone.utc
                ).timestamp()
            except (ValueError, TypeError):
                ts = 0.0
            if ts >= cutoff:
                recent.append(record)

        by_severity: Dict[str, int] = {}
        categories: Dict[str, int] = {}
        timestamps: List[str] = []

        for r in recent:
            sev = r.get("severity", "unknown")
            by_severity[sev] = by_severity.get(sev, 0) + 1

            cat = r.get("category", "unknown")
            categories[cat] = categories.get(cat, 0) + 1

            ts = r.get("saved_at", "")
            if ts:
                timestamps.append(ts)

        timestamps.sort()

        return {
            "total": len(recent),
            "by_severity": by_severity,
            "categories": categories,
            "oldest": timestamps[0] if timestamps else None,
            "newest": timestamps[-1] if timestamps else None,
        }

    @property
    def records(self) -> List[Dict[str, Any]]:
        """Return a shallow copy of all stored records."""
        return list(self._records)

    @property
    def history_path(self) -> str:
        """Return the filesystem path to the history JSON file."""
        return self._history_path
