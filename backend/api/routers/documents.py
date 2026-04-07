"""Protected document upload routes for the CreditFlow backend runtime."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from backend.api.auth import AuthenticatedActor, require_roles
from backend.api.dependencies import get_deal_intake_service
from backend.api.models import DocumentUploadResponse
from backend.common.enums import ActorRole, DocumentType
from backend.services import DealIntakeService

router = APIRouter(tags=["documents"])


@router.post(
    "/deals/{deal_id}/documents/uploads",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document_for_deal(
    deal_id: str,
    document_type: DocumentType = Form(...),
    document_version: str = Form(...),
    company_name: str | None = Form(default=None),
    filing_date: str | None = Form(default=None),
    sector: str | None = Form(default=None),
    geography: str | None = Form(default=None),
    document_file: UploadFile = File(...),
    actor: AuthenticatedActor = Depends(require_roles(ActorRole.ANALYST, ActorRole.ADMIN)),
    service: DealIntakeService = Depends(get_deal_intake_service),
) -> DocumentUploadResponse:
    """Persist a real uploaded document object and register it against a deal."""

    upload_bytes = await document_file.read()
    result = service.upload_document(
        deal_id=deal_id,
        document_type=document_type,
        document_version=document_version,
        file_name=document_file.filename or "uploaded_document.bin",
        content_type=document_file.content_type,
        file_bytes=upload_bytes,
        uploaded_by=actor.actor_id,
        extensions={
            key: value
            for key, value in {
                "company_name": company_name,
                "filing_date": filing_date,
                "sector": sector,
                "geography": geography,
            }.items()
            if value not in (None, "")
        },
    )
    return DocumentUploadResponse(
        deal_id=result.upload.deal_id,
        borrower_id=result.upload.borrower_id,
        document_id=result.upload.document_id,
        uploaded_object_id=result.upload.uploaded_object_id,
        normalized_source_document=result.upload.normalized_source_document,
    )
