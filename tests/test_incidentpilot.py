"""Tests for IncidentPilot core modules."""

import json
import sys
import os
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from incidentpilot.core.models import IncidentAlert, TimelineEvent, RootCause, InvestigationResult
from incidentpilot.core.config import ConfigManager
from incidentpilot.core.engine import InvestigationEngine
from incidentpilot.core.history import HistoryManager
from incidentpilot.core.stats import StatsAnalyzer
from incidentpilot.core.templates import TemplateManager
from incidentpilot.core.workflow import WorkflowEngine, parse_workflow_file
from incidentpilot.collectors.prometheus import PrometheusCollector
from incidentpilot.collectors.log_collector import LogCollector
from incidentpilot.collectors.change_collector import ChangeCollector


def test_models():
    """Test data models."""
    print("  Testing models...", end=" ")

    alert = IncidentAlert(
        title="Test Alert",
        description="Test description",
        severity="high",
        category="performance",
        labels={"instance": "web-01"},
    )
    assert alert.title == "Test Alert"
    assert alert.to_dict()["severity"] == "high"

    event = TimelineEvent(
        timestamp="2026-05-03T00:00:00Z",
        event_type="alert_fired",
        description="Alert triggered",
    )
    assert event.event_type == "alert_fired"

    root_cause = RootCause(
        summary="Test root cause",
        confidence=0.85,
        category="performance",
        details="Detailed analysis",
    )
    assert root_cause.confidence == 0.85

    result = InvestigationResult(
        id="test123",
        timestamp="2026-05-03T00:00:00Z",
        alert=alert,
        root_cause=root_cause,
    )
    d = result.to_dict()
    assert d["id"] == "test123"
    assert d["root_cause"]["confidence"] == 0.85

    print("✅ PASS")


def test_config():
    """Test configuration management."""
    print("  Testing config...", end=" ")

    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, "config.json")
        cm = ConfigManager(config_path)
        cm.init_default()

        assert os.path.exists(config_path)
        data = cm.load()
        assert "llm" in data
        assert "collectors" in data

        cm.set("llm.default_backend", "ollama")
        assert cm.get("llm.default_backend") == "ollama"

        errors = cm.validate()
        assert isinstance(errors, list)

    print("✅ PASS")


def test_engine():
    """Test investigation engine."""
    print("  Testing engine...", end=" ")

    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, "config.json")
        cm = ConfigManager(config_path)
        cm.init_default()

        engine = InvestigationEngine(config=cm, llm_backend="openai")

        # Test with inline alert
        result = engine.investigate(
            alert_data={"text": "High CPU usage on web-01 server", "severity": "high"},
            severity="high",
            collect_only=True,
            notify=False,
        )

        assert result.status == "completed"
        assert result.alert is not None
        assert result.alert.category in ("performance", "general")
        assert len(result.timeline) > 0
        assert len(result.recommendations) > 0

    print("✅ PASS")


def test_history():
    """Test history management."""
    print("  Testing history...", end=" ")

    with tempfile.TemporaryDirectory() as tmpdir:
        hm = HistoryManager(history_dir=tmpdir)

        # Test empty history
        records = hm.list_records(limit=10)
        assert records == []

        # Test save and list
        alert = IncidentAlert(title="Test", severity="high", category="performance")
        result = InvestigationResult(id="abc123", timestamp="2026-05-03T00:00:00Z", alert=alert)
        hm.save(result.to_dict())

        records = hm.list_records(limit=10)
        assert len(records) == 1
        assert records[0]["id"] == "abc123"

        # Test find_related
        related = hm.find_related("performance", limit=5)
        assert len(related) == 1

    print("✅ PASS")


def test_stats():
    """Test statistics analyzer."""
    print("  Testing stats...", end=" ")

    records = [
        {"id": "1", "timestamp": "2026-05-03T00:00:00Z", "severity": "high", "category": "performance", "status": "completed", "saved_at": "2026-05-03T00:00:00Z"},
        {"id": "2", "timestamp": "2026-05-02T00:00:00Z", "severity": "critical", "category": "availability", "status": "completed", "saved_at": "2026-05-02T00:00:00Z"},
        {"id": "3", "timestamp": "2026-05-01T00:00:00Z", "severity": "medium", "category": "performance", "status": "completed", "saved_at": "2026-05-01T00:00:00Z"},
    ]

    analyzer = StatsAnalyzer(records)
    stats = analyzer.analyze(days=30)

    assert stats["total"] == 3
    assert stats["by_severity"]["high"] == 1
    assert stats["top_category"] == "performance"

    print("✅ PASS")


