"""Unit tests for PDF extraction provenance and fallback diagnostics."""

from __future__ import annotations

import fitz

from backend.ingestion.models import ExtractedDocumentContent, ExtractedDocumentPage
from backend.ingestion.pdf_loader import MultiStrategyDocumentExtractor


def _pdf_bytes(text: str) -> bytes:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    payload = document.tobytes()
    document.close()
    return payload


def test_pdf_extractor_preserves_explicit_page_provenance() -> None:
    extractor = MultiStrategyDocumentExtractor(min_meaningful_characters=10)

    result = extractor.extract(
        safe_name="financial_snapshot.pdf",
        content_type="application/pdf",
        file_bytes=_pdf_bytes("Revenue 200.0 EBITDA 62.5 Total Debt 200.0"),
    )

    assert result.pages
    assert result.pages[0].page_number == 1
    assert result.pages[0].source_file == "financial_snapshot.pdf"
    assert result.pages[0].extraction_method in {"pdfplumber", "pymupdf"}
    assert result.pages[0].ocr_used is False
    assert result.metadata["attempted_methods"]


def test_pdf_extractor_records_ocr_fallback_diagnostics(monkeypatch) -> None:
    extractor = MultiStrategyDocumentExtractor(min_meaningful_characters=10)

    monkeypatch.setattr(
        MultiStrategyDocumentExtractor,
        "_extract_pdf_with_pdfplumber",
        lambda self, **_kwargs: (None, "no_meaningful_text"),
    )
    monkeypatch.setattr(
        MultiStrategyDocumentExtractor,
        "_extract_pdf_with_pymupdf",
        lambda self, **_kwargs: (None, "no_meaningful_text"),
    )
    monkeypatch.setattr(
        MultiStrategyDocumentExtractor,
        "_extract_pdf_with_ocr",
        lambda self, **_kwargs: (
            ExtractedDocumentContent(
                extracted_text="OCR extracted covenant text",
                pages=[
                    ExtractedDocumentPage(
                        page_number=1,
                        text="OCR extracted covenant text",
                        source_file="scan.pdf",
                        extraction_method="ocr",
                        ocr_used=True,
                        tables=[],
                        confidence=0.62,
                        metadata={"source_file": "scan.pdf"},
                    )
                ],
                extraction_method="ocr",
                ocr_used=True,
                metadata={"page_count": 1},
            ),
            "",
        ),
    )

    result = extractor.extract(
        safe_name="scan.pdf",
        content_type="application/pdf",
        file_bytes=b"%PDF-simulated",
    )

    assert result.extraction_method == "ocr"
    assert result.ocr_used is True
    assert result.metadata["degraded_mode"] is True
    assert [attempt["method"] for attempt in result.metadata["attempted_methods"]] == [
        "pdfplumber",
        "pymupdf",
        "ocr",
    ]
    assert result.metadata["attempted_methods"][0]["status"] == "failed"
    assert result.metadata["attempted_methods"][2]["status"] == "succeeded"
