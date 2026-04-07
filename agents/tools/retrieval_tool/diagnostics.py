"""Helpers for promoting retrieval outputs into analyst-visible diagnostics."""

from __future__ import annotations

from agents.tools.base.contracts import RetrievalToolOutput
from backend.schemas.memo import MemoCitation, MemoRetrievalDiagnostic


def build_retrieval_diagnostic(
    *,
    agent_name: str,
    retrieval_output: RetrievalToolOutput,
    top_hits_limit: int = 3,
) -> MemoRetrievalDiagnostic:
    """Convert tool output into a compact retrieval diagnostic payload."""

    top_hits = [
        MemoCitation(
            citation_id=result.citation_id,
            document_id=result.document_id,
            section_id=result.section_id,
            page_number=result.page_number,
            excerpt=result.snippet,
            file_name=result.file_name,
            extraction_method=result.extraction_method,
            ocr_used=result.ocr_used,
            confidence=result.confidence,
        )
        for result in retrieval_output.results[:top_hits_limit]
    ]
    source_document_ids = list(dict.fromkeys(result.document_id for result in retrieval_output.results))
    page_coverage = sorted({result.page_number for result in retrieval_output.results if result.page_number is not None})
    return MemoRetrievalDiagnostic(
        agent_name=agent_name,
        query=retrieval_output.query,
        hit_count=len(retrieval_output.results),
        source_document_ids=source_document_ids,
        page_coverage=page_coverage,
        top_hits=top_hits,
    )
