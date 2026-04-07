"""Integration tests for critic consistency validation."""

from __future__ import annotations

from agents.covenant_compliance import CovenantComplianceAgent, CovenantComplianceAgentRequest
from agents.critic_qa import CriticQAAgent, CriticQAAgentRequest
from agents.financial_analyst import FinancialAnalystAgent, FinancialAnalystAgentRequest
from agents.industry_risk import IndustryRiskAgent, IndustryRiskAgentRequest
from agents.tools import DocumentParserTool, FinancialCalculatorTool, MarketDataTool, RetrievalTool
from backend.common.enums import CovenantStatus, DocumentType
from backend.common.time import utc_now
from backend.ingestion import DocumentIngestionService, DocumentRegistrationRequest, LocalDocumentNormalizationPipeline
from backend.retrieval import LocalRetrievalAdapter, RetrievalService
from backend.schemas.common import ProcessingMetadata, SourceDocumentRef
from backend.storage import DocumentRepository, InMemoryStorageAdapter


def test_critic_flags_financial_and_covenant_inconsistency() -> None:
    source_documents = [
        SourceDocumentRef(
            document_id="doc_critic_001",
            document_type=DocumentType.CREDIT_AGREEMENT,
            document_version="v1",
            file_name="credit_agreement.pdf",
            section_refs=["section_1"],
            page_refs=[4],
            extensions={
                "company_name": "Critic Corp",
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
            document_id="doc_critic_market_001",
            document_type=DocumentType.MARKET_REPORT,
            document_version="v1",
            file_name="market_report.pdf",
            section_refs=["section_2"],
            page_refs=[6],
            extensions={
                "company_name": "Critic Corp",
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
    storage = InMemoryStorageAdapter()
    document_repository = DocumentRepository(storage=storage)
    document_ingestion_service = DocumentIngestionService(
        pipeline=LocalDocumentNormalizationPipeline(),
        document_repository=document_repository,
    )
    registered_documents = document_ingestion_service.register_documents(
        DocumentRegistrationRequest(
            deal_id="deal_critic_integration_001",
            borrower_id="borrower_critic_001",
            source_documents=source_documents,
        )
    ).normalized_source_documents
    processing_metadata = ProcessingMetadata(
        request_id="req_critic_integration_001",
        idempotency_key="creditflow:test:req_critic_integration_001",
        workflow_id="workflow_critic_integration_001",
        trace_id="trace_critic_integration_001",
        tags=["phase4", "integration-test"],
    )
    document_parser_tool = DocumentParserTool(document_repository=document_repository)
    retrieval_tool = RetrievalTool(
        retrieval_service=RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository)),
        deal_id="deal_critic_integration_001",
        borrower_id="borrower_critic_001",
    )
    financial_calculator_tool = FinancialCalculatorTool()
    market_data_tool = MarketDataTool()

    financial_agent = FinancialAnalystAgent(
        document_parser_tool=document_parser_tool,
        financial_calculator_tool=financial_calculator_tool,
    )
    financial_request = FinancialAnalystAgentRequest(
        request_id="req_financial_critic_integration",
        agent_name="financial_analyst",
        source_documents=registered_documents,
        processing_metadata=processing_metadata.model_copy(
            update={"request_id": "req_financial_critic_integration"},
            deep=True,
        ),
        borrower_id="borrower_critic_001",
        reporting_period="LTM",
        currency="USD",
    )
    financial_payload = financial_agent.postprocess(
        financial_agent.run(financial_request, financial_agent.plan(financial_request)),
        financial_request,
    ).payload
    inconsistent_financial_payload = financial_payload.model_copy(
        update={
            "leverage_ratio": financial_payload.leverage_ratio.model_copy(update={"value": 5.1}, deep=True)
        },
        deep=True,
    )

    covenant_agent = CovenantComplianceAgent(
        document_parser_tool=document_parser_tool,
        retrieval_tool=retrieval_tool,
        financial_calculator_tool=financial_calculator_tool,
    )
    covenant_request = CovenantComplianceAgentRequest(
        request_id="req_covenant_critic_integration",
        agent_name="covenant_compliance",
        source_documents=registered_documents,
        processing_metadata=processing_metadata.model_copy(
            update={"request_id": "req_covenant_critic_integration"},
            deep=True,
        ),
        borrower_id="borrower_critic_001",
        agreement_id=source_documents[0].document_id,
        measurement_date=utc_now().date().isoformat(),
        financial_metrics=financial_payload,
    )
    covenant_payload = covenant_agent.postprocess(
        covenant_agent.run(covenant_request, covenant_agent.plan(covenant_request)),
        covenant_request,
    ).payload
    non_breach_covenant_payload = covenant_payload.model_copy(
        update={
            "covenant_results": [
                covenant_payload.covenant_results[0].model_copy(
                    update={"breach_flag": False, "status": CovenantStatus.COMPLIANT},
                    deep=True,
                ),
                covenant_payload.covenant_results[1],
            ]
        },
        deep=True,
    )

    industry_agent = IndustryRiskAgent(
        retrieval_tool=retrieval_tool,
        market_data_tool=market_data_tool,
        financial_calculator_tool=financial_calculator_tool,
    )
    industry_request = IndustryRiskAgentRequest(
        request_id="req_industry_critic_integration",
        agent_name="industry_risk",
        source_documents=registered_documents,
        processing_metadata=processing_metadata.model_copy(
            update={"request_id": "req_industry_critic_integration"},
            deep=True,
        ),
        borrower_id="borrower_critic_001",
        sector="Commercial Services",
        geography="US",
        benchmark_universe_id=None,
        financial_metrics=financial_payload,
    )
    industry_payload = industry_agent.postprocess(
        industry_agent.run(industry_request, industry_agent.plan(industry_request)),
        industry_request,
    ).payload

    critic_agent = CriticQAAgent(retrieval_tool=retrieval_tool)
    critic_request = CriticQAAgentRequest(
        request_id="req_critic_integration_001",
        agent_name="critic_qa",
        source_documents=registered_documents,
        processing_metadata=processing_metadata,
        workflow_id="workflow_critic_integration_001",
        artifact_ids=["financial_metrics", "covenant_compliance", "industry_risk"],
        financial_metrics=inconsistent_financial_payload,
        covenant_compliance=non_breach_covenant_payload,
        industry_risk=industry_payload,
    )

    critic_response = critic_agent.postprocess(
        critic_agent.run(critic_request, critic_agent.plan(critic_request)),
        critic_request,
    )

    assert critic_response.payload.inconsistencies == [
        "Financial leverage exceeds the local covenant threshold without a covenant breach."
    ]
    assert critic_response.payload.issues_detected[0].issue_id == "leverage_inconsistency"
    assert critic_response.payload.overall_confidence_adjustment < 0.0
