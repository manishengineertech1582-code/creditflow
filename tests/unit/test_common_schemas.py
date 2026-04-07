"""Unit tests for shared common schemas and helper utilities."""

from __future__ import annotations

from backend.common.ids import new_idempotency_key, new_request_id, new_trace_id, new_workflow_id
from backend.common.time import ensure_utc, utc_now
from backend.common.utils import compact_list, deduplicate_preserve_order
from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, SourceDocumentRef


def test_source_document_ref_validates_document_type(source_document_payload: dict[str, object]) -> None:
    document = SourceDocumentRef.model_validate(source_document_payload)
    assert document.document_type.value == "credit_agreement"


def test_base_agent_request_and_response_validate(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    request = BaseAgentRequest(
        request_id="req_001",
        agent_name="financial_analyst",
        source_documents=[source_document_payload],
        processing_metadata=processing_metadata_payload,
    )
    response = BaseAgentResponse(
        request_id=request.request_id,
        agent_name=request.agent_name,
        source_documents=request.source_documents,
        processing_metadata=request.processing_metadata,
        warnings=[" warning_one ", "", "warning_two"],
    )
    assert response.warnings == ["warning_one", "warning_two"]


def test_identifier_helpers_emit_prefixed_values() -> None:
    assert new_request_id().startswith("req_")
    assert new_trace_id().startswith("trace_")
    assert new_workflow_id().startswith("workflow_")
    assert new_idempotency_key("creditflow", "req_123", "financial_analyst") == (
        "creditflow:financial_analyst:req_123"
    )


def test_time_and_normalization_helpers_are_utc_safe() -> None:
    timestamp = utc_now()
    assert timestamp.tzinfo is not None
    assert ensure_utc(timestamp).tzinfo is not None
    assert compact_list([" a ", "", "b "]) == ["a", "b"]
    assert deduplicate_preserve_order(["a", "b", "a", " ", "b", "c"]) == ["a", "b", "c"]
