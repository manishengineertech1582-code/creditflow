"""FastAPI application factory for the CreditFlow backend runtime."""

from __future__ import annotations

import logging
from typing import Any
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.api.auth import resolve_optional_authenticated_actor, resolve_request_tenant_scope
from backend.api.dependencies import build_service_container
from backend.api.guards import InMemoryRateLimiter
from backend.api.models import ApiErrorDetail, ApiErrorResponse
from backend.api.routers import ALL_ROUTERS
from backend.common.auth import authenticated_actor_scope
from backend.common.constants import (
    APPLICATION_VERSION,
    REQUEST_ID_HEADER_NAME,
    SESSION_ID_HEADER_NAME,
    TENANT_ID_HEADER_NAME,
    TRACE_ID_HEADER_NAME,
)
from backend.common.enums import ApiErrorCode
from backend.common.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    ContractValidationError,
    CreditFlowError,
    ExtractionError,
    NotFoundError,
    StorageError,
)
from backend.common.logging import configure_logging, get_logger, log_event
from backend.common.tenancy import tenant_scope
from backend.common.trace import trace_scope
from backend.config import ApplicationConfig, load_application_config

logger = get_logger(__name__)


def _error_response(
    *,
    status_code: int,
    error_code: ApiErrorCode,
    message: str,
    request: Request,
    details: list[ApiErrorDetail] | None = None,
) -> JSONResponse:
    """Build a structured JSON error response."""

    payload = ApiErrorResponse(
        error_code=error_code,
        message=message,
        request_id=getattr(request.state, "request_id", None),
        trace_id=getattr(request.state, "trace_id", None),
        details=details or [],
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


def _validation_details(exc: RequestValidationError) -> list[ApiErrorDetail]:
    """Normalize FastAPI request validation failures into the API error shape."""

    details: list[ApiErrorDetail] = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error.get("loc", []))
        details.append(
            ApiErrorDetail(
                field=location or None,
                message=error.get("msg", "Invalid request."),
                error_type=error.get("type"),
            )
        )
    return details


