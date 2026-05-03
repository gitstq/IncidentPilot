"""Built-in alert templates for IncidentPilot.

Provides a catalogue of common incident templates that users can
reference by name when creating investigations.
"""

from typing import Any, Dict, List, Optional


# ------------------------------------------------------------------
# Template definitions
# ------------------------------------------------------------------

_TEMPLATES: List[Dict[str, Any]] = [
    {
        "name": "high_cpu",
        "description": "CPU usage exceeds acceptable threshold on one or more hosts.",
        "category": "resource",
        "severity": "warning",
        "suggested_actions": [
            "Identify top CPU-consuming processes",
            "Check for runaway worker threads or infinite loops",
            "Review recent deployments for regressions",
            "Consider horizontal scaling if usage is organic",
        ],
    },
    {
        "name": "high_memory",
        "description": "Memory utilization approaches or exceeds the defined limit.",
        "category": "resource",
        "severity": "warning",
        "suggested_actions": [
            "Inspect memory usage per process / container",
            "Look for memory leaks in application logs",
            "Check garbage collection metrics",
            "Review heap dump if available",
        ],
    },
    {
        "name": "pod_crash",
        "description": "One or more Kubernetes pods are in a CrashLoopBackOff state.",
        "category": "infrastructure",
        "severity": "high",
        "suggested_actions": [
            "Retrieve pod logs for the crashing container",
            "Check recent image or configuration changes",
            "Verify resource requests/limits are sufficient",
            "Inspect liveness/readiness probe definitions",
        ],
    },
    {
        "name": "error_rate",
        "description": "HTTP 5xx error rate has surpassed the alerting threshold.",
        "category": "application",
        "severity": "high",
        "suggested_actions": [
            "Pinpoint the affected endpoints from access logs",
            "Check for upstream dependency failures",
            "Review recent code deployments",
            "Inspect database connection pool health",
        ],
    },
    {
        "name": "disk_full",
        "description": "Disk usage on a node or persistent volume has reached critical capacity.",
        "category": "resource",
        "severity": "critical",
        "suggested_actions": [
            "Identify the largest files and directories",
            "Clean up old logs, temp files, or cached data",
            "Check for runaway log verbosity",
            "Evaluate volume expansion if growth is expected",
        ],
    },
    {
        "name": "network_issue",
        "description": "Network connectivity problems detected between services or external endpoints.",
        "category": "infrastructure",
        "severity": "high",
        "suggested_actions": [
            "Verify DNS resolution for affected hosts",
            "Check firewall rules and security groups",
            "Inspect service-mesh sidecar logs",
            "Run connectivity tests (ping, curl, traceroute)",
        ],
    },
    {
        "name": "deployment_failure",
        "description": "A deployment rollout has failed or is stuck in a progressive delivery pipeline.",
        "category": "deployment",
        "severity": "high",
        "suggested_actions": [
            "Review deployment manifest and container image",
            "Check CI/CD pipeline logs for build errors",
            "Verify readiness probe success before rollout",
            "Consider rolling back to the previous stable version",
        ],
    },
    {
        "name": "ssl_expiry",
        "description": "An SSL/TLS certificate is nearing expiration or has already expired.",
        "category": "security",
        "severity": "critical",
        "suggested_actions": [
            "Confirm the exact expiration date of the certificate",
            "Trigger certificate renewal via cert-manager or ACME client",
            "Verify DNS and validation challenges are passing",
            "Update load balancer / ingress with the renewed certificate",
        ],
    },
]


class TemplateManager:
    """Manage built-in alert templates.

    Usage::

        tm = TemplateManager()
        templates = tm.list_templates()
        tmpl = tm.get_template("high_cpu")
    """

    def __init__(self) -> None:
        # Build a name -> template lookup for O(1) access
        self._index: Dict[str, Dict[str, Any]] = {
            t["name"]: t for t in _TEMPLATES
        }

    def list_templates(self) -> List[Dict[str, Any]]:
        """Return all built-in templates.

        Returns:
            A list of template dictionaries.  Each dict contains
            ``name``, ``description``, ``category``, ``severity``,
            and ``suggested_actions``.
        """
        return list(_TEMPLATES)

    def get_template(self, name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single template by name.

        Args:
            name: The template name (case-sensitive).

        Returns:
            The matching template dictionary, or ``None`` if no
            template with the given name exists.
        """
        return self._index.get(name)

    def search(
        self,
        category: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search templates by category and/or severity.

        Args:
            category: If provided, only templates whose ``category``
                matches (case-insensitive) are returned.
            severity: If provided, only templates whose ``severity``
                matches (case-insensitive) are returned.

        Returns:
            A list of matching template dictionaries.
        """
        results = _TEMPLATES

        if category is not None:
            cat_lower = category.lower()
            results = [
                t for t in results if t.get("category", "").lower() == cat_lower
            ]

        if severity is not None:
            sev_lower = severity.lower()
            results = [
                t for t in results if t.get("severity", "").lower() == sev_lower
            ]

        return list(results)
