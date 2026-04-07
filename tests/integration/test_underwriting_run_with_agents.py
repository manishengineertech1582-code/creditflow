"""Integration tests for underwriting runs backed by local agents."""

from __future__ import annotations


def test_underwriting_run_endpoint_uses_agent_orchestrated_outputs(
    client,
    deal_intake_api_payload: dict[str, object],
) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    deal_id = deal_response.json()["deal_id"]

    response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})

    assert response.status_code == 201
    assert response.headers["X-Trace-ID"].startswith("trace_")
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert body["placeholder_output"] is False
    assert body["warnings"] == []
    assert body["memo"]["financial_analysis_section"]["summary"].startswith("Core financial metrics")
    assert body["memo"]["financial_analysis_section"]["attributed_values"]
    assert body["memo"]["financial_analysis_section"]["attributed_values"][0]["citations"][0]["excerpt"]
    assert body["memo"]["covenant_section"]["bullet_points"]
    assert body["memo"]["covenant_section"]["attributed_values"]
    assert body["memo"]["industry_risk_section"]["bullet_points"]
    assert body["memo"]["recommendation"].startswith("Proceed to analyst review")
    assert body["orchestration"]["next_action"]