def test_templates():
    """Test template management."""
    print("  Testing templates...", end=" ")

    tm = TemplateManager()
    templates = tm.list_templates()

    assert len(templates) >= 8

    template = tm.get_template("high_cpu")
    assert template is not None
    assert template["name"] == "high_cpu"
    assert "suggested_actions" in template

    print("✅ PASS")


def test_workflow():
    """Test workflow engine."""
    print("  Testing workflow...", end=" ")

    with tempfile.TemporaryDirectory() as tmpdir:
        wf_path = os.path.join(tmpdir, "workflow.txt")
        with open(wf_path, "w") as f:
            f.write("""# Test workflow
steps:
  - name: collect_metrics
    type: collect
    source: prometheus
  - name: analyze_root_cause
    type: analyze
    llm: openai
  - name: send_notification
    type: notify
    channel: slack
""")

        engine = WorkflowEngine()
        steps = engine.preview(wf_path)
        assert len(steps) == 3
        assert steps[0]["name"] == "collect_metrics"
        assert steps[1]["type"] == "analyze"

    print("✅ PASS")


def test_collectors():
    """Test data collectors."""
    print("  Testing collectors...", end=" ")

    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, "config.json")
        cm = ConfigManager(config_path)
        cm.init_default()

        alert = IncidentAlert(title="Test Alert", severity="high", labels={"instance": "web-01"})

        # Prometheus collector (will fail gracefully since no Prometheus running)
        pc = PrometheusCollector(cm.get("collectors.prometheus", {}))
        result = pc.collect(alert.to_dict())
        assert isinstance(result, dict)

        # Log collector
        lc = LogCollector(cm.get("collectors.logs", {}))
        result = lc.collect(alert.to_dict())
        assert isinstance(result, list)

        # Change collector
        cc = ChangeCollector(cm.get("collectors.changes", {}))
        result = cc.collect(alert.to_dict())
        assert isinstance(result, list)

    print("✅ PASS")


def test_category_classification():
    """Test incident category classification."""
    print("  Testing category classification...", end=" ")

    engine = InvestigationEngine.__new__(InvestigationEngine)

    test_cases = [
        ({"title": "Service is down", "text": "Connection refused"}, "availability"),
        ({"title": "High CPU usage", "text": "CPU at 95%"}, "performance"),
        ({"title": "Error rate spike", "text": "5xx errors increasing"}, "error_rate"),
        ({"title": "SSL certificate expired", "text": "Certificate expired"}, "security"),
        ({"title": "Disk full", "text": "No space left on device"}, "data"),
        ({"title": "DNS resolution failed", "text": "Cannot resolve hostname"}, "network"),
        ({"title": "Deployment failed", "text": "Rollback triggered"}, "deployment"),
        ({"title": "Third-party API failure", "text": "Dependency service error"}, "dependency"),
    ]

    for alert_data, expected_category in test_cases:
        category = engine._classify_category(alert_data)
        assert category == expected_category, f"Expected {expected_category}, got {category} for {alert_data}"

    print("✅ PASS")


def run_all_tests():
    """Run all tests."""
    print("\n🧪 Running IncidentPilot Tests\n")
    print("=" * 50)

    tests = [
        test_models,
        test_config,
        test_engine,
        test_history,
        test_stats,
        test_templates,
        test_workflow,
        test_collectors,
        test_category_classification,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"❌ FAIL: {e}")
            failed += 1

    print("=" * 50)
    print(f"\n📊 Results: {passed} passed, {failed} failed, {passed + failed} total")

    if failed > 0:
        sys.exit(1)
    else:
        print("\n✅ All tests passed!")


if __name__ == "__main__":
    run_all_tests()
