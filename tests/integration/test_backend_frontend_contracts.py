"""Integration tests validating backend responses needed by the Phase 5 frontend."""

from __future__ import annotations


def test_backend_frontend_contracts_expose_memo_and_critic_surfaces(
    client,
    deal_intake_api_payload: dict[str, object],
) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    deal_id = deal_response.json()["deal_id"]

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})
    assert run_response.status_code == 201
    run_body = run_response.json()

    expected_memo_keys = {
        "deal_summary",
        "borrower_overview",
        "financial_analysis_section",
        "covenant_section",
        "industry_risk_section",
        "key_risks_section",
        "mitigants_section",
        "recommendation",
        "risk_rating_recommendation",
        "citations",
        "skipped_analyses",
        "section_confidence_scores",
    }

    assert set(run_body["memo"].keys()) == expected_memo_keys | {"memo_id"}
    assert run_body["critic_assessment"] is not None
    assert "issues_detected" in run_body["critic_assessment"]
    assert run_body["memo"]["financial_analysis_section"]["citations"]
    assert run_body["memo"]["financial_analysis_section"]["attributed_values"][0]["citations"][0]["page_number"] >= 1

    memo_response = client.get(f"/api/v1/memos/{run_body['memo_id']}")
    assert memo_response.status_code == 200
    memo_body = memo_response.json()

    assert memo_body["critic_assessment"] is not None
    assert memo_body["payload"]["deal_summary"]["title"] == "Deal Summary"
    assert memo_body["payload"]["citations"][0]["citation_id"].startswith("cite::")
    assert memo_body["payload"]["covenant_section"]["attributed_values"]
