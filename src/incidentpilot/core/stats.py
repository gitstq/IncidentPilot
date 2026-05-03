"""Statistical analysis of investigation history for IncidentPilot.

Consumes a list of history records and produces summary metrics,
severity breakdowns, and recurring-pattern detection.
"""

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class StatsAnalyzer:
    """Analyze investigation history records and extract insights.

    Args:
        records: A list of history record dictionaries.  Each record is
            expected to have at least ``severity``, ``category``,
            ``saved_at``, and optionally ``resolution_time`` (in seconds).
    """

    def __init__(self, records: List[Dict[str, Any]]) -> None:
        self._records: List[Dict[str, Any]] = list(records)

    def analyze(self, days: int = 30) -> Dict[str, Any]:
        """Produce a statistical summary for the given time window.

        Args:
            days: Number of days to look back from now.  Must be >= 1.

        Returns:
            A dictionary containing:

            - ``total``: number of incidents in the window
            - ``by_severity``: ``{severity: count, ...}``
            - ``avg_resolution_time``: average resolution time in seconds,
              or ``None`` if no records have a ``resolution_time`` field
            - ``top_category``: the most common category, or ``None``
            - ``patterns``: list of detected pattern dicts from
              :meth:`_detect_patterns`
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

        # Severity breakdown
        severity_counter: Counter = Counter()
        category_counter: Counter = Counter()
        resolution_times: List[float] = []

        for r in recent:
            severity_counter[r.get("severity", "unknown")] += 1
            category_counter[r.get("category", "unknown")] += 1
            rt = r.get("resolution_time")
            if rt is not None:
                try:
                    resolution_times.append(float(rt))
                except (TypeError, ValueError):
                    pass

        avg_resolution: Optional[float] = None
        if resolution_times:
            avg_resolution = sum(resolution_times) / len(resolution_times)

        top_category: Optional[str] = None
        if category_counter:
            top_category = category_counter.most_common(1)[0][0]

        patterns = self._detect_patterns(recent)

        return {
            "total": len(recent),
            "by_severity": dict(severity_counter),
            "avg_resolution_time": avg_resolution,
            "top_category": top_category,
            "patterns": patterns,
        }

    def _detect_patterns(
        self, records: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify recurring patterns across the given records.

        Currently detects:

        1. **Recurring categories** – categories that appear 3 or more
           times within the dataset.
        2. **Severity escalation** – cases where the same category has
           appeared with increasing severity over time.
        3. **Frequent time-of-day** – the most common hour of day for
           incidents.

        Args:
            records: The records to analyze.

        Returns:
            A list of pattern dictionaries, each with a ``type`` key
            describing the kind of pattern and additional contextual
            keys.
        """
        patterns: List[Dict[str, Any]] = []

        if not records:
            return patterns

        # --- Pattern 1: Recurring categories (>= 3 occurrences) ---
        category_counter: Counter = Counter()
        for r in records:
            category_counter[r.get("category", "unknown")] += 1

        for cat, count in category_counter.most_common():
            if count >= 3:
                patterns.append(
                    {
                        "type": "recurring_category",
                        "category": cat,
                        "count": count,
                        "description": (
                            f"Category '{cat}' occurred {count} times"
                        ),
                    }
                )

        # --- Pattern 2: Severity escalation per category ---
        severity_order = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        cat_records: Dict[str, List[Dict[str, Any]]] = {}
        for r in records:
            cat = r.get("category", "unknown")
            cat_records.setdefault(cat, []).append(r)

        for cat, cat_list in cat_records.items():
            if len(cat_list) < 2:
                continue
            # Sort by saved_at
            cat_list_sorted = sorted(
                cat_list,
                key=lambda x: x.get("saved_at", ""),
            )
            levels = [
                severity_order.get(
                    r.get("severity", "").lower(), 0
                )
                for r in cat_list_sorted
            ]
            # Check if there is a general upward trend
            increasing = all(
                levels[i] <= levels[i + 1] for i in range(len(levels) - 1)
            )
            if increasing and levels[-1] > levels[0] and levels[-1] >= 3:
                patterns.append(
                    {
                        "type": "severity_escalation",
                        "category": cat,
                        "from_severity": cat_list_sorted[0].get(
                            "severity", "unknown"
                        ),
                        "to_severity": cat_list_sorted[-1].get(
                            "severity", "unknown"
                        ),
                        "description": (
                            f"Category '{cat}' shows escalating severity: "
                            f"{cat_list_sorted[0].get('severity')} -> "
                            f"{cat_list_sorted[-1].get('severity')}"
                        ),
                    }
                )

        # --- Pattern 3: Frequent time-of-day ---
        hour_counter: Counter = Counter()
        for r in records:
            saved_at = r.get("saved_at", "")
            try:
                dt = datetime.strptime(
                    saved_at, "%Y-%m-%dT%H:%M:%SZ"
                )
                hour_counter[dt.hour] += 1
            except (ValueError, TypeError):
                pass

        if hour_counter:
            most_common_hour, hour_count = hour_counter.most_common(1)[0]
            if hour_count >= 2:
                patterns.append(
                    {
                        "type": "frequent_time_of_day",
                        "hour": most_common_hour,
                        "count": hour_count,
                        "description": (
                            f"Incidents frequently occur around "
                            f"{most_common_hour:02d}:00 "
                            f"({hour_count} occurrences)"
                        ),
                    }
                )

        return patterns
