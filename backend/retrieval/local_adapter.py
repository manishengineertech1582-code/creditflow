"""Local citation-aware retrieval adapter over normalized stored documents."""

from __future__ import annotations

import re
import logging
from dataclasses import dataclass

from backend.common.logging import get_logger, log_event
from backend.retrieval.models import CitationReference, RetrievedEvidence, RetrievalQuery, RetrievalResponse
from backend.retrieval.service import RetrievalAdapter
from backend.storage.document_repository import DocumentRepository

_STOP_WORDS = {"and", "or", "the", "for", "with", "to", "of", "in", "on", "a", "an"}
logger = get_logger(__name__)


@dataclass(slots=True)
class LocalRetrievalAdapter(RetrievalAdapter):
    """Deterministic local retrieval over normalized document sections."""

    document_repository: DocumentRepository

    def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        documents = self.document_repository.filter_documents(
            deal_id=query.deal_id,
            company_names=query.metadata_filter.company_names,
            document_types=query.metadata_filter.document_types,
            filing_date_from=query.metadata_filter.filing_date_from,
            filing_date_to=query.metadata_filter.filing_date_to,
            document_ids=query.metadata_filter.document_ids,
        )
        query_terms = self._tokenize(query.query)
        log_event(
            logger,
            logging.INFO,
            "retrieval_started",
            request_id=query.request_id,
            deal_id=query.deal_id,
            query=query.query,
            document_count=len(documents),
            top_k=query.top_k,
        )
        evidence_results: list[RetrievedEvidence] = []
        for document in documents:
            for section in document.sections:
                matched_terms = sorted(
                    term for term in query_terms if term in self._tokenize(f"{section.title or ''} {section.text} {document.file_name}")
                )
                if not matched_terms:
                    continue
                base_score = 0.18 + min(0.45, len(matched_terms) * 0.12)
                length_bonus = min(0.08, len(section.page_refs) * 0.02)
                score = round(min(0.99, base_score + length_bonus), 4)
                evidence_results.append(
                    RetrievedEvidence(
                        citation=CitationReference(
                            citation_id=section.citation.citation_id,
                            document_id=document.document_id,
                            document_type=document.document_type,
                            file_name=document.file_name,
                            section_id=section.section_id,
                            page_number=section.page_refs[0] if section.page_refs else None,
                            excerpt=section.text[:180],
                            company_name=document.company_name,
                            filing_date=document.filing_date,
                            extraction_method=section.extraction_method,
                            ocr_used=section.ocr_used,
                            confidence=section.confidence,
                            metadata=dict(section.metadata),
                        ),
                        score=score,
                        snippet=section.text[:220],
                        matched_terms=matched_terms,
                        metadata={
                            "section_type": section.section_type,
                            "company_name": document.company_name,
                            "document_type": document.document_type.value,
                        },
                    )
                )
        ranked_results = sorted(
            evidence_results,
            key=lambda item: (item.score, item.citation.document_id, item.citation.section_id or ""),
            reverse=True,
        )[: query.top_k]
        log_event(
            logger,
            logging.INFO,
            "retrieval_hits",
            request_id=query.request_id,
            deal_id=query.deal_id,
            query=query.query,
            result_count=len(ranked_results),
            citation_ids=[result.citation.citation_id for result in ranked_results],
            source_document_ids=list(dict.fromkeys(result.citation.document_id for result in ranked_results)),
            page_coverage=sorted(
                {
                    result.citation.page_number
                    for result in ranked_results
                    if result.citation.page_number is not None
                }
            ),
        )
        return RetrievalResponse(
            request_id=query.request_id,
            deal_id=query.deal_id,
            query=query.query,
            results=ranked_results,
        )

    def healthcheck(self) -> dict[str, str]:
        return {"status": "available", "backend": "local_retrieval_adapter"}

    def _tokenize(self, text: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9_]+", text.lower())
            if token and token not in _STOP_WORDS
        }
