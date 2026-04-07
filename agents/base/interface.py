"""Base agent interface defining the lifecycle contract for all agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar, Generic, TypeVar

from pydantic import BaseModel

from agents.base.types import AgentName, ToolName

RequestT = TypeVar("RequestT", bound=BaseModel)
PlanT = TypeVar("PlanT", bound=BaseModel)
RawOutputT = TypeVar("RawOutputT")
ResponseT = TypeVar("ResponseT", bound=BaseModel)


class BaseAgent(ABC, Generic[RequestT, PlanT, RawOutputT, ResponseT]):
    """Abstract lifecycle contract for all CreditFlow agents.

    Implementations must remain deterministic at the contract boundary:
    input validation, planning shape, output validation, and declared tool
    dependencies should not rely on hidden side effects.
    """

    name: ClassVar[AgentName]
    version: ClassVar[str]
    description: ClassVar[str]
    required_tools: ClassVar[tuple[ToolName, ...]] = ()

    @abstractmethod
    def validate_input(self, input_data: RequestT | dict[str, object]) -> RequestT:
        """Validate and normalize the incoming request model."""

    @abstractmethod
    def plan(self, validated_input: RequestT) -> PlanT:
        """Produce a typed execution plan before running the agent."""

    @abstractmethod
    def run(self, validated_input: RequestT, plan: PlanT) -> RawOutputT:
        """Execute the core agent task within its declared contract boundary."""

    @abstractmethod
    def postprocess(self, raw_output: RawOutputT, validated_input: RequestT) -> ResponseT:
        """Normalize raw outputs into the final typed response contract."""

    @abstractmethod
    def validate_output(self, output_data: ResponseT | dict[str, object]) -> ResponseT:
        """Validate the final response contract before returning it downstream."""

    def observability_tags(self) -> tuple[str, ...]:
        """Return stable observability tags for logs, traces, and metrics."""

        return (f"agent:{self.name.value}", f"version:{self.version}")

    def declared_tool_dependencies(self) -> tuple[ToolName, ...]:
        """Return declared tool dependencies for orchestration and validation."""

        return self.required_tools
