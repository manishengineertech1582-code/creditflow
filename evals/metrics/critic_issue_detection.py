"""Metric for validating the presence of critic findings and confidence adjustment."""

from __future__ import annotations

from backend.schemas.critic import CriticAssessmentPayload
from evals.metrics import MetricResult


def evaluate_critic_issue_detection(
    critic_assessment: CriticAssessmentPayload | dict[str, object],
    *,
    minimum_issue_count: int = 1,
) -> MetricResult:
    """Return a deterministic score for critic issue detection coverage."""

    validated = CriticAssessmentPayload.model_validate(critic_assessment)
    issue_count = len(validated.issues_detected)
    issue_score = min(1.0, issue_count / max(minimum_issue_count, 1))
    passed = issue_count >= minimum_issue_count and validated.overall_confidence_adjustment <= 0
    return MetricResult(
        metric_name="critic_issue_detection",
        passed=passed,
        score=round(issue_score, 4),
        details={
            "issue_count": issue_count,
            "minimum_issue_count": minimum_issue_count,
            "overall_confidence_adjustment": validated.overall_confidence_adjustment,
        },
    )
