"""Shared fixtures for unit tests across foundation and runtime phases."""

from __future__ import annotations

import pytest

from agents.covenant_compliance import CovenantComplianceAgent, CovenantComplianceAgentRequest
from agents.critic_qa import CriticQAAgent
from agents.financial_analyst import FinancialAnalystAgent, FinancialAnalystAgentRequest
from agents.industry_risk import IndustryRiskAgent
from agents.orchestrator import OrchestratorAgent
from agents.tools import DocumentParserTool, FinancialCalculatorTool, MarketDataTool, RetrievalTool
from backend.common.constants import DEFAULT_CURRENCY
from backend.common.enums import DocumentType
from backend.ingestion import DocumentIngestionService, DocumentRegistrationRequest, LocalDocumentNormalizationPipeline
from backend.retrieval import LocalRetrievalAdapter, RetrievalService
from backend.schemas.common import ProcessingMetadata, SourceDocumentRef
from backend.schemas.financial import FinancialMetricsPayload
from backend.storage import DocumentRepository, InMemoryStorageAdapter


@pytest.fixture
def source_document_payload() -> dict[str, object]:
    """Return a canonical source-document payload for schema tests."""

    return {
        "document_id": "doc_001",
        "document_type": "credit_agreement",
        "document_version": "v1",
        "file_name": "credit_agreement.pdf",
        "section_refs": ["section_1"],
        "page_refs": [3],
        "extensions": {
            "company_name": "Acme Corp",
            "filing_date": "2026-03-27",
            "sections": [
                {
                    "section_id": "financial_snapshot",
                    "title": "Financial Snapshot",
                    "text": (
                        "Revenue 200.0 EBITDA 62.5 Total Debt 200.0 "
                        "Interest Expense 10.0 Scheduled Principal 10.0 Liquidity 30.0"
                    ),
                    "page_refs": [3],
                },
                {
                    "section_id": "covenant_grid",
                    "title": "Covenant Grid",
                    "text": "Maximum leverage 4.50 Minimum DSCR 1.20",
                    "page_refs": [4],
                },
                {
                    "section_id": "industry_context",
                    "title": "Industry Context",
                    "text": "Commercial Services sector shows stable demand and moderate pricing pressure.",
                    "page_refs": [5],
                },
            ],
        },
    }


@pytest.fixture
def processing_metadata_payload() -> dict[str, object]:
    """Return canonical processing metadata for request and response tests."""

    return {
        "request_id": "req_001",
        "idempotency_key": "creditflow:default:req_001",
        "workflow_id": "workflow_001",
        "trace_id": "trace_001",
        "attempt": 1,
        "max_attempts": 3,
        "tags": ["phase1", "unit-test"],
    }


@pytest.fixture
def source_document_ref(source_document_payload: dict[str, object]) -> SourceDocumentRef:
    """Return a typed source-document reference for unit tests."""

    return SourceDocumentRef.model_validate(source_document_payload)


@pytest.fixture
def supplemental_source_document_ref() -> SourceDocumentRef:
    """Return an additional typed source document for retrieval and orchestration tests."""

    return SourceDocumentRef(
        document_id="doc_market_001",
        document_type=DocumentType.MARKET_REPORT,
        document_version="v1",
        file_name="market_report.pdf",
        section_refs=["market_section"],
        page_refs=[9],
        extensions={
            "company_name": "Acme Corp",
            "filing_date": "2026-03-20",
            "sections": [
                {
                    "section_id": "market_section",
                    "title": "Market Outlook",
                    "text": "Commercial Services demand remains resilient while margin pressure remains elevated.",
                    "page_refs": [9],
                }
            ],
        },
    )


@pytest.fixture
def source_documents(
    source_document_ref: SourceDocumentRef,
    supplemental_source_document_ref: SourceDocumentRef,
) -> list[SourceDocumentRef]:
    """Return a small typed document set used across unit tests."""

    return [source_document_ref, supplemental_source_document_ref]


@pytest.fixture
def storage_adapter() -> InMemoryStorageAdapter:
    """Return a fresh in-memory storage adapter for unit tests."""

    return InMemoryStorageAdapter()


@pytest.fixture
def document_repository(storage_adapter: InMemoryStorageAdapter) -> DocumentRepository:
    """Return the document repository backed by in-memory storage."""

    return DocumentRepository(storage=storage_adapter)


@pytest.fixture
def document_ingestion_service(document_repository: DocumentRepository) -> DocumentIngestionService:
    """Return the document ingestion service with the local normalization pipeline."""

    return DocumentIngestionService(
        pipeline=LocalDocumentNormalizationPipeline(),
        document_repository=document_repository,
    )


@pytest.fixture
def ingested_documents(
    document_ingestion_service: DocumentIngestionService,
    source_documents: list[SourceDocumentRef],
) -> list[SourceDocumentRef]:
    """Register unit-test documents into storage and return normalized source references."""

    result = document_ingestion_service.register_documents(
        DocumentRegistrationRequest(
            deal_id="deal_unit_001",
            borrower_id="borrower_unit_001",
            source_documents=source_documents,
        )
    )
    return result.normalized_source_documents


