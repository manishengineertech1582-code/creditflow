"""Metric for validating JSON payloads against canonical Pydantic schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ValidationError

from evals.metrics import MetricResult


def evaluate_schema_conformance(
    payload: Any,
    *,
    schema_model: type[BaseModel],
    schema_name: str | None = None,
) -> MetricResult:
    """Validate a payload against a canonical schema and return pass/fail metadata."""

    resolved_schema_name = schema_name or schema_model.__name__
    try:
        schema_model.model_validate(payload)
    except ValidationError as exc:
        return MetricResult(
            metric_name="schema_conformance",
            passed=False,
            score=0.0,
            details={
                "schema_name": resolved_schema_name,
                "errors": exc.errors(include_url=False),
            },
        )

    return MetricResult(
        metric_name="schema_conformance",
        passed=True,
        score=1.0,
        details={"schema_name": resolved_schema_name},
    )
