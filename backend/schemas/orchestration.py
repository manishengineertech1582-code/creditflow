"""Workflow orchestration contracts for cross-agent execution planning."""

from __future__ import annotations

from pydantic import Field

from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, StrictModel


class OrchestrationDependency(StrictModel):
    """Dependency required before a workflow step may execute."""

    dependency_id: str = Field(..., description="Stable identifier for the dependency.")
    required_artifact: str = Field(..., description="Artifact or upstream output required for the step.")
    producer_agent: str | None = Field(default=None, description="Agent expected to produce the dependency.")
    required: bool = Field(default=True, description="Whether the dependency is mandatory for execution.")


class OrchestrationStep(StrictModel):
    """Single workflow step scheduled by the orchestrator."""

    step_id: str = Field(..., description="Stable workflow step identifier.")
    sequence: int = Field(..., ge=1, description="Execution order for the step.")
    agent_name: str = Field(..., description="Canonical agent name selected for the step.")
    objective: str = Field(..., description="Structured statement of the step objective.")
    dependencies: list[OrchestrationDependency] = Field(
        default_factory=list,
        description="Dependencies required before this step can execute.",
    )
    required_tools: list[str] = Field(
        default_factory=list,
        description="Shared tools expected to be available during execution.",
    )
    expected_output_artifacts: list[str] = Field(
        default_factory=list,
        description="Artifacts expected to be produced by the step.",
    )


class OrchestrationPayload(StrictModel):
    """Structured orchestrator payload returned to the workflow service layer."""

    workflow_id: str = Field(..., description="Workflow identifier for the underwriting job.")
    steps: list[OrchestrationStep] = Field(default_factory=list, description="Ordered execution steps.")
    required_artifacts: list[str] = Field(
        default_factory=list,
        description="Artifacts required for workflow completion.",
    )
    next_action: str = Field(..., description="Next system action recommended by orchestration.")


class OrchestrationRequest(BaseAgentRequest):
    """Request contract for workflow planning and orchestration."""

    deal_id: str = Field(..., description="Stable deal identifier.")
    borrower_id: str = Field(..., description="Stable borrower identifier.")
    requested_agents: list[str] = Field(
        default_factory=list,
        description="Ordered or unordered set of agents requested for the workflow.",
    )
    requested_outputs: list[str] = Field(
        default_factory=list,
        description="Artifacts or outputs that the workflow should produce.",
    )
    existing_artifact_ids: list[str] = Field(
        default_factory=list,
        description="Artifacts already available to the orchestrator at request time.",
    )


class OrchestrationResponse(BaseAgentResponse):
    """Response contract for structured orchestration output."""

    payload: OrchestrationPayload = Field(..., description="Structured orchestration payload.")
