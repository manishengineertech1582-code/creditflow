"""Unit tests for the agent-orchestrated underwriting runtime service."""

from __future__ import annotations

import pytest

from backend.common.exceptions import NotFoundError
from backend.config import load_application_config
from backend.ingestion import DocumentIngestionService, LocalDocumentNormalizationPipeline
from backend.retrieval import LocalRetrievalAdapter, RetrievalService
from backend.services import (
    AgentOrchestrationService,
    DealIntakeService,
    MemoAssemblyService,
    RunManagementService,
    UnderwritingService,
)
from backend.storage import DocumentRepository, InMemoryStorageAdapter, MemoRepository, RunRepository


def test_underwriting_service_creates_completed_workflow_and_memo(
    source_document_payload: dict[str, object],
) -> None:
    storage = InMemoryStorageAdapter()
    config = load_application_config()
    document_repository = DocumentRepository(storage=storage)
    run_repository = RunRepository(storage=storage)
    memo_repository = MemoRepository(storage=storage)
    document_ingestion_service = DocumentIngestionService(
        pipeline=LocalDocumentNormalizationPipeline(),
        document_repository=document_repository,
    )
    retrieval_service = RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository))
    intake_service = DealIntakeService(storage=storage, document_ingestion_service=document_ingestion_service)
    agent_orchestration_service = AgentOrchestrationService(
        config=config,
        document_repository=document_repository,
        retrieval_service=retrieval_service,
    )
    run_management_service = RunManagementService(config=config, storage=storage)
    service = UnderwritingService(
        storage=storage,
        run_repository=run_repository,
        memo_repository=memo_repository,
        agent_orchestration_service=agent_orchestration_service,
        run_management_service=run_management_service,
        memo_assembly_service=MemoAssemblyService(),
    )

    deal = intake_service.intake_deal(
        borrower_id="borrower_unit_001",
        deal_name="Unit Test Deal",
        source_documents=[source_document_payload],
        submitted_by="unit-test",
        extensions={
            "sector": "Commercial Services",
            "geography": "US",
            "reporting_period": "LTM",
            "measurement_date": "2026-03-27",
            "currency": "USD",
        },
    )
    result = service.run_underwriting(deal_id=deal.deal_id)

    assert result.workflow.status.value == "COMPLETED"
    assert result.workflow.memo_id == result.memo.memo_id
    assert result.memo.payload.risk_rating_recommendation == "UNRATED"
    assert result.memo.payload.recommendation.startswith("Proceed to analyst review")
    assert result.workflow.requested_agents == [
        "financial_analyst",
        "covenant_compliance",
        "industry_risk",
        "critic_qa",
    ]
    assert result.workflow.source_document_ids == deal.registered_document_ids
    assert result.workflow.extracted_output_ids
    assert result.memo.payload.financial_analysis_section.summary.startswith("Core financial metrics")
    assert result.memo.payload.financial_analysis_section.citations
    assert result.memo.payload.financial_analysis_section.attributed_values
    assert result.memo.payload.financial_analysis_section.attributed_values[0].citations
    assert result.memo.payload.covenant_section.retrieval_diagnostics
    assert result.memo.payload.covenant_section.attributed_values
    assert result.memo.payload.industry_risk_section.retrieval_diagnostics
    assert result.memo.source_document_ids == deal.registered_document_ids
    assert result.workflow.warnings == []
    assert storage.get_memo(result.memo.memo_id) is not None


def test_underwriting_service_rejects_missing_deal() -> None:
    storage = InMemoryStorageAdapter()
    config = load_application_config()
    document_repository = DocumentRepository(storage=storage)
    retrieval_service = RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository))
    service = UnderwritingService(
        storage=storage,
        run_repository=RunRepository(storage=storage),
        memo_repository=MemoRepository(storage=storage),
        agent_orchestration_service=AgentOrchestrationService(
            config=config,
            document_repository=document_repository,
            retrieval_service=retrieval_service,
        ),
        run_management_service=RunManagementService(config=config, storage=storage),
        memo_assembly_service=MemoAssemblyService(),
    )

    with pytest.raises(NotFoundError):
        service.run_underwriting(deal_id="deal_missing")
