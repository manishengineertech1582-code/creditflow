"""Integration tests for the local agent orchestration service."""

from __future__ import annotations

from backend.common.enums import DealLifecycleStatus, DocumentType
from backend.common.time import utc_now
from backend.config import load_application_config
from backend.ingestion import DocumentIngestionService, DocumentRegistrationRequest, LocalDocumentNormalizationPipeline
from backend.retrieval import LocalRetrievalAdapter, RetrievalService
from backend.schemas.common import SourceDocumentRef
from backend.services.agent_orchestration_service import AgentOrchestrationService
from backend.storage import DocumentRepository, InMemoryStorageAdapter
from backend.storage.models import StoredDealRecord


def test_agent_orchestration_service_executes_local_agent_graph() -> None:
    now = utc_now()
    storage = InMemoryStorageAdapter()
    document_repository = DocumentRepository(storage=storage)
    document_ingestion_service = DocumentIngestionService(
        pipeline=LocalDocumentNormalizationPipeline(),
        document_repository=document_repository,
    )
    source_documents = [
        SourceDocumentRef(
            document_id="doc_orch_001",
            document_type=DocumentType.CREDIT_AGREEMENT,
            document_version="v1",
            file_name="credit_agreement.pdf",
            section_refs=["section_1"],
            page_refs=[4],
            extensions={
                "company_name": "Acme Corp",
                "filing_date": "2026-03-27",
                "sections": [
                    {
                        "section_id": "financial_snapshot",
                        "title": "Financial Snapshot",
                        "text": "Revenue 200.0 EBITDA 62.5 Total Debt 200.0 Interest Expense 10.0 Scheduled Principal 10.0 Liquidity 30.0",
                        "page_refs": [4],
                    },
                    {
                        "section_id": "covenant_grid",
                        "title": "Covenant Grid",
                        "text": "Maximum leverage 4.50 Minimum DSCR 1.20",
                        "page_refs": [5],
                    },
                ],
            },
        ),
        SourceDocumentRef(
            document_id="doc_orch_market_001",
            document_type=DocumentType.MARKET_REPORT,
            document_version="v1",
            file_name="market_report.pdf",
            section_refs=["section_2"],
            page_refs=[6],
            extensions={
                "company_name": "Acme Corp",
                "filing_date": "2026-03-27",
                "sections": [
                    {
                        "section_id": "market_context",
                        "title": "Market Context",
                        "text": "Commercial Services sector outlook remains stable with healthy demand and moderate pricing pressure.",
                        "page_refs": [6],
                    }
                ],
            },
        ),
    ]
    ingestion_result = document_ingestion_service.register_documents(
        DocumentRegistrationRequest(
            deal_id="deal_orch_integration_001",
            borrower_id="borrower_orch_001",
            source_documents=source_documents,
        )
    )
    deal = StoredDealRecord(
        deal_id="deal_orch_integration_001",
        borrower_id="borrower_orch_001",
        deal_name="Acme Senior Secured Term Loan",
        status=DealLifecycleStatus.READY_FOR_UNDERWRITING,
        source_documents=ingestion_result.normalized_source_documents,
        registered_document_ids=ingestion_result.registered_document_ids,
        received_at=now,
        updated_at=now,
        extensions={
            "sector": "Commercial Services",
            "geography": "US",
            "reporting_period": "LTM",
            "measurement_date": "2026-03-27",
            "currency": "USD",
        },
    )
    service = AgentOrchestrationService(
        config=load_application_config(),
        document_repository=document_repository,
        retrieval_service=RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository)),
    )

    execution = service.execute_underwriting_agents(
        deal=deal,
        workflow_id="workflow_orch_integration_001",
        request_id="req_orch_integration_001",
        idempotency_key="creditflow:test:req_orch_integration_001",
    )
    response = execution.response

    assert response.payload.financial_metrics is not None
    assert response.payload.covenant_compliance is not None
    assert response.payload.industry_risk is not None
    assert response.payload.critic_assessment is not None
    assert response.payload.agent_execution_order == [
        "financial_analyst",
        "covenant_compliance",
        "industry_risk",
        "critic_qa",
    ]
    assert response.payload.financial_metrics.leverage_ratio.value == 3.2
    assert response.payload.critic_assessment.issues_detected == []
    assert execution.extracted_outputs
    assert execution.extracted_outputs[0].citations
    assert 0.0 <= response.confidence_score <= 1.0
