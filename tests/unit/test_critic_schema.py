"""Unit tests for critic schema contracts."""

from __future__ import annotations

from backend.schemas.critic import CriticAssessmentRequest, CriticAssessmentResponse


def test_critic_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = CriticAssessmentRequest(
        request_id="req_critic_001",
        agent_name="critic_qa",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
        workflow_id="workflow_001",
        artifact_ids=["artifact_001"],
    )
    response = CriticAssessmentResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        payload={
            "issues_detected": [
                {
                    "issue_id": "issue_001",
                    "category": "inconsistency",
                    "severity": "LOW",
                    "description": "One metric is stale relative to the memo.",
                    "affected_fields": ["financial_analysis_section"],
                    "citations": ["cite_1"],
                }
            ],
            "inconsistencies": ["EBITDA in summary differs from financial table."],
            "hallucination_flags": [],
            "policy_violations": [],
            "overall_confidence_adjustment": -0.1,
        },
    )
    assert response.payload.issues_detected[0].severity.value == "LOW"
