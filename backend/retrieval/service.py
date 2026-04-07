"""Retrieval service boundary and citation-formatting helpers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from backend.retrieval.models import RetrievedEvidence, RetrievalQuery, RetrievalResponse
from backend.schemas.memo import MemoCitation


class RetrievalAdapter(ABC):
    """Abstract boundary for retrieval backends."""

    @abstractmethod
    def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        """Execute a retrieval query and return typed evidence results."""

    @abstractmethod
    def healthcheck(self) -> dict[str, str]:
        """Return a small health payload for runtime diagnostics."""


@dataclass(slots=True)
class RetrievalService:
    """Service wrapper around a retrieval adapter with citation helpers."""

    adapter: RetrievalAdapter

    def retrieve(self, query: RetrievalQuery | dict[str, object]) -> RetrievalResponse:
        """Validate and execute a retrieval query."""

        validated_query = RetrievalQuery.model_validate(query)
        return self.adapter.retrieve(validated_query)

    def format_memo_citation(self, result: RetrievedEvidence | dict[str, object]) -> MemoCitation:
        """Convert a single retrieval result into a structured memo citation."""

        validated_result = RetrievedEvidence.model_validate(result)
        return validated_result.citation.to_memo_citation()

    def format_memo_citations(
        self,
        results: list[RetrievedEvidence | dict[str, object]],
        *,
        limit: int | None = None,
    ) -> list[MemoCitation]:
        """Convert retrieval results into memo citations while preserving order."""

        normalized_results = [RetrievedEvidence.model_validate(result) for result in results]
        if limit is not None:
            normalized_results = normalized_results[:limit]
        return [result.citation.to_memo_citation() for result in normalized_results]

    def healthcheck(self) -> dict[str, str]:
        """Expose retrieval backend health information."""

        return self.adapter.healthcheck()
