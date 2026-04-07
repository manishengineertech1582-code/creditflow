"""Integration tests for the deal intake endpoint."""

from __future__ import annotations


def test_deal_intake_endpoint_persists_deal(client, deal_intake_api_payload: dict[str, object]) -> None:
    response = client.post("/api/v1/deals", json=deal_intake_api_payload)

    assert response.status_code == 201
    body = response.json()
    assert body["deal_id"].startswith("deal_")
    assert body["borrower_id"] == deal_intake_api_payload["borrower_id"]
    assert body["status"] == "READY_FOR_UNDERWRITING"
    assert len(body["source_documents"]) == 1


def test_get_deal_returns_persisted_deal(client, deal_intake_api_payload: dict[str, object]) -> None:
    intake_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    deal_id = intake_response.json()["deal_id"]

    response = client.get(f"/api/v1/deals/{deal_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["deal_id"] == deal_id
    assert body["borrower_id"] == deal_intake_api_payload["borrower_id"]


def test_get_deal_returns_404_for_unknown_deal_id(client) -> None:
    response = client.get("/api/v1/deals/deal_phantom_id")

    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "NOT_FOUND"
    assert "deal_phantom_id" in body["message"]
