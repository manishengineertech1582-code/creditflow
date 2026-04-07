"""Integration tests for the grounded underwriting run endpoint."""

from __future__ import annotations


def test_underwriting_run_with_missing_deal_id_returns_explicit_404(client) -> None:
    """POST /underwriting/runs with a phantom deal_id must return an explicit 404,
    not a silent 500, so the caller can distinguish a stale session from a server fault."""

    response = client.post(
        "/api/v1/underwriting/runs",
        json={"deal_id": "deal_does_not_exist"},
    )

    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "NOT_FOUND"
    assert "deal_does_not_exist" in body["message"]
    assert "was not found" in body["message"]


def test_underwriting_run_endpoint_returns_grounded_structured_output(
    client,
    deal_intake_api_payload: dict[str, object],
) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    deal_id = deal_response.json()["deal_id"]

    response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})

    assert response.status_code == 201
    body = response.json()
    assert body["workflow_id"].startswith("workflow_")
    assert body["memo_id"].startswith("memo_")
    assert body["status"] == "COMPLETED"
    assert body["placeholder_output"] is False
    assert body["memo"]["risk_rating_recommendation"] == "UNRATED"
    assert body["critic_assessment"]["overall_confidence_adjustment"] <= 0
    assert len(body["orchestration"]["steps"]) >= 1