@pytest.fixture
def processing_metadata(processing_metadata_payload: dict[str, object]) -> ProcessingMetadata:
    """Return typed processing metadata for unit tests."""

    return ProcessingMetadata.model_validate(processing_metadata_payload)


@pytest.fixture
def retrieval_service(document_repository: DocumentRepository, ingested_documents: list[SourceDocumentRef]) -> RetrievalService:
    """Return the retrieval service backed by normalized stored documents."""

    _ = ingested_documents
    return RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository))


@pytest.fixture
def document_parser_tool(document_repository: DocumentRepository, ingested_documents: list[SourceDocumentRef]) -> DocumentParserTool:
    """Return the document parser tool backed by ingested documents."""

    _ = ingested_documents
    return DocumentParserTool(document_repository=document_repository)


@pytest.fixture
def retrieval_tool(retrieval_service: RetrievalService, ingested_documents: list[SourceDocumentRef]) -> RetrievalTool:
    """Return the retrieval tool backed by the retrieval service."""

    _ = ingested_documents
    return RetrievalTool(
        retrieval_service=retrieval_service,
        deal_id="deal_unit_001",
        borrower_id="borrower_unit_001",
    )


@pytest.fixture
def financial_calculator_tool() -> FinancialCalculatorTool:
    """Return the deterministic financial calculator tool."""

    return FinancialCalculatorTool()


@pytest.fixture
def market_data_tool() -> MarketDataTool:
    """Return the deterministic market data tool."""

    return MarketDataTool()


@pytest.fixture
def financial_analyst_agent(
    document_parser_tool: DocumentParserTool,
    financial_calculator_tool: FinancialCalculatorTool,
) -> FinancialAnalystAgent:
    """Return the financial analyst agent wired with deterministic tools."""

    return FinancialAnalystAgent(
        document_parser_tool=document_parser_tool,
        financial_calculator_tool=financial_calculator_tool,
    )


@pytest.fixture
def covenant_compliance_agent(
    document_parser_tool: DocumentParserTool,
    retrieval_tool: RetrievalTool,
    financial_calculator_tool: FinancialCalculatorTool,
) -> CovenantComplianceAgent:
    """Return the covenant compliance agent wired with deterministic tools."""

    return CovenantComplianceAgent(
        document_parser_tool=document_parser_tool,
        retrieval_tool=retrieval_tool,
        financial_calculator_tool=financial_calculator_tool,
    )


@pytest.fixture
def industry_risk_agent(
    retrieval_tool: RetrievalTool,
    market_data_tool: MarketDataTool,
    financial_calculator_tool: FinancialCalculatorTool,
) -> IndustryRiskAgent:
    """Return the industry risk agent wired with deterministic tools."""

    return IndustryRiskAgent(
        retrieval_tool=retrieval_tool,
        market_data_tool=market_data_tool,
        financial_calculator_tool=financial_calculator_tool,
    )


@pytest.fixture
def critic_qa_agent(retrieval_tool: RetrievalTool) -> CriticQAAgent:
    """Return the critic QA agent wired with deterministic tools."""

    return CriticQAAgent(retrieval_tool=retrieval_tool)


@pytest.fixture
def orchestrator_agent(
    financial_analyst_agent: FinancialAnalystAgent,
    covenant_compliance_agent: CovenantComplianceAgent,
    industry_risk_agent: IndustryRiskAgent,
    critic_qa_agent: CriticQAAgent,
) -> OrchestratorAgent:
    """Return the orchestrator agent with all specialist agents registered."""

    return OrchestratorAgent(
        financial_analyst_agent=financial_analyst_agent,
        covenant_compliance_agent=covenant_compliance_agent,
        industry_risk_agent=industry_risk_agent,
        critic_qa_agent=critic_qa_agent,
    )


@pytest.fixture
def financial_metrics_payload(
    financial_analyst_agent: FinancialAnalystAgent,
    source_document_ref: SourceDocumentRef,
    processing_metadata: ProcessingMetadata,
) -> FinancialMetricsPayload:
    """Return deterministic financial metrics generated by the financial analyst agent."""

    request = FinancialAnalystAgentRequest(
        request_id="req_financial_fixture",
        agent_name="financial_analyst",
        source_documents=[source_document_ref],
        processing_metadata=processing_metadata.model_copy(
            update={
                "request_id": "req_financial_fixture",
                "idempotency_key": "creditflow:test:req_financial_fixture",
                "workflow_id": "workflow_fixture",
                "trace_id": "trace_financial_fixture",
            },
            deep=True,
        ),
        borrower_id="borrower_fixture_001",
        reporting_period="LTM",
        currency=DEFAULT_CURRENCY,
    )
    validated_request = financial_analyst_agent.validate_input(request)
    plan = financial_analyst_agent.plan(validated_request)
    raw_output = financial_analyst_agent.run(validated_request, plan)
    return financial_analyst_agent.postprocess(raw_output, validated_request).payload
