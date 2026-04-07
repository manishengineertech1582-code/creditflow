"""Service layer for document registration and normalization."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from backend.common.exceptions import ConflictError, ContractValidationError, ExtractionError
from backend.common.enums import DocumentLifecycleStatus
from backend.common.ids import new_prefixed_id
from backend.common.logging import get_logger, log_event
from backend.common.time import utc_now
from backend.ingestion.models import (
    DocumentRegistrationRequest,
    DocumentRegistrationResult,
    UploadedDocumentRegistrationRequest,
    UploadedDocumentRegistrationResult,
)
from backend.ingestion.pipeline import DocumentNormalizationPipeline
from backend.storage.document_repository import DocumentRepository
from backend.ingestion.upload_store import UploadedObjectStore
from backend.storage.models import (
    StoredArtifactCitation,
    StoredDocumentRecord,
    StoredDocumentSection,
    StoredUploadedObjectRecord,
)
from backend.storage.uploaded_object_repository import UploadedObjectRepository

logger = get_logger(__name__)


@dataclass(slots=True)
class DocumentIngestionService:
    """Normalize source documents and register them in local development storage."""

    pipeline: DocumentNormalizationPipeline
    document_repository: DocumentRepository
    uploaded_object_repository: UploadedObjectRepository | None = None
    uploaded_object_store: UploadedObjectStore | None = None

    def register_documents(
        self,
        request: DocumentRegistrationRequest | dict[str, object],
    ) -> DocumentRegistrationResult:
        """Normalize and persist all documents supplied with a deal intake request."""

        validated_request = DocumentRegistrationRequest.model_validate(request)
        log_event(
            logger,
            logging.INFO,
            "document_registration_started",
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            document_count=len(validated_request.source_documents),
        )
        normalized_documents = [
            self.pipeline.normalize_document(
                deal_id=validated_request.deal_id,
                borrower_id=validated_request.borrower_id,
                source_document=source_document,
            )
            for source_document in validated_request.source_documents
        ]
        stored_documents: list[StoredDocumentRecord] = []
        now = utc_now()
        for normalized_document in normalized_documents:
            existing = self.document_repository.get(normalized_document.document_id)
            if existing is not None:
                raise ConflictError(
                    f"Document '{normalized_document.document_id}' is already registered in development storage."
                )
            self._assert_grounded_sections(normalized_document)
            stored_documents.append(
                self.document_repository.save(
                    StoredDocumentRecord(
                        document_id=normalized_document.document_id,
                        deal_id=validated_request.deal_id,
                        borrower_id=validated_request.borrower_id,
                        status=DocumentLifecycleStatus.NORMALIZED,
                        document_type=normalized_document.document_type,
                        document_version=normalized_document.document_version,
                        file_name=normalized_document.file_name,
                        parser_strategy=normalized_document.parser_strategy,
                        company_name=normalized_document.company_name,
                        filing_date=normalized_document.filing_date,
                        registered_at=now,
                        updated_at=now,
                        source_ref=normalized_document.source_ref,
                        raw_text=normalized_document.raw_text,
                        sections=[
                            StoredDocumentSection(
                                section_id=section.section_id,
                                title=section.title,
                                text=section.text,
                                source_document=section.source_document,
                                page_number=section.page_number,
                                document_type=section.document_type,
                                company_name=section.company_name,
                                page_refs=section.page_refs,
                                section_type=section.section_type,
                                citation=StoredArtifactCitation(
                                    citation_id=section.citation_id,
                                    document_id=normalized_document.document_id,
                                    document_type=normalized_document.document_type,
                                    file_name=normalized_document.file_name,
                                    section_id=section.section_id,
                                    page_number=section.page_refs[0] if section.page_refs else None,
                                    excerpt=section.text[:180],
                                    company_name=normalized_document.company_name,
                                    filing_date=normalized_document.filing_date,
                                    extraction_method=section.extraction_method,
                                    ocr_used=section.ocr_used,
                                    confidence=section.confidence,
                                    metadata=dict(section.metadata),
                                ),
                                source_file=section.source_file,
                                extraction_method=section.extraction_method,
                                ocr_used=section.ocr_used,
                                confidence=section.confidence,
                                metadata=dict(section.metadata),
                            )
                            for section in normalized_document.sections
                        ],
                        metadata=dict(normalized_document.metadata),
                    )
                )
            )
        if not stored_documents:
            raise ExtractionError(
                f"Document registration for deal '{validated_request.deal_id}' produced no normalized documents."
            )
        log_event(
            logger,
            logging.INFO,
            "chunks_created",
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            chunk_count=sum(len(document.sections) for document in stored_documents),
            document_count=len(stored_documents),
        )

        return DocumentRegistrationResult(
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            normalized_source_documents=[document.source_ref for document in stored_documents],
            registered_document_ids=[document.document_id for document in stored_documents],
        )

    def register_uploaded_document(
        self,
        request: UploadedDocumentRegistrationRequest | dict[str, object],
    ) -> UploadedDocumentRegistrationResult:
        """Persist an uploaded object, normalize it, and register it as a deal document."""

        if self.uploaded_object_repository is None or self.uploaded_object_store is None:
            raise ConflictError("Uploaded-document ingestion is not configured for the current runtime.")

        validated_request = UploadedDocumentRegistrationRequest.model_validate(request)
        if not validated_request.file_bytes:
            raise ContractValidationError("Uploaded document is empty.")
        log_event(
            logger,
            logging.INFO,
            "uploaded_document_registration_started",
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            source_file=validated_request.file_name,
            document_type=validated_request.document_type.value,
        )
        uploaded_object = self.uploaded_object_store.store(
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            file_name=validated_request.file_name,
            content_type=validated_request.content_type,
            file_bytes=validated_request.file_bytes,
            uploaded_by=validated_request.uploaded_by,
        )
        stored_uploaded_object = self.uploaded_object_repository.save(uploaded_object)
        document_id = validated_request.document_id or new_prefixed_id("doc")
        source_document = self._build_uploaded_source_document(validated_request, stored_uploaded_object, document_id)
        registration_result = self.register_documents(
            DocumentRegistrationRequest(
                deal_id=validated_request.deal_id,
                borrower_id=validated_request.borrower_id,
                source_documents=[source_document],
            )
        )
        normalized_document = self.document_repository.get(document_id)
        if normalized_document is None:
            raise ConflictError(f"Uploaded document '{document_id}' failed to persist after normalization.")
        updated_document = self.document_repository.update(
            normalized_document.model_copy(
                update={
                    "uploaded_object_id": stored_uploaded_object.object_id,
                    "storage_uri": stored_uploaded_object.storage_uri,
                    "content_type": stored_uploaded_object.content_type,
                },
                deep=True,
            )
        )
        self.uploaded_object_repository.save(
            stored_uploaded_object.model_copy(update={"document_id": updated_document.document_id}, deep=True)
        )
        log_event(
            logger,
            logging.INFO,
            "uploaded_document_registration_completed",
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            document_id=updated_document.document_id,
            source_file=validated_request.file_name,
            chunk_count=len(updated_document.sections),
        )
        return UploadedDocumentRegistrationResult(
            deal_id=validated_request.deal_id,
            borrower_id=validated_request.borrower_id,
            document_id=updated_document.document_id,
            uploaded_object_id=stored_uploaded_object.object_id,
            normalized_source_document=registration_result.normalized_source_documents[0],
        )

    def healthcheck(self) -> dict[str, str]:
        """Expose health information for the ingestion boundary."""

        health = self.pipeline.healthcheck()
        if self.uploaded_object_store is not None:
            health["upload_store"] = self.uploaded_object_store.healthcheck()["status"]
        return health

    def _build_uploaded_source_document(
        self,
        request: UploadedDocumentRegistrationRequest,
        uploaded_object: StoredUploadedObjectRecord,
        document_id: str,
    ):
        from backend.schemas.common import SourceDocumentRef

        extensions = {
            **request.extensions,
            "uploaded_object_id": uploaded_object.object_id,
            "storage_uri": uploaded_object.storage_uri,
            "content_type": uploaded_object.content_type,
            "extraction_method": uploaded_object.extraction_method,
            "ocr_used": uploaded_object.ocr_used,
        }
        if uploaded_object.extracted_text:
            extensions["text_content"] = uploaded_object.extracted_text
        if uploaded_object.extracted_pages:
            extensions["extracted_pages"] = [
                page.model_dump(mode="json") for page in uploaded_object.extracted_pages
            ]
        if uploaded_object.metadata:
            extensions["extraction_metadata"] = dict(uploaded_object.metadata)
        return SourceDocumentRef(
            document_id=document_id,
            document_type=request.document_type,
            document_version=request.document_version,
            file_name=request.file_name,
            section_refs=[],
            page_refs=[],
            extensions=extensions,
        )

    def _assert_grounded_sections(self, normalized_document) -> None:
        for section in normalized_document.sections:
            missing_fields: list[str] = []
            if not section.text.strip():
                missing_fields.append("text")
            if not section.source_document:
                missing_fields.append("source_document")
            if section.page_number is None:
                missing_fields.append("page_number")
            if section.document_type is None:
                missing_fields.append("document_type")
            if not section.title:
                missing_fields.append("title")
            if not section.extraction_method:
                missing_fields.append("extraction_method")
            if missing_fields:
                raise ExtractionError(
                    f"Document '{normalized_document.document_id}' produced a chunk without required metadata: {missing_fields}."
                )
