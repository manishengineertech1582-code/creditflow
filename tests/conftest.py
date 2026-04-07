"""Shared fixtures for integration and smoke validation."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest


def _ensure_workspace_site_packages() -> None:
    """Expose repo-local virtualenv packages to the default host interpreter."""

    repo_root = Path(__file__).resolve().parent.parent
    for candidate in (
        repo_root / ".venv" / "Lib" / "site-packages",
        repo_root / ".venv" / "lib" / "site-packages",
    ):
        candidate_str = str(candidate)
        if candidate.exists() and candidate_str not in sys.path:
            sys.path.insert(0, candidate_str)


_ensure_workspace_site_packages()

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.config import load_application_config


@pytest.fixture
def app():
    """Create a fresh FastAPI application instance per test."""

    return create_app(load_application_config())


@pytest.fixture
def client(app):
    """Create a fresh test client bound to a single app instance."""

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers() -> dict[str, str]:
    """Return canonical pilot auth headers for protected route tests."""

    return {"Authorization": "Bearer pilot-analyst-token"}


@pytest.fixture
def admin_headers() -> dict[str, str]:
    """Return admin auth headers for privileged test flows."""

    return {"Authorization": "Bearer pilot-admin-token"}


@pytest.fixture
def viewer_headers() -> dict[str, str]:
    """Return viewer auth headers for read-only RBAC tests."""

    return {"Authorization": "Bearer pilot-viewer-token"}


@pytest.fixture
def tenant_alpha_headers() -> dict[str, str]:
    """Return analyst auth headers scoped to tenant alpha."""

    return {"Authorization": "Bearer tenant-alpha-analyst-token"}


@pytest.fixture
def tenant_beta_headers() -> dict[str, str]:
    """Return analyst auth headers scoped to tenant beta."""

    return {"Authorization": "Bearer tenant-beta-analyst-token"}


@pytest.fixture
def source_document_api_payload() -> dict[str, object]:
    """Return a canonical API payload for a source document."""

    return {
        "document_id": "doc_api_001",
        "document_type": "credit_agreement",
        "document_version": "v1",
        "file_name": "credit_agreement.pdf",
        "section_refs": ["section_1"],
        "page_refs": [4],
        "extensions": {
            "company_name": "Acme Corp",
            "filing_date": "2026-03-27",
            "sections": [
                {
                    "section_id": "financial_snapshot",
                    "title": "Financial Snapshot",
                    "text": (
                        "Revenue 200.0 EBITDA 62.5 Total Debt 200.0 "
                        "Interest Expense 10.0 Scheduled Principal 10.0 Liquidity 30.0"
                    ),
                    "page_refs": [4],
                },
                {
                    "section_id": "covenant_grid",
                    "title": "Covenant Grid",
                    "text": "Maximum leverage 4.50 Minimum DSCR 1.20",
                    "page_refs": [5],
                },
                {
                    "section_id": "industry_context",
                    "title": "Industry Context",
                    "text": "Commercial Services sector shows stable demand and moderate pricing pressure.",
                    "page_refs": [6],
                },
            ],
        },
    }


@pytest.fixture
def deal_intake_api_payload(source_document_api_payload: dict[str, object]) -> dict[str, object]:
    """Return a canonical deal intake request payload."""

    return {
        "borrower_id": "borrower_api_001",
        "deal_name": "Acme Senior Secured Term Loan",
        "source_documents": [source_document_api_payload],
        "submitted_by": "integration-test",
        "extensions": {
            "sector": "Commercial Services",
            "geography": "US",
            "reporting_period": "LTM",
            "measurement_date": "2026-03-27",
            "currency": "USD",
        },
    }
