"""Document parser tool backed by normalized stored documents."""

from __future__ import annotations

from dataclasses import dataclass

from agents.tools.base.contracts import DocumentParserToolInput, DocumentParserToolOutput, DocumentSection
from agents.tools.base.errors import ToolExecutionError
from agents.tools.base.interface import BaseTool
from agents.tools.base.types import ToolCapability
from backend.storage.document_repository import DocumentRepository


@dataclass(slots=True)
class DocumentParserTool(BaseTool[DocumentParserToolInput, DocumentParserToolOutput]):
    """Expose normalized stored document sections through the shared parser boundary."""

    document_repository: DocumentRepository

    name = "document_parser_tool"
    description = "Local parser adapter that returns normalized sections from ingested documents."
    capability = ToolCapability.DOCUMENT_PARSING

    def validate_input(self, input_data: DocumentParserToolInput | dict[str, object]) -> DocumentParserToolInput:
        return DocumentParserToolInput.model_validate(input_data)

    def execute(self, validated_input: DocumentParserToolInput) -> DocumentParserToolOutput:
        document = self.document_repository.get(validated_input.document_id)
        if document is None:
            raise ToolExecutionError(f"Document '{validated_input.document_id}' is not registered with the parser tool.")

        output = DocumentParserToolOutput(
            request_id=validated_input.request_id,
            document_id=document.document_id,
            sections=[
                DocumentSection(
                    section_id=section.section_id,
                    title=section.title,
                    text=section.text,
                    page_numbers=list(section.page_refs),
                    citation_id=section.citation.citation_id,
                    extraction_method=section.extraction_method,
                    confidence=section.confidence,
                    metadata={
                        **section.metadata,
                        "source_document": section.source_document,
                        "page_number": section.page_number,
                        "ocr_used": section.ocr_used,
                        "document_type": document.document_type.value,
                        "file_name": document.file_name,
                        "confidence": section.confidence,
                    },
                )
                for section in document.sections
            ],
        )
        return self.validate_output(output)

    def validate_output(self, output_data: DocumentParserToolOutput | dict[str, object]) -> DocumentParserToolOutput:
        return DocumentParserToolOutput.model_validate(output_data)
