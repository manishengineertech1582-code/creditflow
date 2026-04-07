"""Citation-aware retrieval tool for development mode."""

from __future__ import annotations

from dataclasses import dataclass

from agents.tools.base.contracts import RetrievalResultItem, RetrievalToolInput, RetrievalToolOutput
from agents.tools.base.interface import BaseTool
from agents.tools.base.types import ToolCapability
from backend.retrieval import RetrievalMetadataFilter, RetrievalQuery, RetrievalService


@dataclass(slots=True)
class RetrievalTool(BaseTool[RetrievalToolInput, RetrievalToolOutput]):
    """Execute citation-ready retrieval through the shared retrieval service boundary."""

    retrieval_service: RetrievalService
    deal_id: str
    borrower_id: str | None = None
    default_top_k: int = 10

    name = "retrieval_tool"
    description = "Citation-aware local retrieval over normalized development documents."
    capability = ToolCapability.RETRIEVAL

    def validate_input(self, input_data: RetrievalToolInput | dict[str, object]) -> RetrievalToolInput:
        return RetrievalToolInput.model_validate(input_data)

    def execute(self, validated_input: RetrievalToolInput) -> RetrievalToolOutput:
        response = self.retrieval_service.retrieve(
            RetrievalQuery(
                request_id=validated_input.request_id,
                deal_id=self.deal_id,
                borrower_id=self.borrower_id,
                query=validated_input.query,
                top_k=validated_input.top_k or self.default_top_k,
                metadata_filter=RetrievalMetadataFilter(
                    document_ids=list(validated_input.document_filters),
                    company_names=list(validated_input.company_filters),
                    document_types=list(validated_input.document_type_filters),
                    filing_date_from=validated_input.filing_date_from,
                    filing_date_to=validated_input.filing_date_to,
                ),
            )
        )
        return self.validate_output(
            RetrievalToolOutput(
                request_id=validated_input.request_id,
                query=validated_input.query,
                results=[
                    RetrievalResultItem(
                        document_id=result.citation.document_id,
                        citation_id=result.citation.citation_id,
                        document_type=result.citation.document_type,
                        file_name=result.citation.file_name,
                        section_id=result.citation.section_id,
                        page_number=result.citation.page_number,
                        score=result.score,
                        snippet=result.snippet,
                        extraction_method=result.citation.extraction_method,
                        ocr_used=result.citation.ocr_used,
                        confidence=result.citation.confidence,
                        metadata=dict(result.metadata),
                    )
                    for result in response.results
                ],
            )
        )

    def validate_output(self, output_data: RetrievalToolOutput | dict[str, object]) -> RetrievalToolOutput:
        return RetrievalToolOutput.model_validate(output_data)
