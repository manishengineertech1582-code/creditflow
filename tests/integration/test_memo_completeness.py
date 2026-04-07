"""Integration tests for memo completeness and structure."""

from __future__ import annotations


def test_retrieved_memo_contains_required_structured_sections(
    client,
    deal_intake_api_payload: dict[str, object],
) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
    memo_id = run_response.json()["memo_id"]

    response = client.get(f"/api/v1/memos/{memo_id}")

    assert response.status_code == 200
    payload = response.json()["payload"]
    expected_sections = [
        "deal_summary",
        "borrower_overview",
        "financial_analysis_section",
        "covenant_section",
        "industry_risk_section",
        "key_risks_section",
        "mitigants_section",
    ]

    for section_name in expected_sections:
        section = payload[section_name]
        assert section["summary"]
        assert section["citations"]
        assert 0.0 <= section["confidence_score"] <= 1.0

    assert payload["citations"]
    assert set(payload["section_confidence_scores"]) == set(expected_sections)
    assert payload["risk_rating_recommendation"] == "UNRATED"
