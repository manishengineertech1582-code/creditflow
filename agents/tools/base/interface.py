"""Base interface for shared tools used by agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar, Generic, TypeVar

from pydantic import BaseModel

from agents.tools.base.types import ToolCapability

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


class BaseTool(ABC, Generic[InputT, OutputT]):
    """Abstract interface for reusable tools invoked by agents."""

    name: ClassVar[str]
    description: ClassVar[str]
    capability: ClassVar[ToolCapability | None] = None

    @abstractmethod
    def validate_input(self, input_data: InputT | dict[str, object]) -> InputT:
        """Validate and normalize the incoming tool request."""

    @abstractmethod
    def execute(self, validated_input: InputT) -> OutputT:
        """Execute the tool and return a typed response."""

    @abstractmethod
    def validate_output(self, output_data: OutputT | dict[str, object]) -> OutputT:
        """Validate the typed tool response before returning it to callers."""

    def observability_tags(self) -> tuple[str, ...]:
        """Return stable observability tags for logs, traces, and metrics."""

        capability = self.capability.value if self.capability is not None else "unspecified"
        return (f"tool:{self.name}", f"capability:{capability}")
