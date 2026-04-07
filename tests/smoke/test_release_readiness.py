"""Smoke checks for Phase 6 release-readiness scaffolding."""

from __future__ import annotations

from pathlib import Path

from evals.runners.smoke_eval_runner import run_smoke_evaluation


def test_release_readiness_artifacts_exist_and_eval_runner_passes(client) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    required_paths = [
        "infra/terraform/README.md",
        "infra/terraform/main.tf",
        "infra/terraform/variables.tf",
        "infra/terraform/outputs.tf",
        "infra/cloud_run/README.md",
        "evals/datasets/sample_underwriting_cases.json",
        "evals/runners/smoke_eval_runner.py",
        "scripts/run_smoke_tests.ps1",
        "scripts/run_local_stack.ps1",
    ]

    for relative_path in required_paths:
        assert (repo_root / relative_path).exists(), relative_path

    summary = run_smoke_evaluation()
    assert summary.failed_cases == 0

    health_response = client.get("/api/v1/health")
    assert health_response.status_code == 200
    assert health_response.headers["X-Trace-ID"].startswith("trace_")

    readme_text = (repo_root / "README.md").read_text(encoding="utf-8").lower()
    architecture_text = (repo_root / "ARCHITECTURE.md").read_text(encoding="utf-8").lower()
    assert "local runtime" in readme_text
    assert "future production" in architecture_text or "not complete yet" in architecture_text
