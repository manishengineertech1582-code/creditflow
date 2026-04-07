"""Unit tests for local evaluation metrics and the smoke runner."""

from __future__ import annotations

from backend.schemas.critic import CriticAssessmentPayload
from backend.schemas.memo import CreditMemoPayload
from evals.metrics import (
    evaluate_citation_presence,
    evaluate_critic_issue_detection,
    evaluate_memo_completeness,
    evaluate_schema_conformance,
)
from evals.runners.smoke_eval_runner import load_sample_cases, run_smoke_evaluation


def test_eval_metrics_pass_for_sample_case() -> None:
    sample_case = load_sample_cases()[0]
    memo_payload = sample_case["memo"]
    critic_payload = sample_case["critic_assessment"]
    expected = sample_case["expected"]

    completeness = evaluate_memo_completeness(memo_payload, required_fields=expected["required_sections"])
    citation_presence = evaluate_citation_presence(
        memo_payload,
        required_sections=expected["citation_required_sections"],
    )
    memo_schema = evaluate_schema_conformance(
        memo_payload,
        schema_model=CreditMemoPayload,
        schema_name="CreditMemoPayload",
    )
    critic_schema = evaluate_schema_conformance(
        critic_payload,
        schema_model=CriticAssessmentPayload,
        schema_name="CriticAssessmentPayload",
    )
    critic_detection = evaluate_critic_issue_detection(
        critic_payload,
        minimum_issue_count=expected["minimum_critic_issue_count"],
    )

    assert completeness.passed is True
    assert citation_presence.passed is True
    assert memo_schema.passed is True
    assert critic_schema.passed is True
    assert critic_detection.passed is True


def test_smoke_eval_runner_returns_passing_summary() -> None:
    summary = run_smoke_evaluation()

    assert summary.total_cases >= 1
    assert summary.failed_cases == 0
    assert summary.passed_cases == summary.total_cases
