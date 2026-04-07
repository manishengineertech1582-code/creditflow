"""CLI runner for deterministic local underwriting smoke evaluations."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.common.constants import DEFAULT_SMOKE_EVAL_DATASET_PATH
from backend.common.exceptions import EvaluationError
from backend.schemas.critic import CriticAssessmentPayload
from backend.schemas.memo import CreditMemoPayload
from evals.metrics import (
    MetricResult,
    evaluate_citation_presence,
    evaluate_critic_issue_detection,
    evaluate_memo_completeness,
    evaluate_schema_conformance,
)


@dataclass(slots=True)
class SmokeEvalCaseResult:
    """Structured evaluation output for a single local underwriting case."""

    case_id: str
    passed: bool
    metrics: list[MetricResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the case result."""

        return {
            "case_id": self.case_id,
            "passed": self.passed,
            "metrics": [metric.to_dict() for metric in self.metrics],
        }


@dataclass(slots=True)
class SmokeEvalSummary:
    """Aggregate result for a local smoke evaluation run."""

    dataset_path: str
    total_cases: int
    passed_cases: int
    failed_cases: int
    case_results: list[SmokeEvalCaseResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the evaluation summary."""

        return {
            "dataset_path": self.dataset_path,
            "total_cases": self.total_cases,
            "passed_cases": self.passed_cases,
            "failed_cases": self.failed_cases,
            "case_results": [case_result.to_dict() for case_result in self.case_results],
        }


def load_sample_cases(dataset_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load the smoke evaluation dataset from disk."""

    resolved_path = Path(dataset_path or DEFAULT_SMOKE_EVAL_DATASET_PATH).resolve()
    if not resolved_path.exists():
        raise EvaluationError(f"Smoke evaluation dataset does not exist: {resolved_path}")
    with resolved_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise EvaluationError(f"Smoke evaluation dataset must contain a top-level list: {resolved_path}")
    return payload


def evaluate_case(case_payload: dict[str, Any]) -> SmokeEvalCaseResult:
    """Evaluate a single sample underwriting case."""

    case_id = str(case_payload["case_id"])
    memo_payload = case_payload["memo"]
    critic_payload = case_payload["critic_assessment"]
    expected = case_payload.get("expected", {})
    metrics = [
        evaluate_memo_completeness(
            memo_payload,
            required_fields=expected.get("required_sections"),
        ),
        evaluate_citation_presence(
            memo_payload,
            required_sections=expected.get("citation_required_sections"),
        ),
        evaluate_schema_conformance(
            memo_payload,
            schema_model=CreditMemoPayload,
            schema_name="CreditMemoPayload",
        ),
        evaluate_schema_conformance(
            critic_payload,
            schema_model=CriticAssessmentPayload,
            schema_name="CriticAssessmentPayload",
        ),
        evaluate_critic_issue_detection(
            critic_payload,
            minimum_issue_count=int(expected.get("minimum_critic_issue_count", 1)),
        ),
    ]
    return SmokeEvalCaseResult(
        case_id=case_id,
        passed=all(metric.passed for metric in metrics),
        metrics=metrics,
    )


def run_smoke_evaluation(dataset_path: str | Path | None = None) -> SmokeEvalSummary:
    """Run the deterministic local evaluation suite and return a structured summary."""

    cases = load_sample_cases(dataset_path)
    case_results = [evaluate_case(case) for case in cases]
    passed_cases = sum(1 for result in case_results if result.passed)
    resolved_dataset_path = str(Path(dataset_path or DEFAULT_SMOKE_EVAL_DATASET_PATH).resolve())
    return SmokeEvalSummary(
        dataset_path=resolved_dataset_path,
        total_cases=len(case_results),
        passed_cases=passed_cases,
        failed_cases=len(case_results) - passed_cases,
        case_results=case_results,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the smoke evaluator as a CLI and emit a structured JSON summary."""

    parser = argparse.ArgumentParser(description="Run deterministic local smoke evaluations for CreditFlow.")
    parser.add_argument(
        "--dataset",
        default=DEFAULT_SMOKE_EVAL_DATASET_PATH,
        help="Path to the local JSON dataset to evaluate.",
    )
    args = parser.parse_args(argv)

    summary = run_smoke_evaluation(args.dataset)
    print(json.dumps(summary.to_dict(), indent=2))
    return 0 if summary.failed_cases == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
