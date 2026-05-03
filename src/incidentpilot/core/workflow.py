"""Workflow engine for IncidentPilot.

Parses simple YAML-like workflow definition files and provides
preview and execution capabilities.  The parser uses only basic
string manipulation -- no external YAML library is required.
"""

import os
from typing import Any, Dict, List, Optional


class WorkflowEngine:
    """Parse and execute simple investigation workflows.

    A workflow file is a plain-text file with a lightweight format
    that can be parsed without a full YAML parser.  See
    :func:`parse_workflow_file` for the supported syntax.

    Args:
        work_dir: Optional working directory for resolving relative
            workflow file paths.
    """

    def __init__(self, work_dir: Optional[str] = None) -> None:
        self._work_dir: str = work_dir or os.getcwd()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def preview(self, workflow_file: str) -> List[Dict[str, Any]]:
        """Parse a workflow file and return the list of steps.

        This is a dry-run – no steps are executed.

        Args:
            workflow_file: Path to the workflow definition file.

        Returns:
            A list of step dictionaries.  Each dict contains at least
            ``name`` and ``type`` keys, plus any additional parameters
            defined in the workflow file.

        Raises:
            FileNotFoundError: If the workflow file does not exist.
            ValueError: If the workflow file cannot be parsed.
        """
        filepath = self._resolve_path(workflow_file)
        return parse_workflow_file(filepath)

    def run(self, workflow_file: str) -> List[Dict[str, Any]]:
        """Parse and execute a workflow file.

        Each step is "executed" by recording its status.  In the
        current implementation the engine simulates execution and
        returns a result dict for every step.  Real integrations
        (Prometheus, Slack, etc.) can be plugged in later.

        Args:
            workflow_file: Path to the workflow definition file.

        Returns:
            A list of result dictionaries, one per step, each containing
            ``name``, ``type``, ``status`` (``"completed"`` or
            ``"failed"``), and a ``message``.
        """
        steps = self.preview(workflow_file)
        results: List[Dict[str, Any]] = []

        for idx, step in enumerate(steps, start=1):
            step_name = step.get("name", f"step_{idx}")
            step_type = step.get("type", "unknown")

            try:
                # Simulate execution based on step type
                message = self._execute_step(step, idx, len(steps))
                results.append(
                    {
                        "name": step_name,
                        "type": step_type,
                        "status": "completed",
                        "message": message,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "name": step_name,
                        "type": step_type,
                        "status": "failed",
                        "message": str(exc),
                    }
                )

        return results

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_path(self, workflow_file: str) -> str:
        """Resolve *workflow_file* against the working directory.

        Args:
            workflow_file: Absolute or relative path.

        Returns:
            An absolute path.
        """
        if os.path.isabs(workflow_file):
            return workflow_file
        return os.path.join(self._work_dir, workflow_file)

    @staticmethod
    def _execute_step(
        step: Dict[str, Any], index: int, total: int
    ) -> str:
        """Simulate the execution of a single workflow step.

        Args:
            step: The step dictionary.
            index: 1-based step index.
            total: Total number of steps.

        Returns:
            A human-readable message describing the simulated action.
        """
        step_type = step.get("type", "unknown")
        step_name = step.get("name", f"step_{index}")

        messages: Dict[str, str] = {
            "collect": (
                f"Collected metrics from "
                f"{step.get('source', 'default source')}"
            ),
            "analyze": (
                f"Analyzed data using "
                f"{step.get('llm', 'default model')}"
            ),
            "notify": (
                f"Sent notification via "
                f"{step.get('channel', 'default channel')}"
            ),
            "remediate": f"Applied remediation: {step.get('action', 'default')}",
            "report": f"Generated report: {step.get('format', 'text')}",
        }

        msg = messages.get(
            step_type,
            f"Executed step '{step_name}' (type={step_type})",
        )
        return f"[{index}/{total}] {msg}"


def parse_workflow_file(filepath: str) -> List[Dict[str, Any]]:
    """Parse a simple YAML-like workflow definition file.

    The file format is intentionally minimal::

        # incident-workflow.txt
        steps:
          - name: collect_metrics
            type: collect
            source: prometheus
          - name: analyze
            type: analyze
            llm: openai
          - name: notify
            type: notify
            channel: slack

    Only the ``steps:`` top-level key is recognised.  Each step is a
    dash-delimited (``-``) block of ``key: value`` pairs.  Blank lines
    and lines starting with ``#`` are ignored.

    Args:
        filepath: Absolute path to the workflow file.

    Returns:
        A list of step dictionaries.

    Raises:
        FileNotFoundError: If *filepath* does not point to an existing file.
        ValueError: If the file cannot be parsed or contains no steps.
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"Workflow file not found: {filepath}")

    try:
        with open(filepath, "r", encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError as exc:
        raise ValueError(f"Cannot read workflow file: {exc}") from exc

    # State machine
    in_steps = False
    steps: List[Dict[str, Any]] = []
    current_step: Optional[Dict[str, Any]] = None

    for raw_line in lines:
        line = raw_line.rstrip()

        # Skip blanks and comments
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Detect "steps:" header
        if stripped == "steps:":
            in_steps = True
            continue

        if not in_steps:
            continue

        # New step item (starts with "- ")
        if stripped.startswith("- "):
            # Flush previous step
            if current_step is not None:
                steps.append(current_step)

            # Parse the inline key: value after the dash
            remainder = stripped[2:].strip()
            current_step: Dict[str, Any] = {}
            if ":" in remainder:
                key, _, value = remainder.partition(":")
                current_step[key.strip()] = value.strip()
            continue

        # Continuation line (key: value)
        if current_step is not None and ":" in stripped:
            key, _, value = stripped.partition(":")
            current_step[key.strip()] = value.strip()

    # Flush the last step
    if current_step is not None:
        steps.append(current_step)

    if not steps:
        raise ValueError("No steps found in workflow file")

    return steps
