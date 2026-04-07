"""Repository wrapper for persisted document records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from backend.storage.base import StorageAdapter
from backend.storage.models import StoredArtifactCitation, StoredDocumentRecord


@dataclass(slots=True)
class DocumentRepository:
    """Encapsulate document persistence and document-scoped lookup helpers."""

    storage: StorageAdapter

    def save(self, document: StoredDocumentRecord) -> StoredDocumentRecord:
        """Persist a normalized document record."""

        return self.storage.save_document(document)

    def get(self, document_id: str) -> StoredDocumentRecord | None:
        """Fetch a single normalized document by identifier."""

        return self.storage.get_document(document_id)

    def list_for_deal(self, deal_id: str) -> list[StoredDocumentRecord]:
        """Return all normalized documents registered to a deal."""

        return self.storage.list_documents(deal_id=deal_id)

    def filter_documents(
        self,
        *,
        deal_id: str,
        company_names: list[str] | None = None,
        document_types: list[object] | None = None,
        filing_date_from: date | None = None,
        filing_date_to: date | None = None,
        document_ids: list[str] | None = None,
    ) -> list[StoredDocumentRecord]:
        """Return normalized deal documents filtered by common retrieval metadata."""

        company_lookup = {name.lower() for name in company_names or []}
        allowed_ids = set(document_ids or [])
        allowed_types = {
            getattr(document_type, "value", str(document_type)).strip().lower()
            for document_type in document_types or []
        }
        documents = self.list_for_deal(deal_id)
        filtered: list[StoredDocumentRecord] = []
        for document in documents:
            if allowed_ids and document.document_id not in allowed_ids:
                continue
            if allowed_types and document.document_type.value.lower() not in allowed_types:
                continue
            if company_lookup and (document.company_name or "").lower() not in company_lookup:
                continue
            if filing_date_from is not None and (document.filing_date is None or document.filing_date < filing_date_from):
                continue
            if filing_date_to is not None and (document.filing_date is None or document.filing_date > filing_date_to):
                continue
            filtered.append(document)
        return filtered

    def update(self, document: StoredDocumentRecord) -> StoredDocumentRecord:
        """Persist an updated normalized document record."""

        return self.storage.save_document(document)

    def resolve_citation(self, citation_id: str) -> StoredArtifactCitation | None:
        """Resolve a citation identifier back to its structured citation record."""

        for document in self.storage.list_documents():
            for section in document.sections:
                if section.citation.citation_id == citation_id:
                    return section.citation.model_copy(deep=True)
        return None