def create_app(config: ApplicationConfig | None = None) -> FastAPI:
    """Create and configure the CreditFlow FastAPI application."""

    from agents.base.errors import AgentExecutionError

    resolved_config = config or load_application_config()
    if resolved_config.observability.structured_logging_enabled:
        configure_logging(
            application_name=resolved_config.environment.application_name,
            environment=resolved_config.environment.environment.value,
            level=resolved_config.environment.log_level,
        )
    app = FastAPI(
        title=resolved_config.environment.application_name,
        version=APPLICATION_VERSION,
        docs_url=f"{resolved_config.api.prefix}/docs" if resolved_config.api.docs_enabled else None,
        redoc_url=f"{resolved_config.api.prefix}/redoc" if resolved_config.api.docs_enabled else None,
        openapi_url=f"{resolved_config.api.prefix}/openapi.json" if resolved_config.api.docs_enabled else None,
    )
    app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
    app.state.container = build_service_container(resolved_config)
    app.state.rate_limiter = InMemoryRateLimiter(
        max_requests=resolved_config.api.rate_limit_max_requests,
        window_seconds=resolved_config.api.rate_limit_window_seconds,
    )

    @app.middleware("http")
    async def attach_request_context(request: Request, call_next: Any) -> JSONResponse | Any:
        with trace_scope(
            request_id=request.headers.get(REQUEST_ID_HEADER_NAME),
            trace_id=request.headers.get(TRACE_ID_HEADER_NAME),
            generate_missing=True,
        ) as trace_context:
            try:
                actor = resolve_optional_authenticated_actor(request)
                tenant_id, tenant_override = resolve_request_tenant_scope(request, actor)
            except HTTPException as exc:
                error_code = ApiErrorCode.UNAUTHORIZED if exc.status_code == 401 else ApiErrorCode.FORBIDDEN
                return _error_response(
                    status_code=exc.status_code,
                    error_code=error_code,
                    message=str(exc.detail),
                    request=request,
                )

            with authenticated_actor_scope(actor), tenant_scope(tenant_id=tenant_id, admin_override=tenant_override):
                request.state.request_id = trace_context.request_id
                request.state.trace_id = trace_context.trace_id
                request.state.authenticated_actor = actor
                request.state.tenant_id = tenant_id
                request.state.tenant_override = tenant_override

                if (
                    resolved_config.api.rate_limit_enabled
                    and request.url.path.startswith(resolved_config.api.prefix)
                    and not request.url.path.endswith("/health")
                    and not request.url.path.endswith("/version")
                ):
                    rate_limit_key = "::".join(
                        [
                            tenant_id,
                            actor.actor_id if actor is not None else "anonymous",
                            request.method,
                            request.url.path,
                        ]
                    )
                    if not request.app.state.rate_limiter.allow(rate_limit_key):
                        return _error_response(
                            status_code=429,
                            error_code=ApiErrorCode.RATE_LIMITED,
                            message="Request rate limit exceeded.",
                            request=request,
                        )

                log_event(
                    logger,
                    logging.INFO,
                    "http_request_started",
                    method=request.method,
                    path=request.url.path,
                    actor_id=actor.actor_id if actor is not None else None,
                    tenant_id=tenant_id,
                    tenant_override=tenant_override,
                )
                try:
                    response = await call_next(request)
                except Exception:
                    log_event(
                        logger,
                        logging.ERROR,
                        "http_request_failed",
                        method=request.method,
                        path=request.url.path,
                        actor_id=actor.actor_id if actor is not None else None,
                        tenant_id=tenant_id,
                    )
                    raise
                response.headers[REQUEST_ID_HEADER_NAME] = trace_context.request_id or ""
                response.headers[TRACE_ID_HEADER_NAME] = trace_context.trace_id or ""
                response.headers[TENANT_ID_HEADER_NAME] = tenant_id
                if actor is not None and actor.session_id:
                    response.headers[SESSION_ID_HEADER_NAME] = actor.session_id
                log_event(
                    logger,
                    logging.INFO,
                    "http_request_completed",
                    method=request.method,
                    path=request.url.path,
                    status_code=response.status_code,
                    actor_id=actor.actor_id if actor is not None else None,
                    tenant_id=tenant_id,
                )
                return response

    @app.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(
            status_code=422,
            error_code=ApiErrorCode.VALIDATION_ERROR,
            message="Request validation failed.",
            request=request,
            details=_validation_details(exc),
        )

    @app.exception_handler(NotFoundError)
    async def not_found_exception_handler(request: Request, exc: NotFoundError) -> JSONResponse:
        return _error_response(
            status_code=404,
            error_code=ApiErrorCode.NOT_FOUND,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(ConflictError)
    async def conflict_exception_handler(request: Request, exc: ConflictError) -> JSONResponse:
        return _error_response(
            status_code=409,
            error_code=ApiErrorCode.CONFLICT,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(ConfigurationError)
    async def configuration_exception_handler(request: Request, exc: ConfigurationError) -> JSONResponse:
        return _error_response(
            status_code=500,
            error_code=ApiErrorCode.CONFIGURATION_ERROR,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(ContractValidationError)
    async def contract_validation_exception_handler(request: Request, exc: ContractValidationError) -> JSONResponse:
        return _error_response(
            status_code=422,
            error_code=ApiErrorCode.VALIDATION_ERROR,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(ExtractionError)
    async def extraction_exception_handler(request: Request, exc: ExtractionError) -> JSONResponse:
        return _error_response(
            status_code=422,
            error_code=ApiErrorCode.VALIDATION_ERROR,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(StorageError)
    async def storage_exception_handler(request: Request, exc: StorageError) -> JSONResponse:
        return _error_response(
            status_code=500,
            error_code=ApiErrorCode.STORAGE_ERROR,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(AgentExecutionError)
    async def agent_execution_exception_handler(request: Request, exc: AgentExecutionError) -> JSONResponse:
        return _error_response(
            status_code=422,
            error_code=ApiErrorCode.VALIDATION_ERROR,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(AuthenticationError)
    async def authentication_exception_handler(request: Request, exc: AuthenticationError) -> JSONResponse:
        return _error_response(
            status_code=401,
            error_code=ApiErrorCode.UNAUTHORIZED,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(AuthorizationError)
    async def authorization_exception_handler(request: Request, exc: AuthorizationError) -> JSONResponse:
        return _error_response(
            status_code=403,
            error_code=ApiErrorCode.FORBIDDEN,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        if exc.status_code == 401:
            code = ApiErrorCode.UNAUTHORIZED
        elif exc.status_code == 403:
            code = ApiErrorCode.FORBIDDEN
        elif exc.status_code >= 500:
            code = ApiErrorCode.INTERNAL_ERROR
        else:
            code = ApiErrorCode.VALIDATION_ERROR
        return _error_response(
            status_code=exc.status_code,
            error_code=code,
            message=str(exc.detail),
            request=request,
        )

    @app.exception_handler(CreditFlowError)
    async def creditflow_exception_handler(request: Request, exc: CreditFlowError) -> JSONResponse:
        return _error_response(
            status_code=500,
            error_code=ApiErrorCode.INTERNAL_ERROR,
            message=str(exc),
            request=request,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        log_event(
            logger,
            logging.ERROR,
            "unhandled_exception",
            error_type=exc.__class__.__name__,
        )
        return _error_response(
            status_code=500,
            error_code=ApiErrorCode.INTERNAL_ERROR,
            message=f"Unhandled application error: {exc.__class__.__name__}",
            request=request,
        )

    for router in ALL_ROUTERS:
        app.include_router(router, prefix=resolved_config.api.prefix)
    return app
