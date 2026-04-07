"""Shared exceptions for foundation-layer contract and configuration failures."""

from __future__ import annotations


class CreditFlowError(Exception):
    """Base exception for CreditFlow foundation and runtime layers."""


class ConfigurationError(CreditFlowError):
    """Raised when static or environment-backed configuration is invalid."""


class ContractValidationError(CreditFlowError):
    """Raised when a shared contract cannot be validated safely."""


class ExtractionError(CreditFlowError):
    """Raised when uploaded source material cannot be extracted into grounded evidence."""


class IdentifierGenerationError(CreditFlowError):
    """Raised when a deterministic identifier cannot be generated."""


class NotFoundError(CreditFlowError):
    """Raised when a requested runtime artifact or record cannot be found."""


class ConflictError(CreditFlowError):
    """Raised when a create or update request conflicts with existing state."""


class StorageError(CreditFlowError):
    """Raised when the active development storage adapter cannot complete an operation."""


class ServiceError(CreditFlowError):
    """Raised when a runtime service cannot complete a requested operation safely."""


class EvaluationError(CreditFlowError):
    """Raised when a local evaluation dataset or runner cannot be executed safely."""


class AuthenticationError(CreditFlowError):
    """Raised when a protected route receives no valid authentication context."""


class AuthorizationError(CreditFlowError):
    """Raised when an authenticated actor lacks required permissions."""
