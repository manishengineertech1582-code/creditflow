"""Unit tests for the covenant compliance agent."""

from __future__ import annotations

from agents.covenant_compliance import CovenantComplianceAgentRequest
from backend.common.enums import CovenantStatus


def test_covenant_compliance_agent_generates_compliance_results(
    covenant_compliance_agent,
    source_document_ref,
    processing_metadata,
    financial_metrics_payload,
) -> None:
    request = CovenantComplianceAgentRequest(
        request_id="req_covenant_001",
        agent_name="covenant_compliance",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_covenant_001",
                "idempotency_key": "creditflow:test:req_covenant_001",
                "workflow_id": "workflow_covenant_001",
                "trace_id": "trace_covenant_001",
            },
            deep=True,
        ),
        borrower_id="borrower_unit_001",
        agreement_id=source_document_ref.document_id,
        measurement_date="2026-03-27",
        financial_metrics=financial_metrics_payload,
    )

    validated_request = covenant_compliance_agent.validate_input(request)
    plan = covenant_compliance_agent.plan(validated_request)
    raw_output = covenant_compliance_agent.run(validated_request, plan)
    response = covenant_compliance_agent.validate_output(
        covenant_compliance_agent.postprocess(raw_output, validated_request)
    )

    assert plan.agreement_scope == "doc_001"
    assert len(response.payload.covenant_definitions) == 2
    assert len(response.payload.covenant_results) == 2
    assert all(result.status == CovenantStatus.COMPLIANT for result in response.payload.covenant_results)
    assert response.payload.covenant_results[0].supporting_evidence
    assert response.payload.covenant_results[0].headroom_pct is not None
    diagnostics = response.extensions["retrieval_diagnostics"]
    assert diagnostics[0]["query"] == "covenant leverage dscr compliance"
    assert diagnostics[0]["hit_count"] >= 1
