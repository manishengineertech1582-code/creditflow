import { describe, expect, it, vi } from "vitest";

import { ApiClientError, CreditFlowApiClient } from "../../src/services/api";
import {
  sampleAnalystActionResponse,
  sampleDocumentUploadResponse,
  sampleMemoRetrievalResponse,
  sampleUnderwritingRunResponse,
} from "./fixtures";

describe("CreditFlowApiClient", () => {
  it("returns typed underwriting run responses", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(JSON.stringify(sampleUnderwritingRunResponse), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    });

    const client = new CreditFlowApiClient("http://localhost:8000/api/v1", fetchMock as typeof fetch);
    const response = await client.runUnderwriting({ deal_id: "deal_001" });

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/underwriting/runs",
      expect.objectContaining({ method: "POST" }),
    );
    expect(response.memo_id).toBe(sampleUnderwritingRunResponse.memo_id);
    expect(response.critic_assessment?.issues_detected[0]?.issue_id).toBe("critic_issue_001");
  });

  it("forwards tenant headers when configured", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(JSON.stringify(sampleUnderwritingRunResponse), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    });

    const client = new CreditFlowApiClient(
      "http://localhost:8000/api/v1",
      fetchMock as typeof fetch,
      "tenant-alpha-analyst-token",
      "tenant_alpha",
    );
    await client.runUnderwriting({ deal_id: "deal_001" });

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/underwriting/runs",
      expect.objectContaining({
        headers: expect.any(Headers),
      }),
    );
    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit).headers as Headers;
    expect(headers.get("Authorization")).toBe("Bearer tenant-alpha-analyst-token");
    expect(headers.get("X-CreditFlow-Tenant-ID")).toBe("tenant_alpha");
  });

  it("uploads multipart documents without forcing a json content type", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(JSON.stringify(sampleDocumentUploadResponse), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    });

    const client = new CreditFlowApiClient("http://localhost:8000/api/v1", fetchMock as typeof fetch);
    const file = new File(["agreement"], "credit_agreement.txt", { type: "text/plain" });
    const response = await client.uploadDocument({
      deal_id: "deal_001",
      document_type: "credit_agreement",
      document_version: "v1",
      document_file: file,
      company_name: "Acme Corp",
    });

    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(request.method).toBe("POST");
    expect(request.body).toBeInstanceOf(FormData);
    const headers = request.headers as Headers;
    expect(headers.get("Content-Type")).toBeNull();
    expect(response.document_id).toBe("doc_uploaded_001");
  });

  it("persists analyst actions with typed request payloads", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(JSON.stringify(sampleAnalystActionResponse), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    });

    const client = new CreditFlowApiClient("http://localhost:8000/api/v1", fetchMock as typeof fetch);
    const response = await client.createAnalystAction("memo_001", {
      decision: "ACCEPT",
      subject_type: "MEMO",
      subject_id: null,
      rationale: "Approved",
      edited_payload: {},
    });

    expect(response.action_id).toBe("action_001");
    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/memos/memo_001/analyst-actions",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("throws structured API client errors", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(
        JSON.stringify({
          error_code: "NOT_FOUND",
          message: "Memo 'missing' was not found.",
          request_id: "http_404",
          details: [],
        }),
        {
          status: 404,
          headers: { "Content-Type": "application/json" },
        },
      );
    });

    const client = new CreditFlowApiClient("http://localhost:8000/api/v1", fetchMock as typeof fetch);

    await expect(client.getMemo("missing")).rejects.toEqual(
      expect.objectContaining<ApiClientError>({
        name: "ApiClientError",
        statusCode: 404,
        payload: expect.objectContaining({ message: "Memo 'missing' was not found." }),
      }),
    );
  });

  it("surfaces non-json error bodies without collapsing into a parse failure", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(
        "Covenant compliance requires a credit agreement or compliance certificate.",
        {
          status: 422,
          headers: { "Content-Type": "text/plain" },
        },
      );
    });

    const client = new CreditFlowApiClient("http://localhost:8000/api/v1", fetchMock as typeof fetch);

    await expect(client.runUnderwriting({ deal_id: "deal_001" })).rejects.toEqual(
      expect.objectContaining<ApiClientError>({
        name: "ApiClientError",
        statusCode: 422,
        message: "Covenant compliance requires a credit agreement or compliance certificate.",
        payload: null,
      }),
    );
  });

  it("retrieves memo payloads with citations", async () => {
    const fetchMock = vi.fn(async () => {
      return new Response(JSON.stringify(sampleMemoRetrievalResponse), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });

    const client = new CreditFlowApiClient("http://localhost:8000/api/v1", fetchMock as typeof fetch);
    const response = await client.getMemo("memo_001");

    expect(response.payload.deal_summary.citations[0]?.citation_id).toContain("cite::");
  });
});
