"""Unit tests for financial schema contracts."""

from __future__ import annotations

from backend.schemas.financial import FinancialMetricsRequest, FinancialMetricsResponse


def _trace() -> dict[str, object]:
    return {
        "trace_id": "trace_metric_001",
        "metric_name": "revenue",
        "formula_name": "reported_revenue",
        "inputs": [{"name": "reported_revenue", "value": 100.0, "unit": "USD"}],
        "output_value": 100.0,
        "unit": "USD",
    }


def _metric(value: float, unit: str = "USD") -> dict[str, object]:
    return {"value": value, "unit": unit, "currency": "USD", "calculation_trace": _trace()}


def test_financial_metrics_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = FinancialMetricsRequest(
        request_id="req_financial_001",
        agent_name="financial_analyst",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
        borrower_id="borrower_001",
        reporting_period="FY2025",
    )
    response = FinancialMetricsResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        payload={
            "reporting_period": "FY2025",
            "revenue": _metric(100.0),
            "ebitda": _metric(20.0),
            "total_debt": _metric(60.0),
            "leverage_ratio": _metric(3.0, "x"),
            "dscr": _metric(1.5, "x"),
            "liquidity": _metric(15.0),
            "calculation_trace": [_trace()],
        },
    )
    assert request.requested_metrics[0] == "revenue"
    assert response.payload.leverage_ratio.unit == "x"
