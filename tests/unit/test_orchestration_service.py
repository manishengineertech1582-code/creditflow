from __future__ import annotations

import pytest

from backend.common.enums import DealLifecycleStatus
from backend.common.exceptions import ContractValidationError
from backend.config.loader import load_application_config
from backend.services.orchestration_service import OrchestrationService
from backend.storage.models import StoredDealRecord


def test_legacy_orchestration_service_is_disabled() -> None:
    service = OrchestrationService(config=load_application_config())
    deal = StoredDealRecord(
        deal_id="deal_legacy_001",
        borrower_id="borrower_legacy_001",
        deal_name="Legacy Workflow",
        status=DealLifecycleStatus.RECEIVED,
        submitted_by="unit-test",
    )

    with pytest.raises(ContractValidationError, match="disabled"):
        service.plan_underwriting_workflow(
            deal=deal,
            workflow_id="workflow_legacy_001",
        )
