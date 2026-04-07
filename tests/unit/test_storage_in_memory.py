"""Unit tests for the in-memory development storage adapter."""

from __future__ import annotations

from backend.common.enums import DealLifecycleStatus, DocumentLifecycleStatus, MemoStatus, WorkflowStatus
from backend.schemas.common import SourceDocumentRef
from backend.schemas.memo import CreditMemoPayload, MemoSection
from backend.schemas.orchestration import OrchestrationPayload
from backend.storage.in_memory import InMemoryStorageAdapter
from backend.storage.models import (
    StoredArtifactCitation,
    StoredDealRecord,
    StoredDocumentRecord,
    StoredDocumentSection,
    StoredExtractedOutputRecord,
    StoredMemoRecord,
    StoredWorkflowRecord,
)


def _source_document() -> SourceDocumentRef:
    return SourceDocumentRef(
        document_id="doc_storage_001",
        document_type="credit_agreement",
        document_version="v1",
        file_name="credit_agreement.pdf",
        section_refs=["section_1"],
        page_refs=[2],
    )


def _memo_section(section_id: str, title: str) -> MemoSection:
    return MemoSection(
        section_id=section_id,
        title=title,
        summary=f"Summary for {title}.",
        bullet_points=[f"Point for {title}."],
        citations=[],
        confidence_score=0.5,
    )


def _memo_payload() -> CreditMemoPayload:
    return CreditMemoPayload(
        memo_id="memo_storage_001",
        deal_summary=_memo_section("deal_summary", "Deal Summary"),
        borrower_overview=_memo_section("borrower_overview", "Borrower Overview"),
        financial_analysis_section=_memo_section("financial_analysis", "Financial Analysis"),
        covenant_section=_memo_section("covenant", "Covenant"),
        industry_risk_section=_memo_section("industry_risk", "Industry Risk"),
        key_risks_section=_memo_section("key_risks", "Key Risks"),
        mitigants_section=_memo_section("mitigants", "Mitigants"),
        recommendation="Proceed to analyst review. The current package contains citation-backed financial and covenant evidence.",
        risk_rating_recommendation="UNRATED",
    )


def test_in_memory_storage_round_trips_deal_workflow_and_memo() -> None:
    storage = InMemoryStorageAdapter()
    document = StoredDocumentRecord(
        document_id="doc_storage_001",
        deal_id="deal_storage_001",
        borrower_id="borrower_storage_001",
        status=DocumentLifecycleStatus.NORMALIZED,
        document_type="credit_agreement",
        document_version="v1",
        file_name="credit_agreement.pdf",
        parser_strategy="local_structured_v1",
        source_ref=_source_document(),
        raw_text="revenue=200.0; ebitda=62.5",
        sections=[
            StoredDocumentSection(
                section_id="financial_snapshot",
                title="Financial Snapshot",
                text="revenue=200.0; ebitda=62.5",
                page_refs=[2],
                section_type="financial",
                citation=StoredArtifactCitation(
                    citation_id="cite::doc_storage_001::financial_snapshot::p2",
                    document_id="doc_storage_001",
                    document_type="credit_agreement",
                    file_name="credit_agreement.pdf",
                    section_id="financial_snapshot",
                    page_number=2,
                    excerpt="revenue=200.0; ebitda=62.5",
                    extraction_method="provided_section_payload",
                    confidence=1.0,
                ),
                source_file="credit_agreement.pdf",
                extraction_method="provided_section_payload",
                confidence=1.0,
            )
        ],
    )
    deal = StoredDealRecord(
        deal_id="deal_storage_001",
        borrower_id="borrower_storage_001",
        deal_name="Storage Test Deal",
        status=DealLifecycleStatus.READY_FOR_UNDERWRITING,
        source_documents=[_source_document()],
        registered_document_ids=["doc_storage_001"],
    )
    workflow = StoredWorkflowRecord(
        workflow_id="workflow_storage_001",
        deal_id=deal.deal_id,
        borrower_id=deal.borrower_id,
        request_id="req_storage_001",
        idempotency_key="creditflow:underwriting:req_storage_001",
        status=WorkflowStatus.COMPLETED,
        requested_agents=["financial_analyst"],
        requested_outputs=["credit_memo"],
        orchestration=OrchestrationPayload(
            workflow_id="workflow_storage_001",
            steps=[],
            required_artifacts=["credit_memo"],
            next_action="Analyst review.",
        ),
        source_document_ids=["doc_storage_001"],
        extracted_output_ids=["artifact_storage_001"],
        memo_id="memo_storage_001",
    )
    extracted_output = StoredExtractedOutputRecord(
        artifact_id="artifact_storage_001",
        workflow_id=workflow.workflow_id,
        deal_id=deal.deal_id,
        borrower_id=deal.borrower_id,
        agent_name="financial_analyst",
        artifact_type="financial_metrics",
        payload={"revenue": 200.0},
        citations=[document.sections[0].citation],
    )
    memo = StoredMemoRecord(
        memo_id="memo_storage_001",
        workflow_id=workflow.workflow_id,
        deal_id=deal.deal_id,
        borrower_id=deal.borrower_id,
        source_document_ids=["doc_storage_001"],
        status=MemoStatus.DRAFT,
        payload=_memo_payload(),
    )

    stored_document = storage.save_document(document)
    stored_deal = storage.save_deal(deal)
    stored_workflow = storage.save_workflow(workflow)
    stored_extracted_output = storage.save_extracted_output(extracted_output)
    stored_memo = storage.save_memo(memo)

    assert storage.healthcheck()["backend"] == "in_memory"
    assert storage.get_document(stored_document.document_id) == stored_document
    assert storage.list_documents(deal_id=deal.deal_id) == [stored_document]
    assert storage.get_deal(stored_deal.deal_id) == stored_deal
    assert storage.get_workflow(stored_workflow.workflow_id) == stored_workflow
    assert storage.get_extracted_output(stored_extracted_output.artifact_id) == stored_extracted_output
    assert storage.list_extracted_outputs(workflow_id=workflow.workflow_id) == [stored_extracted_output]
    assert storage.get_memo(stored_memo.memo_id) == stored_memo
    assert storage.get_deal(stored_deal.deal_id) is not stored_deal
