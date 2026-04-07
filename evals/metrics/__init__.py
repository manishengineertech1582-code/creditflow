"""Deterministic local evaluation metrics for release-readiness checks."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class MetricResult:
    """Structured metric result for local evaluation and smoke gating."""

    metric_name: str
    passed: bool
    score: float
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the metric result."""

        return asdict(self)


from evals.metrics.citation_presence import evaluate_citation_presence
from evals.metrics.critic_issue_detection import evaluate_critic_issue_detection
from evals.metrics.memo_completeness import evaluate_memo_completeness
from evals.metrics.schema_conformance import evaluate_schema_conformance

__all__ = [
    "MetricResult",
    "evaluate_citation_presence",
    "evaluate_critic_issue_detection",
    "evaluate_memo_completeness",
    "evaluate_schema_conformance",
]
