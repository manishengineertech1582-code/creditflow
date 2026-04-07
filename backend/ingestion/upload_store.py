"""Durable local uploaded-object storage boundary."""

from __future__ import annotations

import hashlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from backend.common.ids import new_prefixed_id
from backend.common.logging import get_logger, log_event
from backend.ingestion.pdf_loader import MultiStrategyDocumentExtractor
from backend.storage.models import StoredUploadedObjectRecord

logger = get_logger(__name__)


class UploadedObjectStore(ABC):
    """Abstract boundary for persisting uploaded document objects."""

    @abstractmethod
    def store(
        self,
        *,
        deal_id: str,
        borrower_id: str,
        file_name: str,
        content_type: str | None,
        file_bytes: bytes,
        uploaded_by: str | None,
    ) -> StoredUploadedObjectRecord:
        """Persist an uploaded object and return its durable metadata."""

    @abstractmethod
    def healthcheck(self) -> dict[str, str]:
        """Return a small health payload for runtime diagnostics."""


class ObjectStorageProvider(Protocol):
    """Protocol implemented by provider-backed uploaded-object stores."""

    provider_name: str

    def put_object(
        self,
        *,
        object_key: str,
        content_type: str | None,
        payload: bytes,
        metadata: dict[str, str],
    ) -> str:
        """Persist an object payload and return a durable storage URI."""

    def healthcheck(self) -> dict[str, str]:
        """Return provider health metadata."""


@dataclass(slots=True)
class LocalUploadedObjectStore(UploadedObjectStore):
    """Filesystem-backed uploaded-object store for local and pilot runs."""

    base_directory: str | Path
    extractor: MultiStrategyDocumentExtractor = field(default_factory=MultiStrategyDocumentExtractor)

    def __post_init__(self) -> None:
        self._base_directory = Path(self.base_directory).resolve()
        self._base_directory.mkdir(parents=True, exist_ok=True)

    def store(
        self,
        *,
        deal_id: str,
        borrower_id: str,
        file_name: str,
        content_type: str | None,
        file_bytes: bytes,
        uploaded_by: str | None,
    ) -> StoredUploadedObjectRecord:
        object_id = new_prefixed_id("upload")
        safe_name = Path(file_name).name or f"{object_id}.bin"
        object_directory = self._base_directory / deal_id
        object_directory.mkdir(parents=True, exist_ok=True)
        object_path = object_directory / f"{object_id}_{safe_name}"
        object_path.write_bytes(file_bytes)
        extracted_content = self.extractor.extract(
            safe_name=safe_name,
            content_type=content_type,
            file_bytes=file_bytes,
        )
        log_event(
            logger,
            logging.INFO,
            "uploaded_object_persisted",
            object_id=object_id,
            deal_id=deal_id,
            borrower_id=borrower_id,
            source_file=safe_name,
            extraction_method=extracted_content.extraction_method,
            ocr_used=extracted_content.ocr_used,
            extracted_page_count=len(extracted_content.pages),
        )
        return StoredUploadedObjectRecord(
            object_id=object_id,
            deal_id=deal_id,
            borrower_id=borrower_id,
            file_name=safe_name,
            content_type=content_type,
            byte_size=len(file_bytes),
            sha256_hex=hashlib.sha256(file_bytes).hexdigest(),
            storage_uri=str(object_path),
            storage_provider="local_disk",
            object_key=f"{deal_id}/{object_path.name}",
            uploaded_by=uploaded_by,
            extracted_text=extracted_content.extracted_text,
            extracted_pages=extracted_content.pages,
            extraction_method=extracted_content.extraction_method,
            ocr_used=extracted_content.ocr_used,
            metadata={
                "store": "local_uploaded_object_store",
                **extracted_content.metadata,
            },
        )

    def healthcheck(self) -> dict[str, str]:
        return {
            "status": "available",
            "backend": "local_uploaded_object_store",
            "base_directory": str(self._base_directory),
        }

@dataclass(slots=True)
class ProviderUploadedObjectStore(UploadedObjectStore):
    """Provider-backed uploaded-object store boundary for externalized document storage."""

    provider: ObjectStorageProvider
    object_key_prefix: str = "creditflow"
    extractor: MultiStrategyDocumentExtractor = field(default_factory=MultiStrategyDocumentExtractor)

    def store(
        self,
        *,
        deal_id: str,
        borrower_id: str,
        file_name: str,
        content_type: str | None,
        file_bytes: bytes,
        uploaded_by: str | None,
    ) -> StoredUploadedObjectRecord:
        object_id = new_prefixed_id("upload")
        safe_name = Path(file_name).name or f"{object_id}.bin"
        object_key = f"{self.object_key_prefix}/{deal_id}/{object_id}/{safe_name}"
        extracted_content = self.extractor.extract(
            safe_name=safe_name,
            content_type=content_type,
            file_bytes=file_bytes,
        )
        storage_uri = self.provider.put_object(
            object_key=object_key,
            content_type=content_type,
            payload=file_bytes,
            metadata={"deal_id": deal_id, "borrower_id": borrower_id, "uploaded_by": uploaded_by or ""},
        )
        return StoredUploadedObjectRecord(
            object_id=object_id,
            deal_id=deal_id,
            borrower_id=borrower_id,
            file_name=safe_name,
            content_type=content_type,
            byte_size=len(file_bytes),
            sha256_hex=hashlib.sha256(file_bytes).hexdigest(),
            storage_uri=storage_uri,
            storage_provider=self.provider.provider_name,
            object_key=object_key,
            uploaded_by=uploaded_by,
            extracted_text=extracted_content.extracted_text,
            extracted_pages=extracted_content.pages,
            extraction_method=extracted_content.extraction_method,
            ocr_used=extracted_content.ocr_used,
            metadata={
                "store": "provider_uploaded_object_store",
                **extracted_content.metadata,
            },
        )

    def healthcheck(self) -> dict[str, str]:
        metadata = self.provider.healthcheck()
        return {"status": metadata.get("status", "unknown"), "backend": self.provider.provider_name, **metadata}

class InMemoryObjectStorageProvider:
    """In-memory provider implementation used to exercise the externalized-upload boundary locally."""

    provider_name = "memory_object_provider"

    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def put_object(
        self,
        *,
        object_key: str,
        content_type: str | None,
        payload: bytes,
        metadata: dict[str, str],
    ) -> str:
        del content_type, metadata
        self._objects[object_key] = payload
        return f"memory://{object_key}"

    def healthcheck(self) -> dict[str, str]:
        return {
            "status": "available",
            "backend": self.provider_name,
            "object_count": str(len(self._objects)),
        }


class UnconfiguredProviderUploadedObjectStore(UploadedObjectStore):
    """Honest uploaded-object store used when external storage is requested without a provider client."""

    def store(
        self,
        *,
        deal_id: str,
        borrower_id: str,
        file_name: str,
        content_type: str | None,
        file_bytes: bytes,
        uploaded_by: str | None,
    ) -> StoredUploadedObjectRecord:
        del deal_id, borrower_id, file_name, content_type, file_bytes, uploaded_by
        from backend.common.exceptions import ConfigurationError

        raise ConfigurationError(
            "Provider-backed upload storage is configured, but no object-storage provider has been supplied."
        )

    def healthcheck(self) -> dict[str, str]:
        return {"status": "unavailable", "backend": "provider_uploaded_object_store_unconfigured"}
