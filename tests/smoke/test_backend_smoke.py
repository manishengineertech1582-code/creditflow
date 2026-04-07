"""Smoke test covering the minimal Phase 2 backend workflow."""

from __future__ import annotations


def test_backend_smoke_flow(client, deal_intake_api_payload: dict[str, object]) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    assert deal_response.status_code == 201

    run_response = client.post(
        "/api/v1/underwriting/runs",
        json={"deal_id": deal_response.json()["deal_id"]},
        headers={
            "x-request-id": "external_request_001",
            "x-trace-id": "external_trace_001",
        },
    )
    assert run_response.status_code == 201
    assert run_response.headers["X-Request-ID"] == "external_request_001"
    assert run_response.headers["X-Trace-ID"] == "external_trace_001"

    memo_response = client.get(f"/api/v1/memos/{run_response.json()['memo_id']}")
    assert memo_response.status_code == 200
    assert memo_response.json()["workflow_id"] == run_response.json()["workflow_id"]
