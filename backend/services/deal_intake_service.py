"""Service layer for persisting incoming deal packets into development storage."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from backend.common.auth import get_authenticated_actor
from backend.common.enums import DealLifecycleStatus, DocumentType
from backend.common.exceptions import ConflictError, NotFoundError
from backend.common.ids import new_prefixed_id
from backend.common.logging import get_logger, log_event
from backend.common.time import utc_now
from backend.ingestion import (
    DocumentIngestionService,
    DocumentRegistrationRequest,
    UploadedDocumentRegistrationRequest,
    UploadedDocumentRegistrationResult,
)
from backend.schemas.common import SourceDocumentRef, StrictModel
from backend.storage.base import StorageAdapter
from backend.storage.models import StoredDealRecord

logger = get_logger(__name__)


class UploadedDealDocumentResult(StrictModel):
    """Structured result returned after uploading and registering a deal document."""

    deal: StoredDealRecord
    upload: UploadedDocumentRegistrationResult


@dataclass(slots=True)
class DealIntakeService:
    """Accepts typed deal intake data and persists normalized deal records."""

    storage: StorageAdapter
    document_ingestion_service: DocumentIngestionService

    def intake_deal(
        self,
        *,
        borrower_id: str,
        deal_name: str,
        source_documents: list[SourceDocumentRef],
        submitted_by: str | None = None,
        external_reference: str | None = None,
        deal_id: str | None = None,
        extensions: dict[str, object] | None = None,
    ) -> StoredDealRecord:
        resolved_deal_id = deal_id or new_prefixed_id("deal")
        existing = self.storage.get_deal(resolved_deal_id)
        if existing is not None:
            raise ConflictError(f"Deal already exists with id '{resolved_deal_id}'.")
        actor = get_authenticated_actor()
        log_event(
            logger,
            logging.INFO,
            "deal_intake_started",
            deal_id=resolved_deal_id,
            borrower_id=borrower_id,
            document_count=len(source_documents),
            actor_id=actor.actor_id if actor is not None else None,
        )

        normalized_documents: list[SourceDocumentRef] = []
        registered_document_ids: list[str] = []
        if source_documents:
            ingestion_result = self.document_ingestion_service.register_documents(
                DocumentRegistrationRequest(
                    deal_id=resolved_deal_id,
                    borrower_id=borrower_id,
                    source_documents=source_documents,
                )
            )
            normalized_documents = ingestion_result.normalized_source_documents
            registered_document_ids = ingestion_result.registered_document_ids
        now = utc_now()
        record = StoredDealRecord(
            deal_id=resolved_deal_id,
            borrower_id=borrower_id,
            deal_name=deal_name,
            status=DealLifecycleStatus.READY_FOR_UNDERWRITING if registered_document_ids else DealLifecycleStatus.RECEIVED,
            source_documents=normalized_documents,
            registered_document_ids=registered_document_ids,
            submitted_by=submitted_by or (actor.actor_id if actor is not None else None),
            external_reference=external_reference,
            received_at=now,
            updated_at=now,
            extensions=dict(extensions or {}),
        )
        stored = self.storage.save_deal(record)
        log_event(
            logger,
            logging.INFO,
            "deal_intake_completed",
            deal_id=stored.deal_id,
            borrower_id=stored.borrower_id,
            registered_document_count=len(stored.registered_document_ids),
        )
        return stored

    def get_deal(self, deal_id: str) -> StoredDealRecord:
        """Fetch a persisted deal record, raising NotFoundError if absent."""

        deal = self.storage.get_deal(deal_id)
        if deal is None:
            raise NotFoundError(f"Deal '{deal_id}' was not found.")
        return deal

    def upload_document(
        self,
        *,
        deal_id: str,
        document_type: DocumentType,
        document_version: str,
        file_name: str,
        content_type: str | None,
        file_bytes: bytes,
        uploaded_by: str,
        extensions: dict[str, object] | None = None,
    ) -> UploadedDealDocumentResult:
        """Register an uploaded document object against an existing deal."""

        deal = self.storage.get_deal(deal_id)
        if deal is None:
            raise NotFoundError(f"Deal '{deal_id}' was not found.")
        log_event(
            logger,
            logging.INFO,
            "deal_document_upload_started",
            deal_id=deal_id,
            file_name=file_name,
            document_type=document_type.value,
            uploaded_by=uploaded_by,
        )
        upload_result = self.document_ingestion_service.register_uploaded_document(
            UploadedDocumentRegistrationRequest(
                deal_id=deal.deal_id,
                borrower_id=deal.borrower_id,
                document_type=document_type,
                document_version=document_version,
                file_name=file_name,
                content_type=content_type,
                file_bytes=file_bytes,
                uploaded_by=uploaded_by,
                extensions=dict(extensions or {}),
            )
        )
        updated_deal = self.storage.save_deal(
            deal.model_copy(
                update={
                    "status": DealLifecycleStatus.READY_FOR_UNDERWRITING,
                    "source_documents": [*deal.source_documents, upload_result.normalized_source_document],
                    "registered_document_ids": [*deal.registered_document_ids, upload_result.document_id],
                    "uploaded_object_ids": [*deal.uploaded_object_ids, upload_result.uploaded_object_id],
                    "updated_at": utc_now(),
                },
                deep=True,
            )
        )
        log_event(
            logger,
            logging.INFO,
            "deal_document_upload_completed",
            deal_id=deal_id,
            document_id=upload_result.document_id,
            uploaded_object_id=upload_result.uploaded_object_id,
        )
        return UploadedDealDocumentResult(deal=updated_deal, upload=upload_result)
