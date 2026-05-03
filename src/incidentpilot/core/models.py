"""Data models for incident investigation."""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any


@dataclass
class IncidentAlert:
    """Represents an incident alert."""
    title: str = ""
    description: str = ""
    severity: str = "high"
    category: str = "general"
    source: str = "manual"
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TimelineEvent:
    """Represents an event in the incident timeline."""
    timestamp: str = ""
    event_type: str = ""
    description: str = ""
    source: str = ""
    severity: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RootCause:
    """Represents the root cause analysis result."""
    summary: str = ""
    confidence: float = 0.0
    category: str = ""
    details: str = ""
    contributing_factors: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class InvestigationResult:
    """Represents the complete investigation result."""
    id: str = ""
    timestamp: str = ""
    alert: Optional[IncidentAlert] = None
    severity: str = "high"
    status: str = "pending"
    context: Dict[str, Any] = field(default_factory=dict)
    timeline: List[TimelineEvent] = field(default_factory=list)
    root_cause: Optional[RootCause] = None
    recommendations: List[Dict[str, str]] = field(default_factory=list)
    completed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "timestamp": self.timestamp,
            "severity": self.severity,
            "status": self.status,
            "context": self.context,
            "timeline": [e.to_dict() for e in self.timeline],
            "recommendations": self.recommendations,
            "completed_at": self.completed_at,
        }
        if self.alert:
            result["alert"] = self.alert.to_dict()
        if self.root_cause:
            result["root_cause"] = self.root_cause.to_dict()
        return result
