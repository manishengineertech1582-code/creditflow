"""Vector-provider retrieval adapter boundary for scalable retrieval backends."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from backend.common.exceptions import ConfigurationError
from backend.retrieval.local_adapter import LocalRetrievalAdapter
from backend.retrieval.models import RetrievalQuery, RetrievalResponse
from backend.retrieval.service import RetrievalAdapter
from backend.storage.document_repository import DocumentRepository


class VectorSearchProvider(Protocol):
    """Protocol implemented by scalable vector-search providers."""

    provider_name: str

    def search(self, query: RetrievalQuery) -> RetrievalResponse:
        """Execute a vector or hybrid retrieval query."""

    def healthcheck(self) -> dict[str, str]:
        """Return provider health metadata."""


@dataclass(slots=True)
class ProviderVectorRetrievalAdapter(RetrievalAdapter):
    """Retrieval adapter that wraps a provider-backed vector search client."""

    provider: VectorSearchProvider

    def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        return self.provider.search(query)

    def healthcheck(self) -> dict[str, str]:
        metadata = self.provider.healthcheck()
        return {"status": metadata.get("status", "unknown"), "backend": self.provider.provider_name, **metadata}


@dataclass(slots=True)
class InMemoryVectorSearchProvider:
    """Local provider implementation used to exercise the scalable retrieval boundary in tests."""

    document_repository: DocumentRepository
    provider_name: str = "memory_vector_provider"

    def search(self, query: RetrievalQuery) -> RetrievalResponse:
        response = LocalRetrievalAdapter(document_repository=self.document_repository).retrieve(query)
        enriched_results = [
            result.model_copy(
                update={
                    "metadata": {
                        **result.metadata,
                        "retrieval_mode": "vector_provider_simulation",
                        "provider_name": self.provider_name,
                    }
                },
                deep=True,
            )
            for result in response.results
        ]
        return response.model_copy(update={"results": enriched_results}, deep=True)

    def healthcheck(self) -> dict[str, str]:
        return {"status": "available", "backend": self.provider_name, "mode": "vector_provider_simulation"}


class UnconfiguredVectorRetrievalAdapter(RetrievalAdapter):
    """Honest adapter used when scalable retrieval is requested without a provider client."""

    def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        raise ConfigurationError("Vector-provider retrieval is configured, but no provider client has been supplied.")

    def healthcheck(self) -> dict[str, str]:
        return {"status": "unavailable", "backend": "vector_provider_unconfigured"}
