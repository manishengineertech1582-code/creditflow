"""Smoke test for the local agent-orchestrated underwriting flow."""

from __future__ import annotations


def test_underwriting_e2e_local_agents(client, deal_intake_api_payload: dict[str, object]) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    assert deal_response.status_code == 201

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
    assert run_response.status_code == 201
    run_body = run_response.json()
    assert run_body["status"] == "COMPLETED"
    assert run_body["memo"]["recommendation"].startswith("Proceed to analyst review")

    memo_response = client.get(f"/api/v1/memos/{run_body['memo_id']}")
    assert memo_response.status_code == 200
    memo_body = memo_response.json()
    assert memo_body["payload"]["financial_analysis_section"]["summary"].startswith("Core financial metrics")
    assert memo_body["payload"]["financial_analysis_section"]["attributed_values"]
    assert memo_body["payload"]["key_risks_section"]["bullet_points"]
