"""Typed models for citation-aware local retrieval."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import Field

from backend.common.enums import DocumentType
from backend.schemas.common import StrictModel
from backend.schemas.memo import MemoCitation


class RetrievalMetadataFilter(StrictModel):
    """Typed metadata filters supported by the retrieval layer."""

    document_ids: list[str] = Field(default_factory=list, description="Optional document identifiers to include.")
    company_names: list[str] = Field(default_factory=list, description="Optional company names to include.")
    document_types: list[DocumentType] = Field(
        default_factory=list,
        description="Optional document types to include.",
    )
    filing_date_from: date | None = Field(default=None, description="Optional inclusive lower filing-date bound.")
    filing_date_to: date | None = Field(default=None, description="Optional inclusive upper filing-date bound.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible metadata filter bag.",
    )


class CitationReference(StrictModel):
    """Citation-ready retrieval reference."""

    citation_id: str = Field(..., description="Stable citation identifier.")
    document_id: str = Field(..., description="Matched document identifier.")
    document_type: DocumentType = Field(..., description="Matched document type.")
    file_name: str = Field(..., description="Matched file name.")
    section_id: str | None = Field(default=None, description="Matched section identifier.")
    page_number: int | None = Field(default=None, ge=1, description="Matched page number when available.")
    excerpt: str = Field(..., description="Short excerpt used for citation rendering.")
    company_name: str | None = Field(default=None, description="Optional company or issuer metadata.")
    filing_date: date | None = Field(default=None, description="Optional filing or effective date.")
    extraction_method: str | None = Field(default=None, description="Extraction method used for the matched evidence.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to the matched evidence.")
    confidence: float | None = Field(default=None, ge=0.0, le=1.0, description="Extraction confidence for the matched evidence.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible citation metadata bag.",
    )

    def to_memo_citation(self) -> MemoCitation:
        """Convert the retrieval citation reference into a memo citation."""

        return MemoCitation(
            citation_id=self.citation_id,
            document_id=self.document_id,
            section_id=self.section_id,
            page_number=self.page_number,
            excerpt=self.excerpt,
            file_name=self.file_name,
            extraction_method=self.extraction_method,
            ocr_used=self.ocr_used,
            confidence=self.confidence,
        )


class RetrievedEvidence(StrictModel):
    """Single typed retrieval result returned by the local adapter."""

    citation: CitationReference = Field(..., description="Citation-ready evidence reference.")
    score: float = Field(..., ge=0.0, le=1.0, description="Normalized ranking score.")
    snippet: str = Field(..., description="Short matched snippet.")
    matched_terms: list[str] = Field(
        default_factory=list,
        description="Normalized query terms matched by the evidence.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible retrieval result metadata bag.",
    )


class RetrievalQuery(StrictModel):
    """Typed retrieval query executed against a retrieval adapter."""

    request_id: str = Field(..., description="Parent request identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str | None = Field(default=None, description="Optional borrower identifier.")
    query: str = Field(..., description="Evidence lookup query.")
    top_k: int = Field(default=10, ge=1, le=100, description="Maximum number of results to return.")
    metadata_filter: RetrievalMetadataFilter = Field(
        default_factory=RetrievalMetadataFilter,
        description="Optional metadata filters applied before ranking.",
    )


class RetrievalResponse(StrictModel):
    """Typed retrieval response returned by a retrieval adapter."""

    request_id: str = Field(..., description="Parent request identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    query: str = Field(..., description="Echoed retrieval query.")
    results: list[RetrievedEvidence] = Field(default_factory=list, description="Ranked evidence results.")
