"""Unit tests for the industry risk agent."""

from __future__ import annotations

from agents.industry_risk import IndustryRiskAgentRequest


def test_industry_risk_agent_generates_benchmarks_and_signals(
    industry_risk_agent,
    source_document_ref,
    processing_metadata,
    financial_metrics_payload,
) -> None:
    request = IndustryRiskAgentRequest(
        request_id="req_industry_001",
        agent_name="industry_risk",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_industry_001",
                "idempotency_key": "creditflow:test:req_industry_001",
                "workflow_id": "workflow_industry_001",
                "trace_id": "trace_industry_001",
            },
            deep=True,
        ),
        borrower_id="borrower_unit_001",
        sector="Commercial Services",
        geography="US",
        benchmark_universe_id=None,
        financial_metrics=financial_metrics_payload,
    )

    validated_request = industry_risk_agent.validate_input(request)
    plan = industry_risk_agent.plan(validated_request)
    raw_output = industry_risk_agent.run(validated_request, plan)
    response = industry_risk_agent.validate_output(industry_risk_agent.postprocess(raw_output, validated_request))

    assert plan.sector == "Commercial Services"
    assert response.payload.sector == "Commercial Services"
    assert response.payload.benchmark_metrics == []
    assert len(response.payload.risk_signals) >= 1
    assert response.payload.relative_positioning
    assert all(signal.citations for signal in response.payload.risk_signals)
    assert 0.0 <= response.payload.severity_score <= 1.0
    diagnostics = response.extensions["retrieval_diagnostics"]
    assert diagnostics[0]["query"].startswith("Commercial Services sector outlook")
    assert diagnostics[0]["hit_count"] >= 1
