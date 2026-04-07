"""Unit tests for the deterministic document parser tool."""

from __future__ import annotations

import pytest

from agents.tools.base.contracts import DocumentParserToolInput
from agents.tools.base.errors import ToolExecutionError


def test_document_parser_tool_returns_structured_sections(document_parser_tool) -> None:
    output = document_parser_tool.execute(
        DocumentParserToolInput(
            request_id="req_parser_001",
            document_id="doc_001",
            parser_strategy="deterministic_v1",
        )
    )

    assert output.document_id == "doc_001"
    assert [section.title for section in output.sections] == [
        "Financial Snapshot",
        "Covenant Grid",
        "Industry Context",
    ]
    assert "Revenue 200.0" in output.sections[0].text
    assert "Maximum leverage 4.50" in output.sections[1].text
    assert output.sections[0].citation_id is not None
    assert output.sections[0].extraction_method == "provided_section_payload"


def test_document_parser_tool_rejects_unknown_document(document_parser_tool) -> None:
    with pytest.raises(ToolExecutionError):
        document_parser_tool.execute(
            DocumentParserToolInput(
                request_id="req_parser_002",
                document_id="doc_missing",
                parser_strategy="deterministic_v1",
            )
        )
