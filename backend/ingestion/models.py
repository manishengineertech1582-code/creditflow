"""Typed models for grounded document ingestion and normalization."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import Field

from backend.common.enums import DocumentType
from backend.schemas.common import SourceDocumentRef, StrictModel


class NormalizedDocumentSection(StrictModel):
    """Normalized section produced by the local ingestion pipeline."""

    section_id: str = Field(..., description="Stable normalized section identifier.")
    title: str | None = Field(default=None, description="Optional normalized section title.")
    text: str = Field(..., description="Normalized section text.")
    source_document: str = Field(..., description="Stable source document identifier backing the chunk.")
    page_number: int | None = Field(default=None, ge=1, description="Primary source page number for the chunk.")
    document_type: DocumentType = Field(..., description="Document type carried forward for retrieval and audit.")
    company_name: str | None = Field(default=None, description="Optional company or issuer metadata.")
    page_refs: list[int] = Field(default_factory=list, description="Source page references for the section.")
    section_type: str = Field(..., description="Normalized section category used by downstream systems.")
    citation_id: str = Field(..., description="Stable citation identifier for the section.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible metadata bag for the section.",
    )
    source_file: str = Field(..., description="Original source file backing the section.")
    extraction_method: str = Field(..., description="Method that produced the section text.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to the chunk text.")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence for the section.")


class ExtractedDocumentPage(StrictModel):
    """Single extracted page or sheet captured from an uploaded source document."""

    page_number: int = Field(..., ge=1, description="1-based page number or sheet index.")
    text: str = Field(..., description="Extracted text for the page or sheet.")
    source_file: str | None = Field(default=None, description="Source file backing the extracted page.")
    extraction_method: str | None = Field(default=None, description="Method used to extract the page text.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to this page record.")
    tables: list[list[list[str]]] = Field(
        default_factory=list,
        description="Optional extracted tabular data normalized as rows and cells.",
    )
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence for the page.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Page-level extraction metadata including source file and extraction method.",
    )


class ExtractedDocumentContent(StrictModel):
    """Structured extracted content persisted alongside uploaded objects."""

    extracted_text: str = Field(..., description="Aggregate extracted text for the entire document.")
    pages: list[ExtractedDocumentPage] = Field(
        default_factory=list,
        description="Per-page or per-sheet extracted content entries.",
    )
    extraction_method: str = Field(..., description="Primary extraction method used for the document.")
    ocr_used: bool = Field(default=False, description="Whether OCR was used for any part of the document.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible extraction metadata for audit and observability.",
    )


class NormalizedDocument(StrictModel):
    """Normalized document produced before persistence."""

    document_id: str = Field(..., description="Stable document identifier.")
    document_type: DocumentType = Field(..., description="Normalized document type label.")
    document_version: str = Field(..., description="Version or fingerprint for the source document.")
    file_name: str = Field(..., description="Original or normalized file name.")
    parser_strategy: str = Field(..., description="Named parser strategy used for normalization.")
    company_name: str | None = Field(default=None, description="Optional company or issuer metadata.")
    filing_date: date | None = Field(default=None, description="Optional filing or effective date.")
    raw_text: str = Field(..., description="Normalized raw text retained for retrieval and debugging.")
    sections: list[NormalizedDocumentSection] = Field(
        default_factory=list,
        description="Normalized sections derived from the source document.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible document metadata bag.",
    )
    source_ref: SourceDocumentRef = Field(..., description="Canonical source-document reference for the document.")


class DocumentRegistrationRequest(StrictModel):
    """Request for registering and normalizing source documents for a deal."""

    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    source_documents: list[SourceDocumentRef] = Field(
        default_factory=list,
        description="Source documents to normalize and register.",
    )


class DocumentRegistrationResult(StrictModel):
    """Result of document registration and normalization."""

    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    normalized_source_documents: list[SourceDocumentRef] = Field(
        default_factory=list,
        description="Normalized source-document references safe to persist on the deal record.",
    )
    registered_document_ids: list[str] = Field(
        default_factory=list,
        description="Stored document identifiers registered during ingestion.",
    )


class UploadedDocumentRegistrationRequest(StrictModel):
    """Request for registering an uploaded document object for a deal."""

    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    document_id: str | None = Field(default=None, description="Optional preassigned document identifier.")
    document_type: DocumentType = Field(..., description="Normalized document type label.")
    document_version: str = Field(..., description="Version or fingerprint for the uploaded document.")
    file_name: str = Field(..., description="Original uploaded file name.")
    content_type: str | None = Field(default=None, description="Reported content type for the upload.")
    file_bytes: bytes = Field(..., description="Uploaded file bytes.")
    uploaded_by: str | None = Field(default=None, description="Actor identifier that uploaded the file.")
    extensions: dict[str, Any] = Field(default_factory=dict, description="Forward-compatible upload metadata.")


class UploadedDocumentRegistrationResult(StrictModel):
    """Result of registering a real uploaded document object."""

    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    document_id: str = Field(..., description="Persisted document identifier created from the upload.")
    uploaded_object_id: str = Field(..., description="Persisted uploaded-object identifier.")
    normalized_source_document: SourceDocumentRef = Field(..., description="Normalized source-document reference.")
