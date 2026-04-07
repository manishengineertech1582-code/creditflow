"""Unit tests for the financial analyst agent."""

from __future__ import annotations

from agents.financial_analyst import FinancialAnalystAgentRequest
from backend.common.constants import DEFAULT_CURRENCY


def test_financial_analyst_agent_generates_financial_metrics(
    financial_analyst_agent,
    source_document_ref,
    processing_metadata,
) -> None:
    request = FinancialAnalystAgentRequest(
        request_id="req_financial_001",
        agent_name="financial_analyst",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_financial_001",
                "idempotency_key": "creditflow:test:req_financial_001",
                "workflow_id": "workflow_financial_001",
                "trace_id": "trace_financial_001",
            },
            deep=True,
        ),
        borrower_id="borrower_unit_001",
        reporting_period="LTM",
        currency=DEFAULT_CURRENCY,
    )

    validated_request = financial_analyst_agent.validate_input(request)
    plan = financial_analyst_agent.plan(validated_request)
    raw_output = financial_analyst_agent.run(validated_request, plan)
    response = financial_analyst_agent.validate_output(
        financial_analyst_agent.postprocess(raw_output, validated_request)
    )

    assert plan.document_ids == ["doc_001"]
    assert response.payload.revenue.value > response.payload.ebitda.value
    assert response.payload.leverage_ratio.value == 3.2
    assert response.payload.dscr.value > 3.0
    assert len(response.payload.calculation_trace) == 6
    assert response.payload.revenue.calculation_trace.source_citations
    assert response.confidence_score == 0.84
