"""Integration tests for memo retrieval behavior."""

from __future__ import annotations


def test_memo_retrieval_endpoint_fetches_persisted_memo(client, deal_intake_api_payload: dict[str, object]) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
    memo_id = run_response.json()["memo_id"]

    response = client.get(f"/api/v1/memos/{memo_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["memo_id"] == memo_id
    assert body["placeholder_output"] is False
    assert body["critic_assessment"] is not None
    assert body["payload"]["recommendation"].startswith("Proceed to analyst review")


def test_memo_retrieval_endpoint_returns_structured_not_found(client) -> None:
    response = client.get("/api/v1/memos/memo_missing")

    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "NOT_FOUND"
    assert body["message"] == "Memo 'memo_missing' was not found."
