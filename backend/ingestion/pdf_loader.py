"""Document extraction helpers for PDF, spreadsheet, and text uploads."""

from __future__ import annotations

import io
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from backend.common.exceptions import ExtractionError
from backend.common.logging import get_logger, log_event
from backend.ingestion.models import ExtractedDocumentContent, ExtractedDocumentPage

logger = get_logger(__name__)

try:
    import fitz
except ImportError:  # pragma: no cover - dependency is optional in some environments
    fitz = None

try:
    import pdfplumber
except ImportError:  # pragma: no cover - dependency is optional in some environments
    pdfplumber = None

try:
    import pytesseract
except ImportError:  # pragma: no cover - dependency is optional in some environments
    pytesseract = None

try:
    from PIL import Image
except ImportError:  # pragma: no cover - dependency is optional in some environments
    Image = None

try:
    from openpyxl import load_workbook
except ImportError:  # pragma: no cover - dependency is optional in some environments
    load_workbook = None


_WHITESPACE_PATTERN = re.compile(r"\s+")


@dataclass(slots=True)
class MultiStrategyDocumentExtractor:
    """Extract structured content from uploaded files with explicit provenance."""

    min_meaningful_characters: int = 32

    def extract(
        self,
        *,
        safe_name: str,
        content_type: str | None,
        file_bytes: bytes,
    ) -> ExtractedDocumentContent:
        normalized_name = safe_name.lower()
        normalized_content_type = (content_type or "").lower()
        if normalized_name.endswith(".pdf") or normalized_content_type == "application/pdf":
            return self._extract_pdf(safe_name=safe_name, file_bytes=file_bytes)
        if normalized_name.endswith((".xlsx", ".xlsm")) or "spreadsheetml" in normalized_content_type:
            return self._extract_spreadsheet(safe_name=safe_name, file_bytes=file_bytes)
        if normalized_name.endswith(".csv") or normalized_content_type == "text/csv":
            return self._extract_text_like(
                safe_name=safe_name,
                content_type=content_type,
                file_bytes=file_bytes,
                extraction_method="csv_utf8",
            )
        if normalized_name.endswith((".txt", ".md", ".json")) or normalized_content_type.startswith("text/"):
            return self._extract_text_like(
                safe_name=safe_name,
                content_type=content_type,
                file_bytes=file_bytes,
                extraction_method="utf8_text",
            )
        raise ExtractionError(
            f"Unsupported uploaded document format '{Path(safe_name).suffix or normalized_content_type or 'unknown'}'. "
            "Only PDF, spreadsheet, CSV, JSON, Markdown, and plain-text inputs are accepted by the extraction boundary."
        )

    def _extract_text_like(
        self,
        *,
        safe_name: str,
        content_type: str | None,
        file_bytes: bytes,
        extraction_method: str,
    ) -> ExtractedDocumentContent:
        del content_type
        text = file_bytes.decode("utf-8", errors="ignore").strip()
        if len(text) < self.min_meaningful_characters:
            raise ExtractionError(f"Uploaded text document '{safe_name}' did not contain extractable text.")
        page = ExtractedDocumentPage(
            page_number=1,
            text=text,
            source_file=safe_name,
            extraction_method=extraction_method,
            ocr_used=False,
            tables=[],
            confidence=0.99,
            metadata={
                "source_file": safe_name,
            },
        )
        return ExtractedDocumentContent(
            extracted_text=text,
            pages=[page],
            extraction_method=extraction_method,
            ocr_used=False,
            metadata={"content_type": "text"},
        )

    def _extract_spreadsheet(self, *, safe_name: str, file_bytes: bytes) -> ExtractedDocumentContent:
        if load_workbook is None:
            raise ExtractionError(
                "Spreadsheet extraction is not available because openpyxl is not installed in the runtime environment."
            )
        workbook = load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
        pages: list[ExtractedDocumentPage] = []
        for sheet_index, sheet in enumerate(workbook.worksheets, start=1):
            rows: list[list[str]] = []
            for row in sheet.iter_rows(values_only=True):
                normalized_row = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                if normalized_row:
                    rows.append(normalized_row)
            if not rows:
                continue
            text = "\n".join(" | ".join(row) for row in rows)
            pages.append(
                ExtractedDocumentPage(
                    page_number=sheet_index,
                    text=text,
                    source_file=safe_name,
                    extraction_method="openpyxl",
                    ocr_used=False,
                    tables=[rows],
                    confidence=0.98,
                    metadata={
                        "sheet_name": sheet.title,
                        "source_file": safe_name,
                    },
                )
            )
        workbook.close()
        if not pages:
            raise ExtractionError(f"Spreadsheet '{safe_name}' did not contain any extractable cells.")
        extracted_text = "\n\n".join(page.text for page in pages)
        return ExtractedDocumentContent(
            extracted_text=extracted_text,
            pages=pages,
            extraction_method="openpyxl",
            ocr_used=False,
            metadata={"sheet_count": len(pages)},
        )

    def _extract_pdf(self, *, safe_name: str, file_bytes: bytes) -> ExtractedDocumentContent:
        log_event(logger, logging.INFO, "extraction_started", source_file=safe_name, file_type="pdf")
        attempts: list[dict[str, object]] = []
        for method_name, extractor in (
            ("pdfplumber", self._extract_pdf_with_pdfplumber),
            ("pymupdf", self._extract_pdf_with_pymupdf),
            ("ocr", self._extract_pdf_with_ocr),
        ):
            result, reason = extractor(safe_name=safe_name, file_bytes=file_bytes)
            if result is None:
                attempts.append(self._attempt_record(method_name=method_name, status="failed", reason=reason))
                log_event(
                    logger,
                    logging.WARNING,
                    "extraction_strategy_failed",
                    source_file=safe_name,
                    file_type="pdf",
                    extraction_method=method_name,
                    reason=reason,
                )
                continue
            attempts.append(
                self._attempt_record(
                    method_name=method_name,
                    status="succeeded",
                    page_count=len(result.pages),
                    ocr_used=result.ocr_used,
                )
            )
            if len(attempts) > 1:
                log_event(
                    logger,
                    logging.WARNING,
                    "extraction_strategy_fallback_used",
                    source_file=safe_name,
                    file_type="pdf",
                    extraction_method=method_name,
                    attempted_methods=attempts,
                )
            result = result.model_copy(
                update={
                    "metadata": {
                        **result.metadata,
                        "attempted_methods": attempts,
                        "degraded_mode": method_name != "pdfplumber",
                    }
                },
                deep=True,
            )
            log_event(
                logger,
                logging.INFO,
                "extraction_completed",
                source_file=safe_name,
                file_type="pdf",
                pages=len(result.pages),
                extraction_method=result.extraction_method,
                ocr_used=result.ocr_used,
            )
            return result

        log_event(
            logger,
            logging.ERROR,
            "extraction_failed",
            source_file=safe_name,
            file_type="pdf",
            reason="no_text_extracted",
            attempted_methods=attempts,
        )
        raise ExtractionError(
            f"PDF extraction failed for '{safe_name}'. No extractable text was produced by pdfplumber, PyMuPDF, or OCR."
        )

    def _extract_pdf_with_pdfplumber(
        self,
        *,
        safe_name: str,
        file_bytes: bytes,
    ) -> tuple[ExtractedDocumentContent | None, str]:
        if pdfplumber is None:
            return None, "dependency_unavailable"
        pages: list[ExtractedDocumentPage] = []
        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page_index, page in enumerate(pdf.pages, start=1):
                    text = (page.extract_text() or "").strip()
                    tables = self._clean_tables(page.extract_tables() or [])
                    combined_text = self._combine_text_and_tables(text, tables)
                    if len(combined_text) < self.min_meaningful_characters:
                        continue
                    pages.append(
                        ExtractedDocumentPage(
                            page_number=page_index,
                            text=combined_text,
                            source_file=safe_name,
                            extraction_method="pdfplumber",
                            ocr_used=False,
                            tables=tables,
                            confidence=0.96 if tables else 0.92,
                            metadata={
                                "source_file": safe_name,
                            },
                        )
                    )
        except Exception:
            return None, "pdfplumber_runtime_error"
        result = self._build_result_if_meaningful(pages, extraction_method="pdfplumber", ocr_used=False)
        return result, "no_meaningful_text" if result is None else ""

    def _extract_pdf_with_pymupdf(
        self,
        *,
        safe_name: str,
        file_bytes: bytes,
    ) -> tuple[ExtractedDocumentContent | None, str]:
        if fitz is None:
            return None, "dependency_unavailable"
        try:
            document = fitz.open(stream=file_bytes, filetype="pdf")
        except Exception:
            return None, "pymupdf_runtime_error"
        pages: list[ExtractedDocumentPage] = []
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            text = page.get_text("text").strip()
            if len(text) < self.min_meaningful_characters:
                continue
            pages.append(
                ExtractedDocumentPage(
                    page_number=page_index + 1,
                    text=text,
                    source_file=safe_name,
                    extraction_method="pymupdf",
                    ocr_used=False,
                    tables=[],
                    confidence=0.88,
                    metadata={
                        "source_file": safe_name,
                    },
                )
            )
        document.close()
        result = self._build_result_if_meaningful(pages, extraction_method="pymupdf", ocr_used=False)
        return result, "no_meaningful_text" if result is None else ""

    def _extract_pdf_with_ocr(
        self,
        *,
        safe_name: str,
        file_bytes: bytes,
    ) -> tuple[ExtractedDocumentContent | None, str]:
        if fitz is None or pytesseract is None or Image is None:
            return None, "dependency_unavailable"
        pages: list[ExtractedDocumentPage] = []
        try:
            document = fitz.open(stream=file_bytes, filetype="pdf")
        except Exception:  # pragma: no cover - corrupt PDFs are rare in tests
            return None, "invalid_pdf"
        try:
            for page_index in range(document.page_count):
                page = document.load_page(page_index)
                pixmap = page.get_pixmap(dpi=200, alpha=False)
                image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
                text = pytesseract.image_to_string(image).strip()
                if len(text) < self.min_meaningful_characters:
                    continue
                pages.append(
                    ExtractedDocumentPage(
                        page_number=page_index + 1,
                        text=text,
                        source_file=safe_name,
                        extraction_method="ocr",
                        ocr_used=True,
                        tables=[],
                        confidence=0.62,
                        metadata={
                            "source_file": safe_name,
                        },
                    )
                )
        except pytesseract.TesseractNotFoundError:
            return None, "tesseract_not_installed"
        except Exception:  # pragma: no cover - OCR availability is environment-specific
            return None, "ocr_runtime_error"
        finally:
            document.close()
        result = self._build_result_if_meaningful(pages, extraction_method="ocr", ocr_used=True)
        return result, "no_meaningful_text" if result is None else ""

    def _build_result_if_meaningful(
        self,
        pages: list[ExtractedDocumentPage],
        *,
        extraction_method: str,
        ocr_used: bool,
    ) -> ExtractedDocumentContent | None:
        if not pages:
            return None
        extracted_text = "\n\n".join(page.text for page in pages if page.text.strip())
        if len(_WHITESPACE_PATTERN.sub(" ", extracted_text).strip()) < self.min_meaningful_characters:
            return None
        return ExtractedDocumentContent(
            extracted_text=extracted_text,
            pages=pages,
            extraction_method=extraction_method,
            ocr_used=ocr_used,
            metadata={"page_count": len(pages)},
        )

    def _attempt_record(
        self,
        *,
        method_name: str,
        status: str,
        reason: str | None = None,
        page_count: int | None = None,
        ocr_used: bool | None = None,
    ) -> dict[str, object]:
        attempt = {
            "method": method_name,
            "status": status,
        }
        if reason:
            attempt["reason"] = reason
        if page_count is not None:
            attempt["page_count"] = page_count
        if ocr_used is not None:
            attempt["ocr_used"] = ocr_used
        return attempt

    def _clean_tables(self, raw_tables: list[object]) -> list[list[list[str]]]:
        cleaned_tables: list[list[list[str]]] = []
        for table in raw_tables:
            if not isinstance(table, list):
                continue
            cleaned_rows: list[list[str]] = []
            for row in table:
                if not isinstance(row, list):
                    continue
                cleaned_row = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                if cleaned_row:
                    cleaned_rows.append(cleaned_row)
            if cleaned_rows:
                cleaned_tables.append(cleaned_rows)
        return cleaned_tables

    def _combine_text_and_tables(self, text: str, tables: list[list[list[str]]]) -> str:
        table_text = "\n\n".join("\n".join(" | ".join(row) for row in table) for table in tables)
        combined = "\n\n".join(part for part in [text.strip(), table_text.strip()] if part)
        return combined.strip()


def write_extracted_content_sample(
    *,
    extractor: MultiStrategyDocumentExtractor,
    source_path: str | Path,
    destination_path: str | Path,
) -> None:
    """Write a JSON sample of extracted content for audit and demo review."""

    source = Path(source_path)
    result = extractor.extract(
        safe_name=source.name,
        content_type="application/pdf" if source.suffix.lower() == ".pdf" else None,
        file_bytes=source.read_bytes(),
    )
    destination = Path(destination_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result.model_dump(mode="json"), indent=2), encoding="utf-8")
