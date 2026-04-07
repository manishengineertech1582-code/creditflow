"""Citation-aware retrieval exports."""

from backend.retrieval.local_adapter import LocalRetrievalAdapter
from backend.retrieval.models import CitationReference, RetrievedEvidence, RetrievalMetadataFilter, RetrievalQuery, RetrievalResponse
from backend.retrieval.provider_adapter import (
    ProviderBackedRetrievalAdapter,
    RetrievalProvider,
    UnconfiguredProviderBackedRetrievalAdapter,
)
from backend.retrieval.service import RetrievalAdapter, RetrievalService
from backend.retrieval.vector_adapter import (
    InMemoryVectorSearchProvider,
    ProviderVectorRetrievalAdapter,
    UnconfiguredVectorRetrievalAdapter,
    VectorSearchProvider,
)

__all__ = [
    "CitationReference",
    "LocalRetrievalAdapter",
    "ProviderBackedRetrievalAdapter",
    "ProviderVectorRetrievalAdapter",
    "RetrievedEvidence",
    "RetrievalAdapter",
    "RetrievalMetadataFilter",
    "RetrievalProvider",
    "RetrievalQuery",
    "RetrievalResponse",
    "RetrievalService",
    "UnconfiguredProviderBackedRetrievalAdapter",
    "UnconfiguredVectorRetrievalAdapter",
    "VectorSearchProvider",
    "InMemoryVectorSearchProvider",
]
