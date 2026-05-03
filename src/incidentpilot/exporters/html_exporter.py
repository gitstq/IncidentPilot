"""HTML report exporter for investigation results.

This module provides the HtmlExporter class for generating self-contained
HTML reports from incident investigation results. The exported reports
feature a professional dark theme design with inline CSS, responsive layout,
color-coded severity indicators, and require no external dependencies.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from html import escape

logger = logging.getLogger(__name__)


class HtmlExporter:
    """Export investigation results to self-contained HTML format.

    This exporter generates professional HTML reports with:
    - Dark theme design with inline CSS (no external dependencies)
    - Color-coded severity indicators
    - Responsive layout for desktop and mobile
    - Sections for timeline, root cause, recommendations, and context
    - Clean, modern typography

    Example::

        result = InvestigationResult(...)
        HtmlExporter.export(result, "/path/to/report.html")
    """

    # Severity color mapping for CSS
    SEVERITY_COLORS: Dict[str, str] = {
        "critical": "#ef4444",
        "high": "#f97316",
        "medium": "#eab308",
        "low": "#22c55e",
    }

    SEVERITY_BG_COLORS: Dict[str, str] = {
        "critical": "rgba(239, 68, 68, 0.15)",
        "high": "rgba(249, 115, 22, 0.15)",
        "medium": "rgba(234, 179, 8, 0.15)",
        "low": "rgba(34, 197, 94, 0.15)",
    }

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

    @staticmethod
    def _escape_html(text: str) -> str:
        """Escape HTML special characters in text.

        Args:
            text: The text to escape.

        Returns:
            HTML-escaped text.
        """
        if not text:
            return ""
        return escape(str(text))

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

    @classmethod
    def _build_html(cls, result: Any) -> str:
        """Build the complete self-contained HTML report.

        Args:
            result: An investigation result object.

        Returns:
            The complete HTML document as a string.
        """
        # Extract data from result
        title = cls._safe_get(result, "title", "") or cls._safe_get(result, "summary", "Incident Report")
        severity = (cls._safe_get(result, "severity", "unknown") or "unknown").lower()
        confidence = cls._safe_get(result, "confidence", None)
        root_cause = cls._safe_get(result, "root_cause", "")
        recommendations = cls._safe_get(result, "recommendations", [])
        timeline = cls._safe_get(result, "timeline", [])
        context = cls._safe_get(result, "context", {})
        summary = cls._safe_get(result, "summary", "")
        created_at = cls._safe_get(result, "created_at", None) or cls._safe_get(result, "timestamp", None)

        severity_color = cls.SEVERITY_COLORS.get(severity, "#6b7280")
        severity_bg = cls.SEVERITY_BG_COLORS.get(severity, "rgba(107, 114, 128, 0.15)")

        # Confidence bar
        confidence_pct = 0
        try:
            confidence_pct = int(round(float(confidence) * 100)) if confidence is not None else 0
        except (TypeError, ValueError):
            pass

        # Build timeline HTML
        timeline_html = ""
        if timeline and isinstance(timeline, (list, tuple)):
            for i, event in enumerate(timeline, 1):
                if isinstance(event, dict):
                    ts = event.get("timestamp", event.get("time", ""))
                    desc = event.get("description", event.get("event", ""))
                    timeline_html += f"""
                    <div class="timeline-item">
                        <div class="timeline-number">{i}</div>
                        <div class="timeline-content">
                            <span class="timeline-time">{cls._escape_html(cls._format_timestamp(ts))}</span>
                            <p>{cls._escape_html(desc)}</p>
                        </div>
                    </div>"""
        else:
            timeline_html = '<p class="empty-text">No timeline events recorded.</p>'

        # Build recommendations HTML
        recommendations_html = ""
        if recommendations and isinstance(recommendations, (list, tuple)):
            for i, rec in enumerate(recommendations, 1):
                if isinstance(rec, dict):
                    priority = rec.get("priority", "")
                    text = rec.get("text", rec.get("recommendation", ""))
                    priority_badge = ""
                    if priority:
                        p_color = cls.SEVERITY_COLORS.get(priority.lower(), "#6b7280")
                        priority_badge = f'<span class="priority-badge" style="background:{p_color}20;color:{p_color};border:1px solid {p_color}40">{cls._escape_html(priority.upper())}</span> '
                    recommendations_html += f"""
                    <div class="recommendation-item">
                        <span class="rec-number">{i}</span>
                        <div class="rec-content">
                            {priority_badge}
                            <span>{cls._escape_html(text)}</span>
                        </div>
                    </div>"""
            recommendations_html = f'<div class="recommendations-list">{recommendations_html}</div>'
        else:
            recommendations_html = '<p class="empty-text">No recommendations available.</p>'

        # Build context HTML
        context_html = ""
        if context and isinstance(context, dict):
            context_rows = ""
            for key, value in context.items():
                display_value = str(value) if value is not None else "N/A"
                if len(display_value) > 500:
                    display_value = display_value[:497] + "..."
                context_rows += f"""
                <tr>
                    <td class="context-key">{cls._escape_html(key)}</td>
                    <td class="context-value">{cls._escape_html(display_value)}</td>
                </tr>"""
            context_html = f'<table class="context-table"><tbody>{context_rows}</tbody></table>'
        else:
            context_html = '<p class="empty-text">No additional context provided.</p>'

        # Root cause HTML
        root_cause_html = (
            f"<p>{cls._escape_html(root_cause)}</p>"
            if root_cause
            else '<p class="empty-text">No root cause analysis available.</p>'
        )

        # Summary HTML
        summary_html = (
            f"<p>{cls._escape_html(summary)}</p>"
            if summary
            else ""
        )

        generated_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{cls._escape_html(title)} - Incident Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background-color: #0f172a;
            color: #e2e8f0;
            line-height: 1.7;
            padding: 2rem;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}
        .header {{
            border-bottom: 2px solid #1e293b;
            padding-bottom: 1.5rem;
            margin-bottom: 2rem;
        }}
        .header h1 {{
            font-size: 1.5rem;
            color: #94a3b8;
            font-weight: 500;
            margin-bottom: 0.5rem;
        }}
        .header h2 {{
            font-size: 1.8rem;
            color: #f1f5f9;
            font-weight: 700;
        }}
        .meta-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-top: 1.5rem;
        }}
        .meta-card {{
            background: #1e293b;
            border-radius: 8px;
            padding: 1rem;
            border: 1px solid #334155;
        }}
        .meta-card .label {{
            font-size: 0.75rem;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.25rem;
        }}
        .meta-card .value {{
            font-size: 1rem;
            color: #e2e8f0;
        }}
        .severity-badge {{
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 9999px;
            font-weight: 600;
            font-size: 0.85rem;
            color: {severity_color};
            background: {severity_bg};
            border: 1px solid {severity_color}40;
        }}
        .confidence-bar {{
            width: 100%;
            height: 8px;
            background: #1e293b;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 0.5rem;
        }}
        .confidence-fill {{
            height: 100%;
            background: {severity_color};
            border-radius: 4px;
            transition: width 0.3s ease;
        }}
        .section {{
            margin-bottom: 2rem;
        }}
        .section-title {{
            font-size: 1.3rem;
            font-weight: 600;
            color: #f1f5f9;
            margin-bottom: 1rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid #1e293b;
        }}
        .section-title .icon {{
            margin-right: 0.5rem;
        }}
        .timeline {{
            position: relative;
            padding-left: 2rem;
        }}
        .timeline::before {{
            content: '';
            position: absolute;
            left: 0.5rem;
            top: 0;
            bottom: 0;
            width: 2px;
            background: #334155;
        }}
        .timeline-item {{
            position: relative;
            margin-bottom: 1.25rem;
        }}
        .timeline-number {{
            position: absolute;
            left: -2rem;
            top: 0.15rem;
            width: 1.25rem;
            height: 1.25rem;
            background: #334155;
            border: 2px solid #475569;
            border-radius: 50%;
            color: #e2e8f0;
            font-size: 0.65rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
        }}
        .timeline-content {{
            background: #1e293b;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            border: 1px solid #334155;
        }}
        .timeline-time {{
            font-size: 0.8rem;
            color: #64748b;
            font-family: 'SF Mono', 'Fira Code', monospace;
        }}
        .timeline-content p {{
            margin-top: 0.25rem;
            color: #cbd5e1;
        }}
        .root-cause {{
            background: #1e293b;
            border-radius: 8px;
            padding: 1.25rem;
            border-left: 4px solid {severity_color};
        }}
        .root-cause p {{
            color: #cbd5e1;
        }}
        .recommendations-list {{
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }}
        .recommendation-item {{
            display: flex;
            align-items: flex-start;
            gap: 0.75rem;
            background: #1e293b;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            border: 1px solid #334155;
        }}
        .rec-number {{
            min-width: 1.5rem;
            height: 1.5rem;
            background: #334155;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.75rem;
            font-weight: 600;
            color: #94a3b8;
            flex-shrink: 0;
        }}
        .rec-content {{
            color: #cbd5e1;
            line-height: 1.6;
        }}
        .priority-badge {{
            display: inline-block;
            padding: 0.1rem 0.5rem;
            border-radius: 4px;
            font-size: 0.7rem;
            font-weight: 600;
            margin-right: 0.5rem;
        }}
        .context-table {{
            width: 100%;
            border-collapse: collapse;
            background: #1e293b;
            border-radius: 8px;
            overflow: hidden;
            border: 1px solid #334155;
        }}
        .context-table td {{
            padding: 0.75rem 1rem;
            border-bottom: 1px solid #334155;
        }}
        .context-table tr:last-child td {{
            border-bottom: none;
        }}
        .context-key {{
            font-weight: 600;
            color: #94a3b8;
            width: 30%;
            white-space: nowrap;
        }}
        .context-value {{
            color: #cbd5e1;
            word-break: break-word;
        }}
        .empty-text {{
            color: #475569;
            font-style: italic;
        }}
        .footer {{
            margin-top: 3rem;
            padding-top: 1.5rem;
            border-top: 1px solid #1e293b;
            text-align: center;
            color: #475569;
            font-size: 0.85rem;
        }}
        .summary-text {{
            color: #cbd5e1;
            line-height: 1.8;
        }}
        @media (max-width: 640px) {{
            body {{
                padding: 1rem;
            }}
            .header h2 {{
                font-size: 1.4rem;
            }}
            .meta-grid {{
                grid-template-columns: 1fr;
            }}
            .context-key {{
                width: 40%;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>&#128269; Incident Investigation Report</h1>
            <h2>{cls._escape_html(title)}</h2>
            <div class="meta-grid">
                <div class="meta-card">
                    <div class="label">Severity</div>
                    <div class="value">
                        <span class="severity-badge">{cls._escape_html(severity.upper())}</span>
                    </div>
                </div>
                <div class="meta-card">
                    <div class="label">Confidence</div>
                    <div class="value">{confidence_pct}%</div>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: {confidence_pct}%"></div>
                    </div>
                </div>
                <div class="meta-card">
                    <div class="label">Generated</div>
                    <div class="value">{cls._escape_html(cls._format_timestamp(created_at))}</div>
                </div>
            </div>
        </div>

        {"<div class='section summary-text'>" + summary_html + "</div>" if summary else ""}

        <div class="section">
            <h3 class="section-title"><span class="icon">&#9200;</span>Timeline</h3>
            <div class="timeline">
                {timeline_html}
            </div>
        </div>

        <div class="section">
            <h3 class="section-title"><span class="icon">&#129514;</span>Root Cause Analysis</h3>
            <div class="root-cause">
                {root_cause_html}
            </div>
        </div>

        <div class="section">
            <h3 class="section-title"><span class="icon">&#128161;</span>Recommendations</h3>
            {recommendations_html}
        </div>

        <div class="section">
            <h3 class="section-title"><span class="icon">&#128196;</span>Context</h3>
            {context_html}
        </div>

        <div class="footer">
            Report generated by IncidentPilot on {generated_time}
        </div>
    </div>
</body>
</html>"""
        return html

    @classmethod
    def export(cls, result: Any, filepath: str) -> bool:
        """Export an investigation result to a self-contained HTML file.

        The generated HTML file includes all CSS inline and requires no
        external dependencies. It features a dark theme, responsive layout,
        and color-coded severity indicators.

        Args:
            result: An investigation result object. Should have attributes
                such as title, summary, severity, confidence, root_cause,
                recommendations, timeline, and context.
            filepath: The output file path for the HTML report.

        Returns:
            True if the export was successful, False otherwise.
        """
        try:
            html_content = cls._build_html(result)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html_content)
            logger.info("HTML report exported to %s", filepath)
            return True
        except (IOError, OSError) as e:
            logger.error("Failed to write HTML report to %s: %s", filepath, e)
            return False
        except Exception as e:
            logger.error("Unexpected error exporting HTML report: %s", e)
            return False
