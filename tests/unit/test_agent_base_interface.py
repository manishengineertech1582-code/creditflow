"""Unit tests for the base agent lifecycle contract."""

from __future__ import annotations

from pydantic import Field

from agents.base.interface import BaseAgent
from agents.base.types import AgentName, ToolName
from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, StrictModel


class DummyRequest(BaseAgentRequest):
    """Minimal request model used to validate the base agent contract."""

    marker: str = Field(..., description="Dummy marker field.")


class DummyPlan(StrictModel):
    """Minimal plan model used to validate the base agent contract."""

    steps: list[str] = Field(default_factory=list, description="Planned steps.")


class DummyRawOutput(StrictModel):
    """Minimal raw output model used to validate the base agent contract."""

    normalized: str = Field(..., description="Normalized output marker.")


class DummyResponse(BaseAgentResponse):
    """Minimal response model used to validate the base agent contract."""

    payload: DummyRawOutput = Field(..., description="Dummy payload.")


class DummyAgent(BaseAgent[DummyRequest, DummyPlan, DummyRawOutput, DummyResponse]):
    """Concrete agent test double."""

    name = AgentName.ORCHESTRATOR
    version = "0.1.0"
    description = "Dummy agent for base interface tests."
    required_tools = (ToolName.RETRIEVAL,)

    def validate_input(self, input_data: DummyRequest | dict[str, object]) -> DummyRequest:
        return DummyRequest.model_validate(input_data)

    def plan(self, validated_input: DummyRequest) -> DummyPlan:
        return DummyPlan(steps=[validated_input.marker])

    def run(self, validated_input: DummyRequest, plan: DummyPlan) -> DummyRawOutput:
        return DummyRawOutput(normalized=plan.steps[0])

    def postprocess(self, raw_output: DummyRawOutput, validated_input: DummyRequest) -> DummyResponse:
        return DummyResponse(
            request_id=validated_input.request_id,
            agent_name=validated_input.agent_name,
            source_documents=validated_input.source_documents,
            processing_metadata=validated_input.processing_metadata,
            payload=raw_output,
        )

    def validate_output(self, output_data: DummyResponse | dict[str, object]) -> DummyResponse:
        return DummyResponse.model_validate(output_data)


def test_base_agent_contract_round_trip(
    source_document_payload: dict[str, object],
    processing_metadata_payload: dict[str, object],
) -> None:
    agent = DummyAgent()
    request = agent.validate_input(
        {
            "request_id": "req_agent_001",
            "agent_name": "orchestrator",
            "source_documents": [source_document_payload],
            "processing_metadata": processing_metadata_payload,
            "marker": "planned",
        }
    )
    plan = agent.plan(request)
    raw_output = agent.run(request, plan)
    response = agent.validate_output(agent.postprocess(raw_output, request))
    assert plan.steps == ["planned"]
    assert response.payload.normalized == "planned"
    assert agent.declared_tool_dependencies() == (ToolName.RETRIEVAL,)
    assert agent.observability_tags() == ("agent:orchestrator", "version:0.1.0")
