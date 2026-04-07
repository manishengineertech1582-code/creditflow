"""Integration tests for the full local underwriting flow with trace propagation."""

from __future__ import annotations


def test_full_local_underwriting_flow_persists_transport_trace_context(
    client,
    deal_intake_api_payload: dict[str, object],
) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    assert deal_response.status_code == 201

    run_response = client.post(
        "/api/v1/underwriting/runs",
        json={"deal_id": deal_response.json()["deal_id"]},
        headers={
            "x-request-id": "phase6_request_001",
            "x-trace-id": "phase6_trace_001",
        },
    )
    assert run_response.status_code == 201
    assert run_response.headers["X-Request-ID"] == "phase6_request_001"
    assert run_response.headers["X-Trace-ID"] == "phase6_trace_001"

    run_body = run_response.json()
    workflow = client.app.state.container.run_repository.get_workflow(run_body["workflow_id"])
    assert workflow is not None
    assert workflow.request_id == "phase6_request_001"
    assert workflow.trace_id == "phase6_trace_001"

    memo_response = client.get(f"/api/v1/memos/{run_body['memo_id']}")
    assert memo_response.status_code == 200
    memo_body = memo_response.json()
    assert memo_body["critic_assessment"] is not None
    assert memo_body["payload"]["citations"]
