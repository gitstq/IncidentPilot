#!/usr/bin/env python3
"""
IncidentPilot - Lightweight AI-Powered Incident Investigation Engine CLI

A zero-dependency CLI tool for automated incident investigation,
root cause analysis, and reporting with multi-LLM backend support.
"""

import sys
import os
import argparse
import json
import time
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent / "src"))

from incidentpilot import __version__
from incidentpilot.core.engine import InvestigationEngine
from incidentpilot.core.config import ConfigManager
from incidentpilot.utils.display import (
    print_banner,
    print_success,
    print_error,
    print_warning,
    print_info,
    print_table,
    Colors,
)
from incidentpilot.utils.helpers import setup_logging


def create_parser():
    """Create the argument parser for IncidentPilot CLI."""
    parser = argparse.ArgumentParser(
        prog="incidentpilot",
        description="🚨 IncidentPilot - Lightweight AI-Powered Incident Investigation Engine",
        epilog="Example: incidentpilot investigate --alert-file alert.json --llm openai",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("-v", "--version", action="version", version=f"IncidentPilot v{__version__}")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # investigate command
    inv_parser = subparsers.add_parser(
        "investigate", help="🔍 Start an incident investigation", aliases=["inv"]
    )
    inv_parser.add_argument(
        "-a", "--alert-file", type=str, help="Path to alert JSON file"
    )
    inv_parser.add_argument(
        "-t", "--alert-text", type=str, help="Alert text (inline)"
    )
    inv_parser.add_argument(
        "-s", "--severity", type=str, choices=["critical", "high", "medium", "low"],
        default="high", help="Incident severity level"
    )
    inv_parser.add_argument(
        "-l", "--llm", type=str, default="openai",
        choices=["openai", "anthropic", "ollama", "deepseek", "qwen"],
        help="LLM backend to use"
    )
    inv_parser.add_argument(
        "-o", "--output", type=str, default="report",
        choices=["markdown", "json", "html", "all"],
        help="Output format for the report"
    )
    inv_parser.add_argument(
        "-d", "--output-dir", type=str, default="./incident-reports",
        help="Output directory for reports"
    )
    inv_parser.add_argument(
        "--no-notify", action="store_true", help="Skip notification dispatch"
    )
    inv_parser.add_argument(
        "--collect-only", action="store_true",
        help="Only collect context data, skip AI analysis"
    )
    inv_parser.add_argument(
        "--config", type=str, default=None,
        help="Path to custom config file"
    )

    # config command
    cfg_parser = subparsers.add_parser(
        "config", help="⚙️ Manage configuration"
    )
    cfg_parser.add_argument("action", choices=["init", "show", "validate", "set"])
    cfg_parser.add_argument("--key", type=str, help="Config key to set")
    cfg_parser.add_argument("--value", type=str, help="Config value to set")

    # history command
    hist_parser = subparsers.add_parser(
        "history", help="📊 View investigation history", aliases=["hist"]
    )
    hist_parser.add_argument("-n", "--limit", type=int, default=10, help="Number of records")
    hist_parser.add_argument("--severity", type=str, help="Filter by severity")
    hist_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # stats command
    stats_parser = subparsers.add_parser(
        "stats", help="📈 Incident statistics and patterns"
    )
    stats_parser.add_argument("--days", type=int, default=30, help="Time range in days")
    stats_parser.add_argument("--format", type=str, default="table", choices=["table", "json"])

    # workflow command
    wf_parser = subparsers.add_parser(
        "workflow", help="🔄 Run a YAML-driven investigation workflow"
    )
    wf_parser.add_argument("workflow_file", type=str, help="Path to workflow YAML file")
    wf_parser.add_argument("--dry-run", action="store_true", help="Preview without execution")

    # notify command
    notify_parser = subparsers.add_parser(
        "notify", help="🔔 Send a notification"
    )
    notify_parser.add_argument("-c", "--channel", type=str, required=True,
                               choices=["slack", "feishu", "dingtalk", "webhook", "email"])
    notify_parser.add_argument("-m", "--message", type=str, required=True, help="Message content")
    notify_parser.add_argument("-t", "--title", type=str, default="IncidentPilot Alert")
    notify_parser.add_argument("--severity", type=str, default="high")

    # template command
    tpl_parser = subparsers.add_parser(
        "template", help="📋 Manage alert templates"
    )
    tpl_parser.add_argument("action", choices=["list", "show", "create"])
    tpl_parser.add_argument("--name", type=str, help="Template name")

    return parser


def cmd_investigate(args):
    """Execute the investigate command."""
    print_banner()

    # Load configuration
    config = ConfigManager(args.config)

    # Validate alert input
    if not args.alert_file and not args.alert_text:
        print_error("Please provide either --alert-file or --alert-text")
        sys.exit(1)

    alert_data = None
    if args.alert_file:
        alert_path = Path(args.alert_file)
        if not alert_path.exists():
            print_error(f"Alert file not found: {args.alert_file}")
            sys.exit(1)
        try:
            with open(alert_path, "r", encoding="utf-8") as f:
                alert_data = json.load(f)
        except json.JSONDecodeError as e:
            print_error(f"Invalid JSON in alert file: {e}")
            sys.exit(1)
    else:
        alert_data = {"text": args.alert_text, "severity": args.severity}

    # Initialize engine
    print_info(f"Initializing investigation engine (LLM: {args.llm})...")
    engine = InvestigationEngine(config=config, llm_backend=args.llm)

    # Run investigation
    start_time = time.time()
    try:
        result = engine.investigate(
            alert_data=alert_data,
            severity=args.severity,
            collect_only=args.collect_only,
            notify=not args.no_notify,
        )
    except KeyboardInterrupt:
        print_warning("\nInvestigation interrupted by user")
        sys.exit(130)
    except Exception as e:
        print_error(f"Investigation failed: {e}")
        sys.exit(1)

    elapsed = time.time() - start_time
    print_success(f"\nInvestigation completed in {elapsed:.1f}s")

    # Export report
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")

    from incidentpilot.exporters.markdown import MarkdownExporter
    from incidentpilot.exporters.json_exporter import JsonExporter
    from incidentpilot.exporters.html_exporter import HtmlExporter

    if args.output in ("markdown", "all"):
        md_path = output_dir / f"incident_{timestamp}.md"
        MarkdownExporter.export(result, md_path)
        print_success(f"Markdown report: {md_path}")

    if args.output in ("json", "all"):
        json_path = output_dir / f"incident_{timestamp}.json"
        JsonExporter.export(result, json_path)
        print_success(f"JSON report: {json_path}")

    if args.output in ("html", "all"):
        html_path = output_dir / f"incident_{timestamp}.html"
        HtmlExporter.export(result, html_path)
        print_success(f"HTML report: {html_path}")

    # Save to history
    engine.save_to_history(result)

    return result


def cmd_config(args):
    """Execute the config command."""
    config = ConfigManager()

    if args.action == "init":
        config.init_default()
        print_success("Configuration file created: ~/.incidentpilot/config.yaml")
    elif args.action == "show":
        config_data = config.load()
        print(json.dumps(config_data, indent=2, ensure_ascii=False))
    elif args.action == "validate":
        errors = config.validate()
        if errors:
            print_error(f"Configuration errors: {', '.join(errors)}")
        else:
            print_success("Configuration is valid")
    elif args.action == "set":
        if not args.key or not args.value:
            print_error("Both --key and --value are required for 'set' action")
            sys.exit(1)
        config.set(args.key, args.value)
        print_success(f"Set {args.key} = {args.value}")


def cmd_history(args):
    """Execute the history command."""
    from incidentpilot.core.history import HistoryManager

    hm = HistoryManager()
    records = hm.list_records(limit=args.limit, severity=args.severity)

    if not records:
        print_info("No investigation records found")
        return

    if args.json:
        print(json.dumps(records, indent=2, ensure_ascii=False))
        return

    rows = []
    for r in records:
        rows.append([
            r.get("id", "-")[:8],
            r.get("timestamp", "-"),
            r.get("severity", "-"),
            r.get("title", "-")[:40],
            r.get("status", "-"),
        ])

    print_table(
        ["ID", "Time", "Severity", "Title", "Status"],
        rows,
    )


def cmd_stats(args):
    """Execute the stats command."""
    from incidentpilot.core.history import HistoryManager
    from incidentpilot.core.stats import StatsAnalyzer

    hm = HistoryManager()
    records = hm.list_records(limit=1000)
    analyzer = StatsAnalyzer(records)

    stats = analyzer.analyze(days=args.days)

    if args.format == "json":
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        return

    print_banner()
    print_info(f"Incident Statistics (Last {args.days} days)")
    print()

    print(f"  📊 Total Incidents: {stats.get('total', 0)}")
    print(f"  🔴 Critical: {stats.get('by_severity', {}).get('critical', 0)}")
    print(f"  🟠 High: {stats.get('by_severity', {}).get('high', 0)}")
    print(f"  🟡 Medium: {stats.get('by_severity', {}).get('medium', 0)}")
    print(f"  🟢 Low: {stats.get('by_severity', {}).get('low', 0)}")
    print(f"  ⏱️  Avg Resolution Time: {stats.get('avg_resolution_time', 'N/A')}")
    print(f"  🏷️  Top Category: {stats.get('top_category', 'N/A')}")

    if stats.get("patterns"):
        print("\n  🔮 Detected Patterns:")
        for pattern in stats["patterns"]:
            print(f"    • {pattern}")


def cmd_workflow(args):
    """Execute the workflow command."""
    from incidentpilot.core.workflow import WorkflowEngine

    print_banner()
    engine = WorkflowEngine()

    if args.dry_run:
        print_info("Dry run mode - previewing workflow...")
        steps = engine.preview(args.workflow_file)
        for i, step in enumerate(steps, 1):
            print(f"  {i}. {step.get('name', 'Unknown')}: {step.get('description', '')}")
        return

    print_info(f"Running workflow: {args.workflow_file}")
    results = engine.run(args.workflow_file)
    print_success(f"Workflow completed: {len(results)} steps executed")


def cmd_notify(args):
    """Execute the notify command."""
    from incidentpilot.notifiers.dispatcher import NotificationDispatcher

    dispatcher = NotificationDispatcher()
    success = dispatcher.send(
        channel=args.channel,
        title=args.title,
        message=args.message,
        severity=args.severity,
    )
    if success:
        print_success(f"Notification sent via {args.channel}")
    else:
        print_error(f"Failed to send notification via {args.channel}")
        sys.exit(1)


def cmd_template(args):
    """Execute the template command."""
    from incidentpilot.core.templates import TemplateManager

    tm = TemplateManager()

    if args.action == "list":
        templates = tm.list_templates()
        if not templates:
            print_info("No templates found")
            return
        rows = [[t["name"], t["description"], t.get("category", "-")] for t in templates]
        print_table(["Name", "Description", "Category"], rows)
    elif args.action == "show":
        if not args.name:
            print_error("--name is required for 'show' action")
            sys.exit(1)
        template = tm.get_template(args.name)
        if template:
            print(json.dumps(template, indent=2, ensure_ascii=False))
        else:
            print_error(f"Template not found: {args.name}")
    elif args.action == "create":
        print_info("Interactive template creator")
        print_info("This feature creates a new alert template from user input")
        print_warning("Use --name to specify template name")


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Setup logging
    setup_logging()

    # Route to command handler
    handlers = {
        "investigate": cmd_investigate,
        "inv": cmd_investigate,
        "config": cmd_config,
        "history": cmd_history,
        "hist": cmd_history,
        "stats": cmd_stats,
        "workflow": cmd_workflow,
        "notify": cmd_notify,
        "template": cmd_template,
    }

    handler = handlers.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
