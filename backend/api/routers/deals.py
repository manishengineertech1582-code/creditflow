"""Deal intake routes for the CreditFlow backend runtime."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from backend.api.dependencies import get_deal_intake_service
from backend.api.models import DealIntakeRequest, DealIntakeResponse
from backend.services import DealIntakeService

router = APIRouter(tags=["deals"])


@router.get("/deals/{deal_id}", response_model=DealIntakeResponse)
def get_deal(
    deal_id: str,
    service: DealIntakeService = Depends(get_deal_intake_service),
) -> DealIntakeResponse:
    """Fetch a previously persisted deal record by identifier."""

    deal = service.get_deal(deal_id)
    return DealIntakeResponse(
        deal_id=deal.deal_id,
        borrower_id=deal.borrower_id,
        deal_name=deal.deal_name,
        status=deal.status,
        source_documents=deal.source_documents,
        received_at=deal.received_at,
    )


@router.post("/deals", response_model=DealIntakeResponse, status_code=status.HTTP_201_CREATED)
def intake_deal(
    payload: DealIntakeRequest,
    service: DealIntakeService = Depends(get_deal_intake_service),
) -> DealIntakeResponse:
    """Persist a normalized deal intake record into development storage."""

    deal = service.intake_deal(
        borrower_id=payload.borrower_id,
        deal_name=payload.deal_name,
        source_documents=payload.source_documents,
        submitted_by=payload.submitted_by,
        external_reference=payload.external_reference,
        deal_id=payload.deal_id,
        extensions=payload.extensions,
    )
    return DealIntakeResponse(
        deal_id=deal.deal_id,
        borrower_id=deal.borrower_id,
        deal_name=deal.deal_name,
        status=deal.status,
        source_documents=deal.source_documents,
        received_at=deal.received_at,
    )
