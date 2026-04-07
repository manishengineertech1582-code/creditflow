"""Provider-backed retrieval adapter boundary for future managed backends."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from backend.common.exceptions import ConfigurationError
from backend.retrieval.models import RetrievalQuery, RetrievalResponse
from backend.retrieval.service import RetrievalAdapter


class RetrievalProvider(Protocol):
    """Protocol implemented by future provider-backed retrieval clients."""

    provider_name: str

    def search(self, query: RetrievalQuery) -> RetrievalResponse:
        """Execute a retrieval query against the provider backend."""

    def healthcheck(self) -> dict[str, str]:
        """Return provider health metadata."""


@dataclass(slots=True)
class ProviderBackedRetrievalAdapter(RetrievalAdapter):
    """Retrieval adapter that wraps an external provider client boundary."""

    provider: RetrievalProvider

    def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        return self.provider.search(query)

    def healthcheck(self) -> dict[str, str]:
        metadata = self.provider.healthcheck()
        return {"status": metadata.get("status", "unknown"), "backend": self.provider.provider_name, **metadata}


class UnconfiguredProviderBackedRetrievalAdapter(RetrievalAdapter):
    """Honest adapter used when a provider-backed mode is requested without a real provider."""

    def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        raise ConfigurationError("Provider-backed retrieval is configured, but no provider client has been supplied.")

    def healthcheck(self) -> dict[str, str]:
        return {"status": "unavailable", "backend": "provider_boundary_unconfigured"}
