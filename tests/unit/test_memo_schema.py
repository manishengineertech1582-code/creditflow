"""Unit tests for memo schema contracts."""

from __future__ import annotations

from backend.schemas.memo import CreditMemoRequest, CreditMemoResponse


def _section(section_id: str, title: str) -> dict[str, object]:
    return {
        "section_id": section_id,
        "title": title,
        "summary": f"{title} summary",
        "bullet_points": [f"{title} point"],
        "citations": [
            {
                "citation_id": f"{section_id}_cite_1",
                "document_id": "doc_001",
                "section_id": "section_1",
                "page_number": 1,
                "excerpt": "Evidence excerpt",
            }
        ],
        "retrieval_diagnostics": [],
        "attributed_values": [
            {
                "value_id": f"{section_id}_value_1",
                "label": f"{title} Value",
                "value": "10.00 USDm",
                "supporting_text": "Document-backed metric.",
                "citations": [
                    {
                        "citation_id": f"{section_id}_cite_1",
                        "document_id": "doc_001",
                        "section_id": "section_1",
                        "page_number": 1,
                        "excerpt": "Evidence excerpt",
                    }
                ],
            }
        ],
        "confidence_score": 0.8,
    }


def test_credit_memo_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = CreditMemoRequest(
        request_id="req_memo_001",
        agent_name="memo_service",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
        borrower_id="borrower_001",
        deal_id="deal_001",
    )
    response = CreditMemoResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        payload={
            "memo_id": "memo_001",
            "deal_summary": _section("deal_summary", "Deal Summary"),
            "borrower_overview": _section("borrower_overview", "Borrower Overview"),
            "financial_analysis_section": _section("financial_analysis", "Financial Analysis"),
            "covenant_section": _section("covenants", "Covenant Compliance"),
            "industry_risk_section": _section("industry_risk", "Industry Risk"),
            "key_risks_section": _section("key_risks", "Key Risks"),
            "mitigants_section": _section("mitigants", "Mitigants"),
            "recommendation": "Proceed with credit approval subject to standard conditions.",
            "risk_rating_recommendation": "4",
            "citations": [],
            "skipped_analyses": [
                {
                    "analysis_id": "covenant_compliance",
                    "analysis_label": "Covenant compliance",
                    "reason": "No credit agreement or compliance certificate was uploaded for this deal.",
                    "required_document_types": ["credit_agreement", "compliance_certificate"],
                    "blocking": False,
                    "call_to_action": "Upload a credit agreement or compliance certificate to complete covenant analysis.",
                }
            ],
            "section_confidence_scores": {"deal_summary": 0.8},
        },
    )
    assert response.payload.deal_summary.title == "Deal Summary"
    assert response.payload.skipped_analyses[0].analysis_id == "covenant_compliance"
