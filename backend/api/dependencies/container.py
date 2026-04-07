"""Dependency wiring and service container for the FastAPI runtime."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from backend.api.auth.session_manager import SessionManager
from backend.common.enums import RetrievalBackendKind, StorageBackendKind, UploadStorageBackendKind
from backend.common.exceptions import ConfigurationError
from backend.config import ApplicationConfig, load_application_config
from backend.ingestion import (
    DocumentIngestionService,
    InMemoryObjectStorageProvider,
    LocalDocumentNormalizationPipeline,
    LocalUploadedObjectStore,
    ProviderUploadedObjectStore,
    UnconfiguredProviderUploadedObjectStore,
)
from backend.retrieval import (
    InMemoryVectorSearchProvider,
    LocalRetrievalAdapter,
    ProviderVectorRetrievalAdapter,
    RetrievalService,
    UnconfiguredProviderBackedRetrievalAdapter,
    UnconfiguredVectorRetrievalAdapter,
)
from backend.services import (
    AgentOrchestrationService,
    AnalystActionService,
    DealIntakeService,
    MemoAssemblyService,
    MemoService,
    RunManagementService,
    UnderwritingService,
)
from backend.storage import (
    AnalystActionRepository,
    DocumentRepository,
    FileBackedStorageAdapter,
    InMemoryStorageAdapter,
    MemoRepository,
    PostgresCompatibleStorageAdapter,
    RunRepository,
    SQLiteStorageAdapter,
    StorageAdapter,
    UploadedObjectRepository,
)


@dataclass(slots=True)
class ServiceContainer:
    """Typed dependency container shared across FastAPI routes."""

    config: ApplicationConfig
    session_manager: SessionManager
    storage: StorageAdapter
    document_repository: DocumentRepository
    uploaded_object_repository: UploadedObjectRepository
    analyst_action_repository: AnalystActionRepository
    run_repository: RunRepository
    memo_repository: MemoRepository
    document_ingestion_service: DocumentIngestionService
    retrieval_service: RetrievalService
    deal_intake_service: DealIntakeService
    memo_service: MemoService
    analyst_action_service: AnalystActionService
    agent_orchestration_service: AgentOrchestrationService
    memo_assembly_service: MemoAssemblyService
    run_management_service: RunManagementService
    underwriting_service: UnderwritingService


def _build_storage(config: ApplicationConfig) -> StorageAdapter:
    """Construct the configured local storage adapter."""

    if config.storage.development_backend == StorageBackendKind.IN_MEMORY:
        return InMemoryStorageAdapter()
    if config.storage.development_backend == StorageBackendKind.FILE_BACKED:
        return FileBackedStorageAdapter(config.storage.local_data_directory)
    if config.storage.development_backend == StorageBackendKind.SQLITE:
        return SQLiteStorageAdapter(config.storage.sqlite_database_path)
    if config.storage.development_backend == StorageBackendKind.POSTGRES_COMPATIBLE:
        return PostgresCompatibleStorageAdapter(config.storage.database_url)
    raise ConfigurationError(
        f"Unsupported development storage backend: {config.storage.development_backend.value}"
    )


def _build_uploaded_object_store(config: ApplicationConfig):
    """Construct the configured uploaded-object storage boundary."""

    if config.storage.upload_backend_kind == UploadStorageBackendKind.LOCAL_DISK:
        return LocalUploadedObjectStore(config.storage.uploads_directory)
    if config.storage.upload_backend_kind == UploadStorageBackendKind.PROVIDER_BOUNDARY:
        if config.storage.object_storage_provider_name in {"memory", "in_memory"}:
            return ProviderUploadedObjectStore(
                provider=InMemoryObjectStorageProvider(),
                object_key_prefix=config.storage.object_storage_prefix,
            )
        return UnconfiguredProviderUploadedObjectStore()
    raise ConfigurationError(
        f"Unsupported upload storage backend kind: {config.storage.upload_backend_kind.value}"
    )


def _build_retrieval_service(
    *,
    config: ApplicationConfig,
    document_repository: DocumentRepository,
) -> RetrievalService:
    """Construct the configured retrieval service boundary."""

    if config.retrieval.backend_kind == RetrievalBackendKind.LOCAL:
        return RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository))
    if config.retrieval.backend_kind == RetrievalBackendKind.VECTOR_PROVIDER:
        if config.retrieval.provider_name in {"memory", "in_memory"}:
            return RetrievalService(
                adapter=ProviderVectorRetrievalAdapter(
                    provider=InMemoryVectorSearchProvider(document_repository=document_repository)
                )
            )
        return RetrievalService(adapter=UnconfiguredVectorRetrievalAdapter())
    if config.retrieval.backend_kind == RetrievalBackendKind.PROVIDER_BOUNDARY:
        return RetrievalService(adapter=UnconfiguredProviderBackedRetrievalAdapter())
    raise ConfigurationError(f"Unsupported retrieval backend kind: {config.retrieval.backend_kind.value}")


def build_service_container(config: ApplicationConfig | None = None) -> ServiceContainer:
    """Construct the shared service container for a FastAPI application instance."""

    resolved_config = config or load_application_config()
    session_manager = SessionManager(auth_config=resolved_config.auth)
    storage = _build_storage(resolved_config)
    document_repository = DocumentRepository(storage=storage)
    uploaded_object_repository = UploadedObjectRepository(storage=storage)
    analyst_action_repository = AnalystActionRepository(storage=storage)
    run_repository = RunRepository(storage=storage)
    memo_repository = MemoRepository(storage=storage)
    document_ingestion_service = DocumentIngestionService(
        pipeline=LocalDocumentNormalizationPipeline(),
        document_repository=document_repository,
        uploaded_object_repository=uploaded_object_repository,
        uploaded_object_store=_build_uploaded_object_store(resolved_config),
    )
    retrieval_service = _build_retrieval_service(config=resolved_config, document_repository=document_repository)
    agent_orchestration_service = AgentOrchestrationService(
        config=resolved_config,
        document_repository=document_repository,
        retrieval_service=retrieval_service,
    )
    memo_assembly_service = MemoAssemblyService()
    run_management_service = RunManagementService(config=resolved_config, storage=storage)
    deal_intake_service = DealIntakeService(storage=storage, document_ingestion_service=document_ingestion_service)
    memo_service = MemoService(
        memo_repository=memo_repository,
        run_repository=run_repository,
        analyst_action_repository=analyst_action_repository,
    )
    analyst_action_service = AnalystActionService(
        memo_repository=memo_repository,
        analyst_action_repository=analyst_action_repository,
    )
    underwriting_service = UnderwritingService(
        storage=storage,
        run_repository=run_repository,
        memo_repository=memo_repository,
        agent_orchestration_service=agent_orchestration_service,
        run_management_service=run_management_service,
        memo_assembly_service=memo_assembly_service,
    )
    return ServiceContainer(
        config=resolved_config,
        session_manager=session_manager,
        storage=storage,
        document_repository=document_repository,
        uploaded_object_repository=uploaded_object_repository,
        analyst_action_repository=analyst_action_repository,
        run_repository=run_repository,
        memo_repository=memo_repository,
        document_ingestion_service=document_ingestion_service,
        retrieval_service=retrieval_service,
        deal_intake_service=deal_intake_service,
        memo_service=memo_service,
        analyst_action_service=analyst_action_service,
        agent_orchestration_service=agent_orchestration_service,
        memo_assembly_service=memo_assembly_service,
        run_management_service=run_management_service,
        underwriting_service=underwriting_service,
    )


def get_container(request: Request) -> ServiceContainer:
    """Return the application-scoped dependency container."""

    return request.app.state.container


def get_deal_intake_service(request: Request) -> DealIntakeService:
    """Resolve the deal intake service from the application container."""

    return get_container(request).deal_intake_service


def get_underwriting_service(request: Request) -> UnderwritingService:
    """Resolve the underwriting service from the application container."""

    return get_container(request).underwriting_service


def get_memo_service(request: Request) -> MemoService:
    """Resolve the memo retrieval service from the application container."""

    return get_container(request).memo_service


def get_analyst_action_service(request: Request) -> AnalystActionService:
    """Resolve the analyst action service from the application container."""

    return get_container(request).analyst_action_service
