"""Integration tests for file upload through underwriting execution."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import fitz

from backend.api.app import create_app
from backend.common.enums import RetrievalBackendKind, StorageBackendKind, UploadStorageBackendKind
from backend.common.ids import new_prefixed_id
from backend.common.tenancy import tenant_scope
from backend.config import load_application_config


def _pdf_bytes(text: str) -> bytes:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    payload = document.tobytes()
    document.close()
    return payload


def test_file_upload_flow_reaches_underwriting_and_document_backed_memo(client, auth_headers: dict[str, str]) -> None:
    deal_response = client.post(
        "/api/v1/deals",
        json={
            "borrower_id": "borrower_upload_001",
            "deal_name": "Upload Flow Deal",
            "source_documents": [],
            "extensions": {
                "sector": "Commercial Services",
                "geography": "US",
                "reporting_period": "LTM",
                "measurement_date": "2026-03-28",
                "currency": "USD",
            },
        },
    )
    assert deal_response.status_code == 201
    assert deal_response.json()["status"] == "RECEIVED"
    deal_id = deal_response.json()["deal_id"]

    upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={
            "document_type": "credit_agreement",
            "document_version": "v1",
            "company_name": "Upload Flow Holdings",
            "filing_date": "2026-03-28",
        },
        files={
            "document_file": (
                "credit_agreement.txt",
                (
                    b"Revenue 200.0 EBITDA 62.5 Total Debt 200.0 Interest Expense 10.0 "
                    b"Amounts due within one year 10.0 Cash and cash equivalents 30.0 "
                    b"Maximum Leverage 4.50 Minimum DSCR 1.20"
                ),
                "text/plain",
            )
        },
    )
    assert upload_response.status_code == 201
    uploaded_document_id = upload_response.json()["document_id"]

    market_upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={
            "document_type": "market_report",
            "document_version": "v1",
            "company_name": "Upload Flow Holdings",
            "filing_date": "2026-03-28",
        },
        files={
            "document_file": (
                "market_report.txt",
                b"Commercial Services sector outlook remains stable with healthy demand and moderate margin pressure.",
                "text/plain",
            )
        },
    )
    assert market_upload_response.status_code == 201

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})

    assert run_response.status_code == 201
    body = run_response.json()
    assert body["memo"]["citations"]
    assert any(citation["document_id"] == uploaded_document_id for citation in body["memo"]["citations"])
    assert body["critic_assessment"] is not None


def test_pdf_upload_flow_extracts_real_pdf_text_and_surfaces_extraction_provenance(
    client,
    auth_headers: dict[str, str],
) -> None:
    deal_response = client.post(
        "/api/v1/deals",
        json={
            "borrower_id": "borrower_upload_pdf_001",
            "deal_name": "PDF Upload Flow Deal",
            "source_documents": [],
            "extensions": {
                "sector": "Commercial Services",
                "geography": "US",
                "reporting_period": "LTM",
                "measurement_date": "2026-03-28",
                "currency": "USD",
            },
        },
    )
    deal_id = deal_response.json()["deal_id"]

    pdf_upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={
            "document_type": "credit_agreement",
            "document_version": "v1",
            "company_name": "Upload Flow Holdings",
            "filing_date": "2026-03-28",
        },
        files={
            "document_file": (
                "credit_agreement.pdf",
                _pdf_bytes(
                    "Revenue 205.0 EBITDA 64.0 Total Debt 198.0 Interest Expense 9.5 "
                    "Scheduled Principal 9.0 Liquidity 31.0 Maximum Leverage 4.50 Minimum DSCR 1.20"
                ),
                "application/pdf",
            )
        },
    )

    assert pdf_upload_response.status_code == 201
    normalized = pdf_upload_response.json()["normalized_source_document"]
    assert normalized["extensions"]["extraction_method"] in {"pdfplumber", "pymupdf"}
    assert normalized["extensions"]["ocr_used"] is False
    assert normalized["extensions"]["extraction_metadata"]["attempted_methods"]

    market_upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={
            "document_type": "market_report",
            "document_version": "v1",
            "company_name": "Upload Flow Holdings",
            "filing_date": "2026-03-28",
        },
        files={
            "document_file": (
                "market_report.txt",
                b"Commercial Services sector outlook remains stable with healthy demand and moderate margin pressure.",
                "text/plain",
            )
        },
    )
    assert market_upload_response.status_code == 201

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})

    assert run_response.status_code == 201
    financial_citation = run_response.json()["memo"]["financial_analysis_section"]["citations"][0]
    assert financial_citation["page_number"] == 1
    assert financial_citation["extraction_method"] in {"pdfplumber", "pymupdf"}
    assert financial_citation["ocr_used"] is False


def test_new_deal_with_audited_financials_only_completes_with_explicit_covenant_warning(
    client,
    auth_headers: dict[str, str],
) -> None:
    deal_response = client.post(
        "/api/v1/deals",
        json={
            "borrower_id": "borrower_upload_hca_like_001",
            "deal_name": "HCA FY2025 Annual Report Review",
            "source_documents": [],
            "extensions": {
                "sector": "Healthcare",
                "geography": "United States",
                "reporting_period": "LTM",
                "measurement_date": "2026-03-28",
                "currency": "USD",
            },
        },
    )
    assert deal_response.status_code == 201
    deal_id = deal_response.json()["deal_id"]
    assert deal_id

    pdf_upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={
            "document_type": "audited_financials",
            "document_version": "v1",
            "company_name": "HCA Healthcare",
            "filing_date": "2026-03-28",
            "sector": "Healthcare",
            "geography": "United States",
        },
        files={
            "document_file": (
                "annual_report.pdf",
                _pdf_bytes(
                    "Revenue 205.0 EBITDA 64.0 Total Debt 198.0 Interest Expense 9.5 "
                    "Scheduled Principal 9.0 Liquidity 31.0 Healthcare sector outlook remains stable "
                    "with healthy demand, competitive reimbursement dynamics, and moderate margin pressure."
                ),
                "application/pdf",
            )
        },
    )
    assert pdf_upload_response.status_code == 201

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})

    assert run_response.status_code == 201
    body = run_response.json()
    assert body["deal_id"] == deal_id
    assert body["workflow_id"]
    assert body["warnings"] == [
        "Skipped covenant_compliance because no credit agreement or compliance certificate is registered for this deal."
    ]
    assert [step["agent_name"] for step in body["orchestration"]["steps"]] == [
        "financial_analyst",
        "industry_risk",
        "critic_qa",
    ]
    assert body["memo"]["recommendation"] == (
        "Proceed to analyst review with explicit evidence limits. Certain analyses were skipped because required source documents were not uploaded."
    )
    assert body["memo"]["covenant_section"]["summary"].startswith(
        "Covenant compliance was not executed because no credit agreement or compliance certificate was uploaded"
    )
    assert body["memo"]["covenant_section"]["attributed_values"] == []
    assert body["memo"]["skipped_analyses"] == [
        {
            "analysis_id": "covenant_compliance",
            "analysis_label": "Covenant compliance",
            "reason": "No credit agreement or compliance certificate was uploaded for this deal.",
            "required_document_types": ["credit_agreement", "compliance_certificate"],
            "blocking": False,
            "call_to_action": "Upload a credit agreement or compliance certificate to complete covenant analysis.",
        }
    ]
    assert body["critic_assessment"]["issues_detected"] == []


def test_underwriting_returns_explicit_agent_error_when_covenant_agent_is_requested_without_covenant_docs(
    client,
    auth_headers: dict[str, str],
) -> None:
    deal_response = client.post(
        "/api/v1/deals",
        json={
            "borrower_id": "borrower_upload_hca_like_002",
            "deal_name": "HCA FY2025 Annual Report Review Explicit Covenant",
            "source_documents": [],
            "extensions": {
                "sector": "Healthcare",
                "geography": "United States",
                "reporting_period": "LTM",
                "measurement_date": "2026-03-28",
                "currency": "USD",
            },
        },
    )
    deal_id = deal_response.json()["deal_id"]

    upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={
            "document_type": "audited_financials",
            "document_version": "v1",
            "company_name": "HCA Healthcare",
            "filing_date": "2026-03-28",
            "sector": "Healthcare",
            "geography": "United States",
        },
        files={
            "document_file": (
                "annual_report.pdf",
                _pdf_bytes(
                    "Revenue 205.0 EBITDA 64.0 Total Debt 198.0 Interest Expense 9.5 "
                    "Scheduled Principal 9.0 Liquidity 31.0 Healthcare sector outlook remains stable "
                    "with healthy demand and moderate margin pressure."
                ),
                "application/pdf",
            )
        },
    )
    assert upload_response.status_code == 201

    run_response = client.post(
        "/api/v1/underwriting/runs",
        json={
            "deal_id": deal_id,
            "requested_agents": ["financial_analyst", "covenant_compliance"],
        },
    )

    assert run_response.status_code == 422
    assert run_response.json()["message"] == (
        "Requested agent 'covenant_compliance' requires a registered credit agreement or compliance certificate. "
        "Upload a covenant source document before running covenant analysis."
    )


def test_file_upload_flow_supports_provider_backed_externalized_storage(
    tenant_alpha_headers: dict[str, str],
) -> None:
    workspace_root = Path("data") / "test_phase8_uploads" / new_prefixed_id("upload")
    workspace_root.mkdir(parents=True, exist_ok=True)
    base_config = load_application_config()
    configured = base_config.model_copy(
        update={
            "storage": base_config.storage.model_copy(
                update={
                    "development_backend": StorageBackendKind.POSTGRES_COMPATIBLE,
                    "database_url": f"sqlite:///{(workspace_root / 'creditflow_upload_provider.db').as_posix()}",
                    "upload_backend_kind": UploadStorageBackendKind.PROVIDER_BOUNDARY,
                    "object_storage_provider_name": "memory",
                },
                deep=True,
            ),
            "retrieval": base_config.retrieval.model_copy(
                update={"backend_kind": RetrievalBackendKind.VECTOR_PROVIDER, "provider_name": "memory"},
                deep=True,
            ),
        },
        deep=True,
    )

    app = create_app(configured)
    with TestClient(app) as client:
        deal_response = client.post(
            "/api/v1/deals",
            headers=tenant_alpha_headers,
            json={
                "borrower_id": "borrower_upload_ext_001",
                "deal_name": "External Upload Deal",
                "source_documents": [],
                "extensions": {
                    "sector": "Commercial Services",
                    "geography": "US",
                    "reporting_period": "LTM",
                    "measurement_date": "2026-03-28",
                    "currency": "USD",
                },
            },
        )
        deal_id = deal_response.json()["deal_id"]
        upload_response = client.post(
            f"/api/v1/deals/{deal_id}/documents/uploads",
            headers=tenant_alpha_headers,
            data={"document_type": "credit_agreement", "document_version": "v1"},
            files={"document_file": ("credit_agreement.txt", b"Revenue=210 EBITDA=61 Total_Debt=180", "text/plain")},
        )

        assert upload_response.status_code == 201
        with tenant_scope(tenant_id="tenant_alpha"):
            uploaded_object = app.state.container.uploaded_object_repository.list_for_deal(deal_id)[0]
        assert uploaded_object.storage_uri.startswith("memory://")
