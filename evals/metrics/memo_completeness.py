"""Metric for validating that required memo sections are present and populated."""

from __future__ import annotations

from collections.abc import Iterable

from backend.schemas.memo import CreditMemoPayload
from evals.metrics import MetricResult

_DEFAULT_REQUIRED_FIELDS = (
    "deal_summary",
    "borrower_overview",
    "financial_analysis_section",
    "covenant_section",
    "industry_risk_section",
    "key_risks_section",
    "mitigants_section",
    "recommendation",
    "risk_rating_recommendation",
)


def evaluate_memo_completeness(
    memo: CreditMemoPayload | dict[str, object],
    *,
    required_fields: Iterable[str] | None = None,
) -> MetricResult:
    """Return a deterministic completeness score for a structured memo."""

    validated_memo = CreditMemoPayload.model_validate(memo)
    required = list(required_fields or _DEFAULT_REQUIRED_FIELDS)
    missing_fields: list[str] = []
    present_fields = 0

    for field_name in required:
        value = getattr(validated_memo, field_name)
        if isinstance(value, str):
            is_present = bool(value.strip())
        else:
            is_present = bool(getattr(value, "summary", "").strip())
        if is_present:
            present_fields += 1
            continue
        missing_fields.append(field_name)

    score = present_fields / len(required) if required else 1.0
    return MetricResult(
        metric_name="memo_completeness",
        passed=not missing_fields,
        score=round(score, 4),
        details={
            "required_fields": required,
            "missing_fields": missing_fields,
        },
    )
