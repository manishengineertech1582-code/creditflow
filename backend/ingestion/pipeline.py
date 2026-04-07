"""Grounded document normalization pipeline used during development ingestion."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from backend.common.exceptions import ExtractionError
from backend.common.ids import build_citation_id
from backend.common.logging import get_logger, log_event
from backend.ingestion.models import (
    ExtractedDocumentPage,
    NormalizedDocument,
    NormalizedDocumentSection,
)
from backend.schemas.common import SourceDocumentRef

logger = get_logger(__name__)


class DocumentNormalizationPipeline(ABC):
    """Abstract boundary for document normalization pipelines."""

    @abstractmethod
    def normalize_document(
        self,
        *,
        deal_id: str,
        borrower_id: str,
        source_document: SourceDocumentRef,
    ) -> NormalizedDocument:
        """Normalize a source document into persisted document-ready sections."""

    @abstractmethod
    def healthcheck(self) -> dict[str, str]:
        """Return a small health payload for runtime diagnostics."""


@dataclass(slots=True)
class LocalDocumentNormalizationPipeline(DocumentNormalizationPipeline):
    """Grounded local normalization pipeline for uploaded or pre-extracted source documents."""

    parser_strategy: str = "grounded_extraction_v2"

    def normalize_document(
        self,
        *,
        deal_id: str,
        borrower_id: str,
        source_document: SourceDocumentRef,
    ) -> NormalizedDocument:
        metadata = dict(source_document.extensions)
        company_name = self._string_value(metadata.get("company_name")) or borrower_id
        filing_date = self._date_value(metadata.get("filing_date"))
        section_payloads = metadata.get("sections")
        extracted_pages = self._resolve_extracted_pages(metadata.get("extracted_pages"))

        if isinstance(section_payloads, list) and section_payloads:
            sections = self._sections_from_payloads(source_document, section_payloads, company_name, filing_date)
        elif extracted_pages:
            sections = self._sections_from_extracted_pages(
                source_document=source_document,
                extracted_pages=extracted_pages,
                company_name=company_name,
                filing_date=filing_date,
            )
        else:
            raw_text = self._resolve_raw_text(source_document)
            sections = self._sections_from_plain_text(
                source_document=source_document,
                raw_text=raw_text,
                company_name=company_name,
                filing_date=filing_date,
                extraction_method=self._string_value(metadata.get("extraction_method")) or "direct_text",
            )

        if not sections:
            raise ExtractionError(
                f"Document '{source_document.file_name}' produced zero grounded sections and cannot be used for underwriting."
            )

        raw_text = "\n\n".join(section.text for section in sections).strip()
        if not raw_text:
            raise ExtractionError(
                f"Document '{source_document.file_name}' produced empty normalized text and cannot be used for underwriting."
            )

        normalized_ref = source_document.model_copy(
            update={
                "section_refs": [section.section_id for section in sections],
                "page_refs": sorted({page for section in sections for page in section.page_refs}) or source_document.page_refs,
                "extensions": {
                    **metadata,
                    "company_name": company_name,
                    "filing_date": filing_date.isoformat() if filing_date else None,
                    "parser_strategy": self.parser_strategy,
                    "ingested_section_count": len(sections),
                    "grounded": True,
                },
            },
            deep=True,
        )
        log_event(
            logger,
            logging.INFO,
            "document_normalized",
            deal_id=deal_id,
            borrower_id=borrower_id,
            document_id=source_document.document_id,
            source_file=source_document.file_name,
            parser_strategy=self.parser_strategy,
            chunk_count=len(sections),
        )
        return NormalizedDocument(
            document_id=source_document.document_id,
            document_type=source_document.document_type,
            document_version=source_document.document_version,
            file_name=source_document.file_name,
            parser_strategy=self.parser_strategy,
            company_name=company_name,
            filing_date=filing_date,
            raw_text=raw_text,
            sections=sections,
            metadata={
                "deal_id": deal_id,
                "borrower_id": borrower_id,
                "source_extension_keys": sorted(metadata.keys()),
                "grounded": True,
            },
            source_ref=normalized_ref,
        )

    def healthcheck(self) -> dict[str, str]:
        return {"status": "available", "parser_strategy": self.parser_strategy}

    def _sections_from_payloads(
        self,
        source_document: SourceDocumentRef,
        section_payloads: list[object],
        company_name: str,
        filing_date: date | None,
    ) -> list[NormalizedDocumentSection]:
        sections: list[NormalizedDocumentSection] = []
        for index, payload in enumerate(section_payloads, start=1):
            if not isinstance(payload, dict):
                continue
            text = self._string_value(payload.get("text"))
            if not text:
                continue
            title = self._string_value(payload.get("title")) or f"Provided Section {index}"
            page_refs = self._page_refs(payload.get("page_refs"), source_document.page_refs)
            section_type = self._infer_section_type(title=title, text=text)
            section_id = self._string_value(payload.get("section_id")) or f"{source_document.document_id}_{section_type}_{index}"
            section_metadata = dict(payload.get("metadata")) if isinstance(payload.get("metadata"), dict) else {}
            extraction_method = self._string_value(section_metadata.get("extraction_method")) or "provided_section_payload"
            confidence = self._float_value(section_metadata.get("confidence")) or 1.0
            citation_id = build_citation_id(source_document.document_id, section_id, page_refs[0] if page_refs else None)
            sections.append(
                NormalizedDocumentSection(
                    section_id=section_id,
                    title=title,
                    text=text,
                    source_document=source_document.document_id,
                    page_number=page_refs[0] if page_refs else None,
                    document_type=source_document.document_type,
                    company_name=company_name,
                    page_refs=page_refs,
                    section_type=section_type,
                    citation_id=citation_id,
                    source_file=source_document.file_name,
                    extraction_method=extraction_method,
                    ocr_used=bool(section_metadata.get("ocr_used", False)),
                    confidence=confidence,
                    metadata={
                        "company_name": company_name,
                        "filing_date": filing_date.isoformat() if filing_date else None,
                        "source_file": source_document.file_name,
                        "extraction_method": extraction_method,
                        "confidence": confidence,
                        "ocr_used": bool(section_metadata.get("ocr_used", False)),
                        "document_type": source_document.document_type.value,
                        "source_document": source_document.document_id,
                        "page_number": page_refs[0] if page_refs else None,
                        **section_metadata,
                    },
                )
            )
        if not sections:
            raise ExtractionError(
                f"Document '{source_document.file_name}' included section payloads, but none contained grounded text."
            )
        return sections

    def _sections_from_extracted_pages(
        self,
        *,
        source_document: SourceDocumentRef,
        extracted_pages: list[ExtractedDocumentPage],
        company_name: str,
        filing_date: date | None,
    ) -> list[NormalizedDocumentSection]:
        sections: list[NormalizedDocumentSection] = []
        for page in extracted_pages:
            text = page.text.strip()
            if not text:
                continue
            section_id = f"{source_document.document_id}_page_{page.page_number}"
            title = self._page_title(page)
            citation_id = build_citation_id(source_document.document_id, section_id, page.page_number)
            extraction_method = page.extraction_method or self._string_value(page.metadata.get("extraction_method")) or "unknown"
            sections.append(
                NormalizedDocumentSection(
                    section_id=section_id,
                    title=title,
                    text=text,
                    source_document=source_document.document_id,
                    page_number=page.page_number,
                    document_type=source_document.document_type,
                    company_name=company_name,
                    page_refs=[page.page_number],
                    section_type=self._infer_section_type(title=title, text=text),
                    citation_id=citation_id,
                    source_file=page.source_file or self._string_value(page.metadata.get("source_file")) or source_document.file_name,
                    extraction_method=extraction_method,
                    ocr_used=page.ocr_used,
                    confidence=page.confidence,
                    metadata={
                        "company_name": company_name,
                        "filing_date": filing_date.isoformat() if filing_date else None,
                        "source_file": page.source_file or self._string_value(page.metadata.get("source_file")) or source_document.file_name,
                        "extraction_method": extraction_method,
                        "confidence": page.confidence,
                        "ocr_used": page.ocr_used,
                        "document_type": source_document.document_type.value,
                        "source_document": source_document.document_id,
                        "page_number": page.page_number,
                        "tables": page.tables,
                        **page.metadata,
                    },
                )
            )
        if not sections:
            raise ExtractionError(
                f"Document '{source_document.file_name}' contained extracted pages, but none yielded grounded chunks."
            )
        return sections

    def _sections_from_plain_text(
        self,
        *,
        source_document: SourceDocumentRef,
        raw_text: str,
        company_name: str,
        filing_date: date | None,
        extraction_method: str,
    ) -> list[NormalizedDocumentSection]:
        text = raw_text.strip()
        if not text:
            raise ExtractionError(
                f"Document '{source_document.file_name}' did not include any real extracted text for normalization."
            )
        page_refs = self._page_refs(None, source_document.page_refs)
        section_id = f"{source_document.document_id}_text_1"
        citation_id = build_citation_id(source_document.document_id, section_id, page_refs[0] if page_refs else None)
        return [
            NormalizedDocumentSection(
                section_id=section_id,
                title="Extracted Text",
                text=text,
                source_document=source_document.document_id,
                page_number=page_refs[0] if page_refs else None,
                document_type=source_document.document_type,
                company_name=company_name,
                page_refs=page_refs,
                section_type=self._infer_section_type(title="Extracted Text", text=text),
                citation_id=citation_id,
                source_file=source_document.file_name,
                extraction_method=extraction_method,
                ocr_used=False,
                confidence=0.9,
                metadata={
                    "company_name": company_name,
                    "filing_date": filing_date.isoformat() if filing_date else None,
                    "source_file": source_document.file_name,
                    "extraction_method": extraction_method,
                    "confidence": 0.9,
                    "ocr_used": False,
                    "document_type": source_document.document_type.value,
                    "source_document": source_document.document_id,
                    "page_number": page_refs[0] if page_refs else None,
                },
            )
        ]

    def _resolve_extracted_pages(self, payload: object) -> list[ExtractedDocumentPage]:
        if not isinstance(payload, list):
            return []
        pages: list[ExtractedDocumentPage] = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            try:
                pages.append(ExtractedDocumentPage.model_validate(item))
            except Exception:
                continue
        return pages

    def _resolve_raw_text(self, source_document: SourceDocumentRef) -> str:
        extensions = source_document.extensions
        for key in ("text_content", "raw_text", "document_text"):
            candidate = self._string_value(extensions.get(key))
            if candidate:
                return candidate
        raise ExtractionError(
            f"Document '{source_document.file_name}' is missing extracted text and extracted pages; underwriting cannot continue."
        )

    def _infer_section_type(self, *, title: str, text: str) -> str:
        normalized = f"{title} {text}".lower()
        if any(token in normalized for token in ("revenue", "ebitda", "debt", "interest expense", "liquidity")):
            return "financial"
        if any(token in normalized for token in ("covenant", "leverage", "dscr", "debt service")):
            return "covenants"
        if any(token in normalized for token in ("sector", "market", "competition", "demand", "pricing", "inflation")):
            return "industry"
        return "page"

    def _page_title(self, page: ExtractedDocumentPage) -> str:
        sheet_name = self._string_value(page.metadata.get("sheet_name"))
        if sheet_name:
            return f"Sheet {sheet_name}"
        return f"Extracted Page {page.page_number}"

    def _page_refs(self, payload_page_refs: object, fallback_page_refs: list[int]) -> list[int]:
        if isinstance(payload_page_refs, list):
            pages = [int(page) for page in payload_page_refs if isinstance(page, int) or (isinstance(page, str) and page.isdigit())]
            if pages:
                return pages
        return list(fallback_page_refs or [1])

    def _string_value(self, value: object) -> str | None:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return None

    def _float_value(self, value: object) -> float | None:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                return None
        return None

    def _date_value(self, value: object) -> date | None:
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            stripped = value.strip()
            if stripped:
                return date.fromisoformat(stripped)
        return None
