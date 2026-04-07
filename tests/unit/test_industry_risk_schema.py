"""Unit tests for industry-risk schema contracts."""

from __future__ import annotations

from backend.schemas.industry_risk import IndustryRiskRequest, IndustryRiskResponse


def test_industry_risk_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = IndustryRiskRequest(
        request_id="req_industry_001",
        agent_name="industry_risk",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
        borrower_id="borrower_001",
        sector="industrial_services",
        geography="North America",
    )
    response = IndustryRiskResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        payload={
            "sector": "industrial_services",
            "benchmark_metrics": [
                {
                    "name": "ebitda_margin",
                    "borrower_value": 0.18,
                    "benchmark_value": 0.22,
                    "unit": "%",
                    "relative_positioning": "below_sector_median",
                }
            ],
            "relative_positioning": ["Borrower margin trails peer median."],
            "macro_factors": ["Input-cost inflation remains elevated."],
            "risk_signals": [
                {
                    "signal_id": "signal_001",
                    "category": "margin_pressure",
                    "severity": "MODERATE",
                    "trend": "STABLE",
                    "rationale": "Margins remain below peers but have stabilized.",
                    "citations": ["cite_1"],
                }
            ],
            "severity_score": 0.45,
        },
    )
    assert response.payload.risk_signals[0].severity.value == "MODERATE"
