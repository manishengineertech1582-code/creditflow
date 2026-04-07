"""Health-check route for the CreditFlow backend runtime."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from backend.api.dependencies import ServiceContainer, get_container
from backend.api.models import HealthResponse
from backend.common.constants import APPLICATION_VERSION
from backend.common.enums import ApplicationHealthStatus

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request, container: ServiceContainer = Depends(get_container)) -> HealthResponse:
    """Return runtime health for local development and smoke testing."""

    storage_health = container.storage.healthcheck()
    return HealthResponse(
        status=ApplicationHealthStatus.OK,
        application_name=container.config.environment.application_name,
        environment=container.config.environment.environment,
        api_version=container.config.api.version,
        application_version=APPLICATION_VERSION,
        storage_backend=container.storage.backend_name,
        request_id=getattr(request.state, "request_id", None),
        dependencies={
            **storage_health,
            "ingestion": container.document_ingestion_service.healthcheck()["status"],
            "retrieval": container.retrieval_service.healthcheck()["status"],
            "observability": "enabled" if container.config.observability.structured_logging_enabled else "disabled",
            "auth": "enabled" if container.config.auth.enabled else "disabled",
            "auth_mode": container.config.auth.mode.value,
            "tenancy": "enabled",
            "upload_storage": container.config.storage.upload_backend_kind.value,
            "retrieval_backend": container.config.retrieval.backend_kind.value,
        },
    )
