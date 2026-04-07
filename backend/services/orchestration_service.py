"""Legacy orchestration planner disabled to prevent placeholder workflow execution."""

from __future__ import annotations

from dataclasses import dataclass

from backend.common.exceptions import ContractValidationError
from backend.config.models import ApplicationConfig
from backend.schemas.orchestration import OrchestrationPayload
from backend.storage.models import StoredDealRecord


@dataclass(slots=True)
class OrchestrationService:
    """Disabled legacy workflow planner.

    The active underwriting path must flow through `AgentOrchestrationService`
    so every artifact is backed by real extracted evidence. This class remains
    import-compatible for older callers, but it now fails loudly instead of
    emitting placeholder workflow plans.
    """

    config: ApplicationConfig

    def plan_underwriting_workflow(
        self,
        *,
        deal: StoredDealRecord,
        workflow_id: str,
        requested_agents: list[str] | None = None,
        requested_outputs: list[str] | None = None,
    ) -> OrchestrationPayload:
        """Reject legacy planning requests that would bypass grounded runtime execution."""

        del deal, workflow_id, requested_agents, requested_outputs
        raise ContractValidationError(
            "Legacy OrchestrationService is disabled. Underwriting must execute through "
            "AgentOrchestrationService so every memo artifact remains citation-backed and auditable."
        )
