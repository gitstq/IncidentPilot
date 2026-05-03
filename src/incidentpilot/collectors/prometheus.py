"""Prometheus metrics collector for incident investigation.

This module provides a collector that queries a Prometheus HTTP API
to retrieve system and application metrics relevant to an alerting incident.
Only Python standard library modules are used (urllib, json).
"""

import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class PrometheusCollector:
    """Collects metrics from a Prometheus server for incident context.

    Queries the Prometheus HTTP API for key system and application metrics
    such as CPU usage, memory usage, disk usage, error rate, and request rate.

    Attributes:
        url: Base URL of the Prometheus server (e.g. ``http://localhost:9090``).
        timeout: Request timeout in seconds for each HTTP call.
        _headers: Default HTTP headers sent with every request.
    """

    # Default PromQL queries keyed by a human-readable metric name.
    DEFAULT_QUERIES: Dict[str, str] = {
        "cpu_usage": (
            '100 - (avg by(instance) (rate(node_cpu_seconds_total'
            '{mode="idle"}[5m])) * 100)'
        ),
        "memory_usage": (
            '(1 - (node_memory_MemAvailable_bytes / '
            'node_memory_MemTotal_bytes)) * 100'
        ),
        "disk_usage": (
            '(1 - (node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"} / '
            'node_filesystem_size_bytes{fstype!~"tmpfs|overlay"})) * 100'
        ),
        "error_rate": (
            'sum(rate(http_requests_total{status=~"5.."}[5m])) / '
            'sum(rate(http_requests_total[5m])) * 100'
        ),
        "request_rate": 'sum(rate(http_requests_total[5m]))',
    }

    def __init__(self, config: Dict[str, Any]) -> None:
        """Initialise the Prometheus collector.

        Args:
            config: Configuration dictionary. Expected keys:

                - ``url`` (*str*): Prometheus base URL.
                - ``timeout`` (*int*, optional): HTTP timeout in seconds.
                  Defaults to 10.
                - ``queries`` (*dict*, optional): Custom PromQL queries
                  mapping metric names to query strings. When provided,
                  these replace :pyattr:`DEFAULT_QUERIES`.
                - ``headers`` (*dict*, optional): Extra HTTP headers.
        """
        self.url: str = config.get("url", "http://localhost:9090").rstrip("/")
        self.timeout: int = config.get("timeout", 10)
        self._queries: Dict[str, str] = config.get(
            "queries", self.DEFAULT_QUERIES.copy()
        )
        self._headers: Dict[str, str] = {
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        if "headers" in config:
            self._headers.update(config["headers"])

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _query_prometheus(self, query: str) -> Optional[Dict[str, Any]]:
        """Execute a single instant-query against the Prometheus API.

        Args:
            query: A PromQL expression string.

        Returns:
            The parsed JSON response dict, or ``None`` on any failure.
        """
        params: Dict[str, str] = {"query": query}
        encoded: str = urllib.parse.urlencode(params)
        url: str = f"{self.url}/api/v1/query?{encoded}"

        req = urllib.request.Request(url, headers=self._headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body: bytes = resp.read()
                data: Dict[str, Any] = json.loads(body.decode("utf-8"))
                if data.get("status") != "success":
                    logger.warning(
                        "Prometheus returned non-success status: %s",
                        data.get("error", "unknown"),
                    )
                    return None
                return data
        except urllib.error.URLError as exc:
            logger.error("Prometheus connection error for query '%s': %s", query, exc)
            return None
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            logger.error("Failed to decode Prometheus response: %s", exc)
            return None
        except Exception as exc:  # pragma: no cover - broad safety net
            logger.error("Unexpected error querying Prometheus: %s", exc)
            return None

    def _extract_metric_value(
        self, result: Optional[Dict[str, Any]]
    ) -> Optional[float]:
        """Extract the primary scalar value from a Prometheus instant-query result.

        Args:
            result: The full JSON response from ``/api/v1/query``.

        Returns:
            The numeric metric value, or ``None`` if unavailable.
        """
        if result is None:
            return None
        try:
            data_points = result.get("data", {}).get("result", [])
            if not data_points:
                return None
            # Return the value of the first result data point [timestamp, value]
            value_str: str = data_points[0]["value"][1]
            return float(value_str)
        except (IndexError, KeyError, ValueError, TypeError) as exc:
            logger.debug("Could not extract metric value: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def collect(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """Collect Prometheus metrics relevant to the given alert.

        Runs all configured PromQL queries and assembles the results into a
        single dictionary keyed by metric name.

        Args:
            alert: Alert dictionary (from an alertmanager notification or
                similar source).  The ``labels`` sub-dict is used to
                optionally scope queries to the affected instance/job.

        Returns:
            A dictionary mapping metric names to their collected values.
            On connection failure the returned dict is empty.
        """
        metrics: Dict[str, Any] = {}

        labels: Dict[str, str] = alert.get("labels", {})
        instance: Optional[str] = labels.get("instance")
        job: Optional[str] = labels.get("job")

        for metric_name, query in self._queries.items():
            # Optionally narrow the query to the affected instance/job.
            scoped_query = query
            if instance:
                scoped_query = f'{query}{{instance="{instance}"}}'
            elif job:
                scoped_query = f'{query}{{job="{job}"}}'

            result = self._query_prometheus(scoped_query)
            value = self._extract_metric_value(result)
            metrics[metric_name] = value

        logger.info(
            "Collected %d Prometheus metrics for alert=%s",
            len(metrics),
            labels.get("alertname", "unknown"),
        )
        return metrics
