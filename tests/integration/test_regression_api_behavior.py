"""Regression tests ensuring the Phase 5 API surface remains stable in Phase 6."""

from __future__ import annotations


def test_phase5_api_contracts_remain_compatible_in_phase6(
    client,
    deal_intake_api_payload: dict[str, object],
) -> None:
    health_response = client.get("/api/v1/health")
    assert health_response.status_code == 200
    assert health_response.headers["X-Request-ID"].startswith("http_")
    assert health_response.headers["X-Trace-ID"].startswith("trace_")
    assert health_response.json()["dependencies"]["observability"] == "enabled"

    version_response = client.get("/api/v1/version")
    assert version_response.status_code == 200
    assert version_response.json()["api_version"] == "v1"

    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    assert deal_response.status_code == 201

    run_response = client.post(
        "/api/v1/underwriting/runs",
        json={"deal_id": deal_response.json()["deal_id"]},
        headers={
            "x-request-id": "regression_request_001",
            "x-trace-id": "regression_trace_001",
        },
    )
    assert run_response.status_code == 201
    assert run_response.headers["X-Request-ID"] == "regression_request_001"
    assert run_response.headers["X-Trace-ID"] == "regression_trace_001"

    run_body = run_response.json()
    assert run_body["status"] == "COMPLETED"
    assert run_body["placeholder_output"] is False
    assert run_body["memo"]["deal_summary"]["title"] == "Deal Summary"
    assert run_body["critic_assessment"] is not None

    memo_response = client.get(f"/api/v1/memos/{run_body['memo_id']}")
    assert memo_response.status_code == 200
    assert memo_response.json()["payload"]["memo_id"] == run_body["memo_id"]
