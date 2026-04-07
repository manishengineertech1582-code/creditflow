"""Version metadata route for the CreditFlow backend runtime."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import ServiceContainer, get_container
from backend.api.models import VersionResponse
from backend.common.constants import APPLICATION_VERSION, SCHEMA_VERSION_V1

router = APIRouter(tags=["system"])


@router.get("/version", response_model=VersionResponse)
def get_version(container: ServiceContainer = Depends(get_container)) -> VersionResponse:
    """Return application and schema version metadata."""

    return VersionResponse(
        application_name=container.config.environment.application_name,
        environment=container.config.environment.environment,
        application_version=APPLICATION_VERSION,
        api_version=container.config.api.version,
        schema_version=SCHEMA_VERSION_V1,
    )
