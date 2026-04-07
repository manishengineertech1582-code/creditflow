"""Unit tests for the critic QA agent."""

from __future__ import annotations

from agents.covenant_compliance import CovenantComplianceAgentRequest
from agents.critic_qa import CriticQAAgentRequest
from agents.industry_risk import IndustryRiskAgentRequest
from backend.common.enums import DocumentType


def test_critic_qa_agent_accepts_complete_consistent_outputs(
    critic_qa_agent,
    covenant_compliance_agent,
    industry_risk_agent,
    source_document_ref,
    processing_metadata,
    financial_metrics_payload,
) -> None:
    covenant_request = CovenantComplianceAgentRequest(
        request_id="req_covenant_for_critic",
        agent_name="covenant_compliance",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_covenant_for_critic",
                "idempotency_key": "creditflow:test:req_covenant_for_critic",
                "workflow_id": "workflow_critic_001",
                "trace_id": "trace_critic_001",
            },
            deep=True,
        ),
        borrower_id="borrower_unit_001",
        agreement_id=source_document_ref.document_id,
        measurement_date="2026-03-27",
        financial_metrics=financial_metrics_payload,
    )
    covenant_payload = covenant_compliance_agent.postprocess(
        covenant_compliance_agent.run(
            covenant_request,
            covenant_compliance_agent.plan(covenant_request),
        ),
        covenant_request,
    ).payload

    industry_request = IndustryRiskAgentRequest(
        request_id="req_industry_for_critic",
        agent_name="industry_risk",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_industry_for_critic",
                "idempotency_key": "creditflow:test:req_industry_for_critic",
                "workflow_id": "workflow_critic_001",
                "trace_id": "trace_critic_001",
            },
            deep=True,
        ),
        borrower_id="borrower_unit_001",
        sector="Commercial Services",
        geography="US",
        benchmark_universe_id=None,
        financial_metrics=financial_metrics_payload,
    )
    industry_payload = industry_risk_agent.postprocess(
        industry_risk_agent.run(
            industry_request,
            industry_risk_agent.plan(industry_request),
        ),
        industry_request,
    ).payload

    critic_request = CriticQAAgentRequest(
        request_id="req_critic_001",
        agent_name="critic_qa",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_critic_001",
                "idempotency_key": "creditflow:test:req_critic_001",
                "workflow_id": "workflow_critic_001",
                "trace_id": "trace_critic_001",
            },
            deep=True,
        ),
        workflow_id="workflow_critic_001",
        artifact_ids=["financial_metrics", "covenant_compliance", "industry_risk"],
        financial_metrics=financial_metrics_payload,
        covenant_compliance=covenant_payload,
        industry_risk=industry_payload,
    )

    validated_request = critic_qa_agent.validate_input(critic_request)
    plan = critic_qa_agent.plan(validated_request)
    raw_output = critic_qa_agent.run(validated_request, plan)
    response = critic_qa_agent.validate_output(critic_qa_agent.postprocess(raw_output, validated_request))

    assert plan.artifact_ids == ["financial_metrics", "covenant_compliance", "industry_risk"]
    assert response.payload.issues_detected == []
    assert response.payload.inconsistencies == []
    assert response.payload.hallucination_flags == []
    assert response.payload.policy_violations == []
    assert response.payload.overall_confidence_adjustment == 0.0


def test_critic_qa_agent_treats_missing_covenants_as_scope_limit_without_covenant_docs(
    critic_qa_agent,
    industry_risk_agent,
    source_document_ref,
    processing_metadata,
    financial_metrics_payload,
) -> None:
    annual_report_document = source_document_ref.model_copy(
        update={"document_type": DocumentType.AUDITED_FINANCIALS},
        deep=True,
    )
    industry_request = IndustryRiskAgentRequest(
        request_id="req_industry_no_covenant_doc",
        agent_name="industry_risk",
        source_documents=[annual_report_document],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_industry_no_covenant_doc",
                "idempotency_key": "creditflow:test:req_industry_no_covenant_doc",
                "workflow_id": "workflow_critic_no_covenant_doc",
                "trace_id": "trace_critic_no_covenant_doc",
            },
            deep=True,
        ),
        borrower_id="borrower_unit_001",
        sector="Commercial Services",
        geography="US",
        benchmark_universe_id=None,
        financial_metrics=financial_metrics_payload,
    )
    industry_payload = industry_risk_agent.postprocess(
        industry_risk_agent.run(
            industry_request,
            industry_risk_agent.plan(industry_request),
        ),
        industry_request,
    ).payload

    critic_request = CriticQAAgentRequest(
        request_id="req_critic_no_covenant_doc",
        agent_name="critic_qa",
        source_documents=[annual_report_document],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_critic_no_covenant_doc",
                "idempotency_key": "creditflow:test:req_critic_no_covenant_doc",
                "workflow_id": "workflow_critic_no_covenant_doc",
                "trace_id": "trace_critic_no_covenant_doc",
            },
            deep=True,
        ),
        workflow_id="workflow_critic_no_covenant_doc",
        artifact_ids=["financial_metrics", "industry_risk"],
        financial_metrics=financial_metrics_payload,
        covenant_compliance=None,
        industry_risk=industry_payload,
    )

    validated_request = critic_qa_agent.validate_input(critic_request)
    response = critic_qa_agent.validate_output(
        critic_qa_agent.postprocess(
            critic_qa_agent.run(validated_request, critic_qa_agent.plan(validated_request)),
            validated_request,
        )
    )

    assert all(issue.issue_id != "missing_covenants" for issue in response.payload.issues_detected)
