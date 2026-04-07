"""Unit tests for covenant schema contracts."""

from __future__ import annotations

from backend.schemas.covenant import CovenantComplianceRequest, CovenantComplianceResponse


def _trace() -> dict[str, object]:
    return {
        "trace_id": "trace_covenant_001",
        "metric_name": "senior_leverage",
        "formula_name": "senior_debt / ebitda",
        "inputs": [{"name": "senior_debt", "value": 50.0, "unit": "USD"}],
        "output_value": 2.5,
        "unit": "x",
    }


def test_covenant_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = CovenantComplianceRequest(
        request_id="req_covenant_001",
        agent_name="covenant_compliance",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
        borrower_id="borrower_001",
        agreement_id="agreement_001",
        measurement_date="2025-12-31",
    )
    response = CovenantComplianceResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        payload={
            "covenant_definitions": [
                {
                    "covenant_id": "cov_001",
                    "covenant_type": "maximum_leverage",
                    "threshold_definition": "<= 3.50x",
                    "measurement_period": "quarterly",
                    "source_citations": ["cite_1"],
                }
            ],
            "covenant_results": [
                {
                    "covenant_id": "cov_001",
                    "current_value": 2.5,
                    "threshold_definition": "<= 3.50x",
                    "headroom_pct": 28.6,
                    "breach_flag": False,
                    "status": "COMPLIANT",
                    "supporting_evidence": ["cite_1"],
                    "calculation_traces": [_trace()],
                }
            ],
            "portfolio_summary": ["All tested covenants remain compliant."],
        },
    )
    assert response.payload.covenant_results[0].status.value == "COMPLIANT"
