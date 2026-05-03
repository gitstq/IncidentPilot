"""Core investigation engine - orchestrates the full incident investigation pipeline."""

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

from .config import ConfigManager
from .llm import LLMBackend, create_llm_backend
from .models import IncidentAlert, InvestigationResult, TimelineEvent, RootCause
from .history import HistoryManager


class InvestigationEngine:
    """Main investigation engine that orchestrates data collection, analysis, and reporting."""

    def __init__(self, config: Optional[ConfigManager] = None, llm_backend: str = "openai"):
        self.config = config or ConfigManager()
        self.llm: Optional[LLMBackend] = None
        self.llm_backend_name = llm_backend
        self.history = HistoryManager()
        self._init_llm()

    def _init_llm(self):
        """Initialize the LLM backend."""
        try:
            self.llm = create_llm_backend(self.llm_backend_name, self.config)
        except Exception as e:
            from ..utils.display import print_warning
            print_warning(f"Failed to initialize LLM backend '{self.llm_backend_name}': {e}")
            print_warning("Falling back to built-in rule-based analysis")
            self.llm = None

    def investigate(
        self,
        alert_data: Dict[str, Any],
        severity: str = "high",
        collect_only: bool = False,
        notify: bool = True,
    ) -> InvestigationResult:
        """
        Run a full incident investigation pipeline.

        Args:
            alert_data: The alert data (from file or inline)
            severity: Incident severity level
            collect_only: If True, only collect context without AI analysis
            notify: If True, send notifications

        Returns:
            InvestigationResult with all findings
        """
        from ..utils.display import print_info, print_success, print_step

        # Parse alert
        alert = self._parse_alert(alert_data, severity)
        print_info(f"Incident: {alert.title}")
        print_info(f"Severity: {alert.severity} | Category: {alert.category}")

        # Create result object
        result = InvestigationResult(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(timezone.utc).isoformat(),
            alert=alert,
            severity=severity,
            status="investigating",
        )

        # Phase 1: Context Collection
        print_step(1, 4, "Collecting incident context...")
        context = self._collect_context(alert)
        result.context = context
        print_success(f"Collected {len(context.get('sources', []))} context sources")

        # Phase 2: Timeline Construction
        print_step(2, 4, "Building incident timeline...")
        timeline = self._build_timeline(alert, context)
        result.timeline = timeline
        print_success(f"Built timeline with {len(timeline)} events")

        # Phase 3: Root Cause Analysis
        print_step(3, 4, "Analyzing root cause...")
        if collect_only:
            result.root_cause = RootCause(
                summary="Collection-only mode - AI analysis skipped",
                confidence=0.0,
                category="manual_review_required",
                details="Run without --collect-only to enable AI analysis",
            )
        else:
            root_cause = self._analyze_root_cause(alert, context, timeline)
            result.root_cause = root_cause
            print_success(f"Root cause: {root_cause.summary}")
            print_info(f"Confidence: {root_cause.confidence:.0%}")

        # Phase 4: Recommendations
        print_step(4, 4, "Generating recommendations...")
        recommendations = self._generate_recommendations(alert, result.root_cause)
        result.recommendations = recommendations
        print_success(f"Generated {len(recommendations)} recommendations")

        result.status = "completed"
        result.completed_at = datetime.now(timezone.utc).isoformat()

        # Send notifications
        if notify and result.root_cause:
            self._send_notifications(result)

        return result

    def _parse_alert(self, alert_data: Dict[str, Any], severity: str) -> IncidentAlert:
        """Parse alert data into a structured IncidentAlert."""
        return IncidentAlert(
            title=alert_data.get("title", alert_data.get("alertname", alert_data.get("text", "Unknown Alert")[:80])),
            description=alert_data.get("description", alert_data.get("text", "")),
            severity=alert_data.get("severity", severity),
            category=self._classify_category(alert_data),
            source=alert_data.get("source", alert_data.get("generatorURL", "manual")),
            labels=alert_data.get("labels", {}),
            annotations=alert_data.get("annotations", {}),
            raw=alert_data,
        )

    def _classify_category(self, alert_data: Dict[str, Any]) -> str:
        """Classify the incident category based on alert data."""
        text = (
            alert_data.get("title", "") + " " +
            alert_data.get("description", "") + " " +
            str(alert_data.get("labels", {}))
        ).lower()

        category_rules = {
            "availability": ["down", "unavailable", "timeout", "connection refused", "502", "503", "500"],
            "performance": ["slow", "latency", "high cpu", "high memory", "heap", "gc pause", "p99", "p95"],
            "error_rate": ["error rate", "5xx", "exception", "crash", "oom", "out of memory"],
            "security": ["unauthorized", "forbidden", "ssl", "certificate", "breach", "injection", "attack"],
            "data": ["data loss", "corruption", "replication lag", "disk full", "inode"],
            "network": ["dns", "packet loss", "network", "bandwidth", "firewall", "nat"],
            "deployment": ["deploy", "rollback", "release", "canary", "blue-green"],
            "dependency": ["dependency", "upstream", "downstream", "third-party", "api", "unavailable"],
        }

        for category, keywords in category_rules.items():
            for keyword in keywords:
                if keyword in text:
                    return category

        return "general"

    def _collect_context(self, alert: IncidentAlert) -> Dict[str, Any]:
        """Collect context data from various sources."""
        context = {
            "sources": [],
            "metrics": {},
            "logs": [],
            "changes": [],
            "related_incidents": [],
        }

        # Collect from configured sources
        from ..collectors.prometheus import PrometheusCollector
        from ..collectors.log_collector import LogCollector
        from ..collectors.change_collector import ChangeCollector

        collectors_config = self.config.get("collectors", {})
        collectors = [
            ("prometheus", PrometheusCollector(collectors_config.get("prometheus", {}))),
            ("logs", LogCollector(collectors_config.get("logs", {}))),
            ("changes", ChangeCollector(collectors_config.get("changes", {}))),
        ]

        for name, collector in collectors:
            try:
                data = collector.collect(alert)
                if data:
                    context["sources"].append({"name": name, "status": "success", "items": len(data) if isinstance(data, list) else 1})
                    if name == "prometheus":
                        context["metrics"] = data if isinstance(data, dict) else {"data": data}
                    elif name == "logs":
                        context["logs"] = data if isinstance(data, list) else [data]
                    elif name == "changes":
                        context["changes"] = data if isinstance(data, list) else [data]
            except Exception as e:
                context["sources"].append({"name": name, "status": "error", "error": str(e)})

        # Check related incidents from history
        related = self.history.find_related(alert.category, limit=3)
        context["related_incidents"] = related

        return context

    def _build_timeline(self, alert: IncidentAlert, context: Dict[str, Any]) -> List[TimelineEvent]:
        """Build a chronological timeline of the incident."""
        timeline = []
        now = datetime.now(timezone.utc)

        # Alert fired
        timeline.append(TimelineEvent(
            timestamp=now.isoformat(),
            event_type="alert_fired",
            description=f"Alert triggered: {alert.title}",
            source=alert.source,
            severity=alert.severity,
        ))

        # Add context events
        for source in context.get("sources", []):
            if source.get("status") == "success":
                timeline.append(TimelineEvent(
                    timestamp=now.isoformat(),
                    event_type="context_collected",
                    description=f"Context collected from {source['name']} ({source['items']} items)",
                    source="incidentpilot",
                ))

        # Add related incidents
        for related in context.get("related_incidents", []):
            timeline.append(TimelineEvent(
                timestamp=related.get("timestamp", now.isoformat()),
                event_type="related_incident",
                description=f"Similar past incident: {related.get('title', 'Unknown')}",
                source="history",
            ))

        # Add change events
        for change in context.get("changes", []):
            timeline.append(TimelineEvent(
                timestamp=change.get("timestamp", now.isoformat()),
                event_type="change_detected",
                description=change.get("description", "Unknown change"),
                source=change.get("source", "unknown"),
            ))

        return timeline

    def _analyze_root_cause(
        self, alert: IncidentAlert, context: Dict, timeline: List[TimelineEvent]
    ) -> RootCause:
        """Use LLM or rule-based analysis to determine root cause."""
        if self.llm:
            try:
                return self.llm.analyze_incident(alert, context, timeline)
            except Exception as e:
                from ..utils.display import print_warning
                print_warning(f"LLM analysis failed: {e}, falling back to rule-based analysis")

        return self._rule_based_analysis(alert, context)

    def _rule_based_analysis(self, alert: IncidentAlert, context: Dict) -> RootCause:
        """Rule-based root cause analysis fallback."""
        category = alert.category
        text = (alert.title + " " + alert.description).lower()

        rules = {
            "availability": {
                "summary": "Service availability issue detected",
                "confidence": 0.7,
                "details": "The service appears to be unavailable. Common causes include: "
                          "process crash, network partition, resource exhaustion, or dependency failure.",
                "category": "infrastructure",
            },
            "performance": {
                "summary": "Performance degradation detected",
                "confidence": 0.65,
                "details": "Performance metrics indicate degradation. Possible causes: "
                          "increased load, memory leak, inefficient queries, GC pressure, or resource contention.",
                "category": "performance",
            },
            "error_rate": {
                "summary": "Elevated error rate detected",
                "confidence": 0.7,
                "details": "Error rate has exceeded threshold. This may indicate: "
                          "application bugs, dependency failures, configuration errors, or resource limits.",
                "category": "application",
            },
            "security": {
                "summary": "Security-related alert triggered",
                "confidence": 0.6,
                "details": "A security-related issue has been detected. Possible causes: "
                          "certificate expiration, authentication failures, or unauthorized access attempts.",
                "category": "security",
            },
            "data": {
                "summary": "Data integrity or storage issue detected",
                "confidence": 0.65,
                "details": "Data-related issue detected. Possible causes: "
                          "disk space exhaustion, replication lag, data corruption, or backup failures.",
                "category": "data",
            },
            "network": {
                "summary": "Network connectivity issue detected",
                "confidence": 0.6,
                "details": "Network-related issue detected. Possible causes: "
                          "DNS resolution failure, firewall rule changes, network partition, or bandwidth saturation.",
                "category": "network",
            },
            "deployment": {
                "summary": "Deployment-related issue detected",
                "confidence": 0.75,
                "details": "Issue appears to be deployment-related. Possible causes: "
                          "bad release, configuration mismatch, missing dependencies, or incomplete rollout.",
                "category": "deployment",
            },
            "dependency": {
                "summary": "Dependency or upstream service issue detected",
                "confidence": 0.65,
                "details": "A dependency or upstream service appears to be affected. "
                          "Check the health and status of all dependent services.",
                "category": "dependency",
            },
        }

        analysis = rules.get(category, {
            "summary": f"Incident in category '{category}' requires investigation",
            "confidence": 0.5,
            "details": "The alert has been classified but requires further manual investigation "
                      "to determine the precise root cause.",
            "category": category,
        })

        # Adjust confidence based on context
        if context.get("changes"):
            analysis["confidence"] = min(analysis["confidence"] + 0.15, 0.95)
            analysis["details"] += "\n\n⚠️ Recent changes detected - these may be related to the incident."

        if context.get("related_incidents"):
            analysis["confidence"] = min(analysis["confidence"] + 0.1, 0.95)
            analysis["details"] += f"\n\n📋 {len(context['related_incidents'])} similar past incidents found in history."

        return RootCause(**analysis)

    def _generate_recommendations(self, alert: IncidentAlert, root_cause: RootCause) -> List[Dict[str, str]]:
        """Generate actionable recommendations based on the analysis."""
        recommendations = []

        # Category-specific recommendations
        cat_recs = {
            "availability": [
                {"action": "Check service health", "detail": "Verify the service process is running and listening on the expected port"},
                {"action": "Review resource usage", "detail": "Check CPU, memory, disk, and network utilization on affected hosts"},
                {"action": "Test dependency connectivity", "detail": "Verify connectivity to all upstream and downstream services"},
            ],
            "performance": [
                {"action": "Profile the application", "detail": "Use profiling tools to identify performance bottlenecks"},
                {"action": "Check recent load changes", "detail": "Compare current traffic patterns with historical baselines"},
                {"action": "Review slow queries", "detail": "Identify and optimize slow database queries or API calls"},
            ],
            "error_rate": [
                {"action": "Review recent deployments", "detail": "Check if a recent deployment introduced regressions"},
                {"action": "Analyze error patterns", "detail": "Group errors by type and identify the most frequent ones"},
                {"action": "Check dependency health", "detail": "Verify all external dependencies are functioning normally"},
            ],
            "security": [
                {"action": "Review access logs", "detail": "Check for unusual access patterns or authentication failures"},
                {"action": "Verify certificates", "detail": "Ensure all SSL/TLS certificates are valid and not expired"},
                {"action": "Audit firewall rules", "detail": "Review recent firewall or security group changes"},
            ],
            "data": [
                {"action": "Check disk usage", "detail": "Verify available disk space and inode usage"},
                {"action": "Verify replication status", "detail": "Check replication lag and data consistency across replicas"},
                {"action": "Review backup integrity", "detail": "Verify recent backups completed successfully"},
            ],
            "network": [
                {"action": "Test DNS resolution", "detail": "Verify DNS records are correct and resolving properly"},
                {"action": "Check network paths", "detail": "Trace network routes to identify connectivity issues"},
                {"action": "Review firewall rules", "detail": "Check for recent firewall or security group changes"},
            ],
            "deployment": [
                {"action": "Consider rollback", "detail": "If a recent deployment is suspected, consider rolling back to the previous version"},
                {"action": "Review deployment logs", "detail": "Check deployment logs for errors or warnings"},
                {"action": "Verify configuration", "detail": "Ensure all configuration values are correct for the new version"},
            ],
            "dependency": [
                {"action": "Check upstream status", "detail": "Verify the health and status of upstream services"},
                {"action": "Review SLA compliance", "detail": "Check if the dependency is meeting its SLA commitments"},
                {"action": "Test fallback behavior", "detail": "Verify that circuit breakers and fallbacks are working correctly"},
            ],
        }

        recommendations.extend(cat_recs.get(alert.category, [
            {"action": "Gather more context", "detail": "Collect additional logs, metrics, and traces for analysis"},
            {"action": "Escalate if needed", "detail": "If the issue persists, escalate to the appropriate team"},
        ]))

        # Add generic recommendations
        recommendations.extend([
            {"action": "Document findings", "detail": "Record all findings and actions taken during the investigation"},
            {"action": "Update runbook", "detail": "If this is a new type of incident, update the runbook with resolution steps"},
            {"action": "Schedule post-mortem", "detail": "Schedule a post-incident review to prevent recurrence"},
        ])

        return recommendations

    def _send_notifications(self, result: InvestigationResult):
        """Send notifications about the investigation results."""
        try:
            from ..notifiers.dispatcher import NotificationDispatcher
            dispatcher = NotificationDispatcher(self.config)
            dispatcher.send_investigation_result(result)
        except Exception as e:
            from ..utils.display import print_warning
            print_warning(f"Failed to send notifications: {e}")

    def save_to_history(self, result: InvestigationResult):
        """Save investigation result to history."""
        self.history.save(result)
