"""Unit tests for the deterministic orchestrator agent."""

from __future__ import annotations

from agents.orchestrator import OrchestratorAgentRequest


def test_orchestrator_agent_sequences_specialists_and_aggregates_outputs(
    orchestrator_agent,
    source_document_ref,
    processing_metadata,
) -> None:
    request = OrchestratorAgentRequest(
        request_id="req_orchestrator_001",
        agent_name="orchestrator",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_orchestrator_001",
                "idempotency_key": "creditflow:test:req_orchestrator_001",
                "workflow_id": "workflow_orchestrator_001",
                "trace_id": "trace_orchestrator_001",
            },
            deep=True,
        ),
        deal_id="deal_orchestrator_001",
        borrower_id="borrower_unit_001",
        requested_agents=[],
        requested_outputs=["credit_memo"],
        existing_artifact_ids=[],
        deal_name="Acme Senior Secured Term Loan",
        reporting_period="LTM",
        measurement_date="2026-03-27",
        sector="Commercial Services",
        geography="US",
        agreement_id=source_document_ref.document_id,
        currency="USD",
    )

    validated_request = orchestrator_agent.validate_input(request)
    plan = orchestrator_agent.plan(validated_request)
    raw_output = orchestrator_agent.run(validated_request, plan)
    response = orchestrator_agent.validate_output(orchestrator_agent.postprocess(raw_output, validated_request))

    assert [step.agent_name for step in plan.steps] == [
        "financial_analyst",
        "covenant_compliance",
        "industry_risk",
        "critic_qa",
    ]
    assert response.payload.financial_metrics is not None
    assert response.payload.covenant_compliance is not None
    assert response.payload.industry_risk is not None
    assert response.payload.critic_assessment is not None
    assert response.payload.agent_execution_order[-1] == "critic_qa"
    assert set(response.payload.agent_confidence_scores) == {
        "financial_analyst",
        "covenant_compliance",
        "industry_risk",
        "critic_qa",
    }
    assert {item.agent_name for item in response.payload.retrieval_diagnostics} == {
        "covenant_compliance",
        "industry_risk",
        "critic_qa",
    }
    assert 0.0 <= response.confidence_score <= 1.0
