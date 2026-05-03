"""Markdown report exporter for investigation results.

This module provides the MarkdownExporter class for generating professional
Markdown reports from incident investigation results. The exported reports
include sections for summary, timeline, root cause analysis, recommendations,
and contextual information, all formatted with emoji headers and structured
tables/lists.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MarkdownExporter:
    """Export investigation results to professional Markdown format.

    This exporter generates well-structured Markdown reports with emoji headers,
    severity badges, confidence meters, and formatted tables/lists. The output
    is suitable for documentation, wikis, and code review platforms.

    Example::

        result = InvestigationResult(...)
        MarkdownExporter.export(result, "/path/to/report.md")
    """

    @staticmethod
    def _severity_badge(severity: str) -> str:
        """Generate a severity badge with emoji and color indicator.

        Args:
            severity: The severity level string.

        Returns:
            A formatted severity badge string.
        """
        badges = {
            "critical": "\U0001f534 **CRITICAL**",
            "high": "\U0001f7e0 **HIGH**",
            "medium": "\U0001f7e1 **MEDIUM**",
            "low": "\U0001f7e2 **LOW**",
        }
        return badges.get(severity.lower(), "\u26aa **UNKNOWN**") if severity else "\u26aa **N/A**"

    @staticmethod
    def _confidence_meter(confidence: float) -> str:
        """Generate a visual confidence meter using block characters.

        Args:
            confidence: Confidence value between 0.0 and 1.0.

        Returns:
            A string representing the visual confidence meter.
        """
        if confidence is None:
            return "N/A"
        try:
            conf = float(confidence)
        except (TypeError, ValueError):
            return "N/A"

        conf = max(0.0, min(1.0, conf))
        filled = int(round(conf * 10))
        empty = 10 - filled
        bar = "\u2588" * filled + "\u2591" * empty
        percentage = int(round(conf * 100))
        return f"[{bar}] {percentage}%"

    @staticmethod
    def _format_timestamp(value: Any) -> str:
        """Format a timestamp value into a readable string.

        Args:
            value: A timestamp value (datetime, string, or number).

        Returns:
            A formatted timestamp string.
        """
        if value is None:
            return "N/A"
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S UTC")
        return str(value)

    @staticmethod
    def _safe_get(obj: Any, attr: str, default: Any = None) -> Any:
        """Safely get an attribute from an object.

        Args:
            obj: The object to get the attribute from.
            attr: The attribute name.
            default: The default value if the attribute doesn't exist.

        Returns:
            The attribute value or the default.
        """
        if obj is None:
            return default
        return getattr(obj, attr, default)

    @classmethod
    def _build_report(cls, result: Any) -> str:
        """Build the complete Markdown report content.

        Args:
            result: An investigation result object.

        Returns:
            The complete Markdown report as a string.
        """
        lines: List[str] = []

        # Extract data from result
        title = cls._safe_get(result, "title", "") or cls._safe_get(result, "summary", "Incident Report")
        severity = cls._safe_get(result, "severity", "unknown")
        confidence = cls._safe_get(result, "confidence", None)
        root_cause = cls._safe_get(result, "root_cause", "")
        recommendations = cls._safe_get(result, "recommendations", [])
        timeline = cls._safe_get(result, "timeline", [])
        context = cls._safe_get(result, "context", {})
        created_at = cls._safe_get(result, "created_at", None) or cls._safe_get(result, "timestamp", None)

        # Convert result to dict for additional fields
        result_dict: Dict[str, Any] = {}
        if hasattr(result, "to_dict"):
            try:
                result_dict = result.to_dict()
            except Exception:
                pass

        # --- Header ---
        lines.append(f"# \U0001f50d Incident Investigation Report")
        lines.append("")
        lines.append(f"## {title}")
        lines.append("")

        # Metadata table
        lines.append("| Field | Value |")
        lines.append("|-------|-------|")
        lines.append(f"| **Severity** | {cls._severity_badge(severity)} |")
        lines.append(f"| **Confidence** | {cls._confidence_meter(confidence)} |")
        lines.append(f"| **Generated** | {cls._format_timestamp(created_at)} |")
        lines.append("")

        # --- Summary ---
        summary = cls._safe_get(result, "summary", "")
        if summary:
            lines.append("---")
            lines.append("")
            lines.append("## \U0001f4cb Summary")
            lines.append("")
            lines.append(str(summary))
            lines.append("")

        # --- Timeline ---
        lines.append("---")
        lines.append("")
        lines.append("## \u23f0 Timeline")
        lines.append("")

        if timeline and isinstance(timeline, (list, tuple)):
            for i, event in enumerate(timeline, 1):
                if isinstance(event, dict):
                    timestamp = event.get("timestamp", event.get("time", ""))
                    description = event.get("description", event.get("event", ""))
                    lines.append(
                        f"**{i}.** `{cls._format_timestamp(timestamp)}` - {description}"
                    )
                else:
                    lines.append(f"**{i}.** {event}")
                lines.append("")
        else:
            lines.append("_No timeline events recorded._")
            lines.append("")

        # --- Root Cause Analysis ---
        lines.append("---")
        lines.append("")
        lines.append("## \U0001f9ea Root Cause Analysis")
        lines.append("")

        if root_cause:
            lines.append(str(root_cause))
        else:
            lines.append("_No root cause analysis available._")
        lines.append("")

        # --- Recommendations ---
        lines.append("---")
        lines.append("")
        lines.append("## \U0001f4a1 Recommendations")
        lines.append("")

        if recommendations and isinstance(recommendations, (list, tuple)):
            for i, rec in enumerate(recommendations, 1):
                if isinstance(rec, dict):
                    priority = rec.get("priority", "")
                    text = rec.get("text", rec.get("recommendation", ""))
                    if priority:
                        lines.append(f"{i}. **[{priority.upper()}]** {text}")
                    else:
                        lines.append(f"{i}. {text}")
                else:
                    lines.append(f"{i}. {rec}")
            lines.append("")
        else:
            lines.append("_No recommendations available._")
            lines.append("")

        # --- Context ---
        lines.append("---")
        lines.append("")
        lines.append("## \U0001f4c4 Context")
        lines.append("")

        if context and isinstance(context, dict):
            lines.append("| Key | Value |")
            lines.append("|-----|-------|")
            for key, value in context.items():
                display_value = str(value) if value is not None else "N/A"
                # Truncate long values
                if len(display_value) > 200:
                    display_value = display_value[:197] + "..."
                lines.append(f"| **{key}** | {display_value} |")
            lines.append("")
        else:
            lines.append("_No additional context provided._")
            lines.append("")

        # --- Footer ---
        lines.append("---")
        lines.append("")
        lines.append(
            f"_Report generated by IncidentPilot on "
            f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}_"
        )
        lines.append("")

        return "\n".join(lines)

    @classmethod
    def export(cls, result: Any, filepath: str) -> bool:
        """Export an investigation result to a Markdown file.

        Args:
            result: An investigation result object. Should have attributes
                such as title, summary, severity, confidence, root_cause,
                recommendations, timeline, and context. A ``to_dict()`` method
                is optional but supported.
            filepath: The output file path for the Markdown report.

        Returns:
            True if the export was successful, False otherwise.
        """
        try:
            report_content = cls._build_report(result)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(report_content)
            logger.info("Markdown report exported to %s", filepath)
            return True
        except (IOError, OSError) as e:
            logger.error("Failed to write Markdown report to %s: %s", filepath, e)
            return False
        except Exception as e:
            logger.error("Unexpected error exporting Markdown report: %s", e)
            return False
