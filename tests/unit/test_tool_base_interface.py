"""Unit tests for the base tool lifecycle contract."""

from __future__ import annotations

from pydantic import Field

from agents.tools.base.interface import BaseTool
from agents.tools.base.types import ToolCapability
from backend.schemas.common import StrictModel


class DummyToolInput(StrictModel):
    """Minimal input model for base tool tests."""

    text: str = Field(..., description="Input text.")


class DummyToolOutput(StrictModel):
    """Minimal output model for base tool tests."""

    text: str = Field(..., description="Output text.")


class DummyTool(BaseTool[DummyToolInput, DummyToolOutput]):
    """Concrete tool test double."""

    name = "dummy_tool"
    description = "Dummy tool for base contract tests."
    capability = ToolCapability.DOCUMENT_PARSING

    def validate_input(self, input_data: DummyToolInput | dict[str, object]) -> DummyToolInput:
        return DummyToolInput.model_validate(input_data)

    def execute(self, validated_input: DummyToolInput) -> DummyToolOutput:
        return DummyToolOutput(text=validated_input.text.upper())

    def validate_output(self, output_data: DummyToolOutput | dict[str, object]) -> DummyToolOutput:
        return DummyToolOutput.model_validate(output_data)


def test_base_tool_contract_round_trip() -> None:
    tool = DummyTool()
    validated_input = tool.validate_input({"text": "creditflow"})
    raw_output = tool.execute(validated_input)
    validated_output = tool.validate_output(raw_output)
    assert validated_output.text == "CREDITFLOW"
    assert tool.observability_tags() == ("tool:dummy_tool", "capability:document_parsing")
