"""Unit tests for orchestration schema contracts."""

from __future__ import annotations

from backend.schemas.orchestration import OrchestrationRequest, OrchestrationResponse


def test_orchestration_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = OrchestrationRequest(
        request_id="req_orchestration_001",
        agent_name="orchestrator",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
        deal_id="deal_001",
        borrower_id="borrower_001",
        requested_agents=["financial_analyst", "critic_qa"],
        requested_outputs=["financial_metrics", "critic_assessment"],
    )
    response = OrchestrationResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        payload={
            "workflow_id": "workflow_001",
            "steps": [
                {
                    "step_id": "step_1",
                    "sequence": 1,
                    "agent_name": "financial_analyst",
                    "objective": "Compute financial metrics.",
                    "dependencies": [],
                    "required_tools": ["document_parser_tool", "financial_calculator_tool"],
                    "expected_output_artifacts": ["financial_metrics"],
                }
            ],
            "required_artifacts": ["financial_metrics", "critic_assessment"],
            "next_action": "Dispatch first workflow step.",
        },
    )
    assert response.payload.steps[0].agent_name == "financial_analyst"
