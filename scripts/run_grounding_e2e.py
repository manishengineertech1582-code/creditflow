"""Run a document-grounding validation pass outside the API server."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.common.document_grounding import find_numeric_evidence
from backend.common.enums import DocumentType
from backend.ingestion.pdf_loader import MultiStrategyDocumentExtractor
from backend.ingestion.pipeline import LocalDocumentNormalizationPipeline
from backend.schemas.common import SourceDocumentRef

FINANCIAL_METRICS = (
    "revenue",
    "ebitda",
    "total_debt",
    "interest_expense",
    "scheduled_principal",
    "liquidity",
)

COVENANT_METRICS = ("max_leverage", "min_dscr")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extract, normalize, and ground numeric evidence from uploaded source documents. "
            "The command exits non-zero if required metrics cannot be proven from document text."
        ),
    )
    parser.add_argument(
        "--document",
        action="append",
        required=True,
        metavar="TYPE::PATH",
        help=(
            "Source document spec using a runtime document type and absolute/relative path, "
            "for example audited_financials::C:\\data\\HCA.pdf"
        ),
    )
    parser.add_argument("--company-name", required=True, help="Company name for normalization metadata.")
    parser.add_argument("--borrower-id", default="borrower_grounding_audit", help="Borrower identifier for normalization.")
    parser.add_argument("--deal-id", default="deal_grounding_audit", help="Deal identifier for normalization.")
    parser.add_argument("--filing-date", default=None, help="Optional ISO filing date to attach to the normalized document.")
    parser.add_argument("--output", default=None, help="Optional JSON output path for the grounding summary.")
    return parser


def _parse_document_specs(values: list[str]) -> list[tuple[DocumentType, Path]]:
    parsed: list[tuple[DocumentType, Path]] = []
    for raw_value in values:
        document_type_raw, separator, path_raw = raw_value.partition("::")
        if not separator or not path_raw.strip():
            raise SystemExit(
                "Invalid --document value. Use the format TYPE::PATH, for example "
                "audited_financials::C:\\data\\HCA-Annual-Report.pdf"
            )
        try:
            document_type = DocumentType(document_type_raw.strip())
        except ValueError as exc:
            supported = ", ".join(document_type.value for document_type in DocumentType)
            raise SystemExit(f"Unsupported document type '{document_type_raw}'. Supported values: {supported}") from exc
        document_path = Path(path_raw.strip()).expanduser().resolve()
        if not document_path.exists():
            raise SystemExit(f"Document path does not exist: {document_path}")
        parsed.append((document_type, document_path))
    return parsed


def _build_source_document(
    *,
    document_index: int,
    document_type: DocumentType,
    document_path: Path,
    company_name: str,
    filing_date: str | None,
    extractor: MultiStrategyDocumentExtractor,
) -> SourceDocumentRef:
    extracted = extractor.extract(
        safe_name=document_path.name,
        content_type="application/pdf" if document_path.suffix.lower() == ".pdf" else None,
        file_bytes=document_path.read_bytes(),
    )
    page_refs = [page.page_number for page in extracted.pages]
    extensions = {
        "company_name": company_name,
        "filing_date": filing_date,
        "text_content": extracted.extracted_text,
        "extracted_pages": [page.model_dump(mode="json") for page in extracted.pages],
        "extraction_method": extracted.extraction_method,
        "ocr_used": extracted.ocr_used,
    }
    return SourceDocumentRef(
        document_id=f"doc_grounding_{document_index:03d}",
        document_type=document_type,
        document_version="v1",
        file_name=document_path.name,
        page_refs=page_refs,
        extensions=extensions,
    )


def _grounded_metric_payload(section_objects: list[object], metric_name: str) -> dict[str, object] | None:
    evidence = find_numeric_evidence(section_objects, metric_name)
    if evidence is None:
        return None
    return {
        "metric_name": metric_name,
        "value": evidence.value,
        "citation_id": evidence.citation_id,
        "section_id": evidence.section_id,
        "page": evidence.page_number,
        "source_file": evidence.source_file,
        "extraction_method": evidence.extraction_method,
        "confidence": evidence.confidence,
        "excerpt": evidence.excerpt,
    }


def main() -> int:
    args = _build_parser().parse_args()
    document_specs = _parse_document_specs(args.document)
    extractor = MultiStrategyDocumentExtractor()
    pipeline = LocalDocumentNormalizationPipeline()

    normalized_documents = []
    all_sections: list[object] = []
    for index, (document_type, document_path) in enumerate(document_specs, start=1):
        source_document = _build_source_document(
            document_index=index,
            document_type=document_type,
            document_path=document_path,
            company_name=args.company_name,
            filing_date=args.filing_date,
            extractor=extractor,
        )
        normalized = pipeline.normalize_document(
            deal_id=args.deal_id,
            borrower_id=args.borrower_id,
            source_document=source_document,
        )
        all_sections.extend(normalized.sections)
        normalized_documents.append(
            {
                "document_id": normalized.document_id,
                "document_type": normalized.document_type.value,
                "file_name": normalized.file_name,
                "parser_strategy": normalized.parser_strategy,
                "section_count": len(normalized.sections),
                "page_refs": normalized.source_ref.page_refs,
            }
        )

    required_metrics = list(FINANCIAL_METRICS)
    if any(document_type in {DocumentType.CREDIT_AGREEMENT, DocumentType.COMPLIANCE_CERTIFICATE} for document_type, _ in document_specs):
        required_metrics.extend(COVENANT_METRICS)

    grounded_metrics: dict[str, dict[str, object]] = {}
    missing_metrics: list[str] = []
    for metric_name in required_metrics:
        metric_payload = _grounded_metric_payload(all_sections, metric_name)
        if metric_payload is None:
            missing_metrics.append(metric_name)
            continue
        grounded_metrics[metric_name] = metric_payload

    summary = {
        "company_name": args.company_name,
        "deal_id": args.deal_id,
        "borrower_id": args.borrower_id,
        "documents": normalized_documents,
        "metrics": grounded_metrics,
        "missing_metrics": missing_metrics,
        "acceptance": {
            "all_required_metrics_grounded": not missing_metrics,
            "grounded_section_count": len(all_sections),
        },
    }

    serialized = json.dumps(summary, indent=2)
    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(serialized, encoding="utf-8")
        print(f"Wrote grounding summary to {output_path}")
    print(serialized)

    if missing_metrics:
        raise SystemExit(
            "Grounding validation failed. Missing required metrics: " + ", ".join(missing_metrics)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
