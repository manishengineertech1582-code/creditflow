"""Metric for validating citation coverage across memo outputs."""

from __future__ import annotations

from collections.abc import Iterable

from backend.schemas.memo import CreditMemoPayload
from evals.metrics import MetricResult

_DEFAULT_REQUIRED_SECTIONS = (
    "financial_analysis_section",
    "covenant_section",
    "industry_risk_section",
)


def evaluate_citation_presence(
    memo: CreditMemoPayload | dict[str, object],
    *,
    required_sections: Iterable[str] | None = None,
) -> MetricResult:
    """Return a citation coverage score for top-level and section-level memo evidence."""

    validated_memo = CreditMemoPayload.model_validate(memo)
    sections = list(required_sections or _DEFAULT_REQUIRED_SECTIONS)
    missing_locations: list[str] = []
    unique_citation_ids = {citation.citation_id for citation in validated_memo.citations}

    if not validated_memo.citations:
        missing_locations.append("memo.citations")

    for section_name in sections:
        section = getattr(validated_memo, section_name)
        if not section.citations:
            missing_locations.append(f"{section_name}.citations")
            continue
        unique_citation_ids.update(citation.citation_id for citation in section.citations)

    required_location_count = 1 + len(sections)
    populated_locations = required_location_count - len(missing_locations)
    score = populated_locations / required_location_count if required_location_count else 1.0
    return MetricResult(
        metric_name="citation_presence",
        passed=not missing_locations,
        score=round(score, 4),
        details={
            "missing_locations": missing_locations,
            "unique_citation_count": len(unique_citation_ids),
        },
    )
