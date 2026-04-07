import type {
  AnalystActionRequest,
  AnalystActionResponse,
  ApiErrorResponse,
  ClientSessionContext,
  DealIntakeRequest,
  DealIntakeResponse,
  DocumentUploadRequest,
  DocumentUploadResponse,
  HealthResponse,
  MemoRetrievalResponse,
  UnderwritingRunRequest,
  UnderwritingRunResponse,
  VersionResponse,
} from "./types";

const DEFAULT_API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
const DEFAULT_API_AUTH_TOKEN = import.meta.env.VITE_API_AUTH_TOKEN ?? "";
const DEFAULT_API_TENANT_ID = import.meta.env.VITE_API_TENANT_ID ?? "";
const DEFAULT_API_USER_NAME = import.meta.env.VITE_API_USER_NAME ?? "";

const TOKEN_LABELS: Record<string, string> = {
  "pilot-analyst-token": "Pilot Analyst",
  "pilot-admin-token": "Pilot Admin",
  "pilot-viewer-token": "Pilot Viewer",
  "tenant-alpha-analyst-token": "Tenant Alpha Analyst",
  "tenant-beta-analyst-token": "Tenant Beta Analyst",
};

export class ApiClientError extends Error {
  readonly statusCode: number;
  readonly payload: ApiErrorResponse | null;

  constructor(message: string, statusCode: number, payload: ApiErrorResponse | null) {
    super(message);
    this.name = "ApiClientError";
    this.statusCode = statusCode;
    this.payload = payload;
  }
}

export class CreditFlowApiClient {
  private readonly baseUrl: string;
  private readonly fetchImpl: typeof fetch;
  private readonly authToken: string;
  private readonly tenantId: string;
  private readonly userName: string;

  constructor(
  baseUrl: string = DEFAULT_API_BASE_URL,
  fetchImpl?: typeof fetch,
  authToken: string = DEFAULT_API_AUTH_TOKEN,
  tenantId: string = DEFAULT_API_TENANT_ID,
  userName: string = DEFAULT_API_USER_NAME,
) {
  this.baseUrl = baseUrl.replace(/\/$/, "");
  this.fetchImpl = fetchImpl ?? globalThis.fetch.bind(globalThis);
  this.authToken = authToken;
  this.tenantId = tenantId;
  this.userName = userName;
}

  
  withSession(
    authToken: string,
    tenantId: string = this.tenantId,
    userName: string = this.userName,
  ): CreditFlowApiClient {
    return new CreditFlowApiClient(this.baseUrl, this.fetchImpl, authToken, tenantId, userName);
  }

  getSessionContext(): ClientSessionContext {
    return {
      authTokenPresent: this.authToken.length > 0,
      tenantId: this.tenantId || null,
      actorLabel:
        this.userName || TOKEN_LABELS[this.authToken] || (this.authToken ? "Authenticated Analyst" : "Guest Session"),
    };
  }

  async getHealth(): Promise<HealthResponse> {
    return this.request<HealthResponse>("/health");
  }

  async getVersion(): Promise<VersionResponse> {
    return this.request<VersionResponse>("/version");
  }

  async getDeal(dealId: string): Promise<DealIntakeResponse> {
    return this.request<DealIntakeResponse>(`/deals/${dealId}`);
  }

  async intakeDeal(payload: DealIntakeRequest): Promise<DealIntakeResponse> {
    return this.request<DealIntakeResponse>("/deals", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async uploadDocument(payload: DocumentUploadRequest): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.set("document_type", payload.document_type);
    formData.set("document_version", payload.document_version);
    if (payload.company_name) {
      formData.set("company_name", payload.company_name);
    }
    if (payload.filing_date) {
      formData.set("filing_date", payload.filing_date);
    }
    if (payload.sector) {
      formData.set("sector", payload.sector);
    }
    if (payload.geography) {
      formData.set("geography", payload.geography);
    }
    formData.set("document_file", payload.document_file, payload.document_file.name);

    return this.request<DocumentUploadResponse>(
      `/deals/${payload.deal_id}/documents/uploads`,
      {
        method: "POST",
        body: formData,
      },
      { jsonBody: false },
    );
  }

  async runUnderwriting(payload: UnderwritingRunRequest): Promise<UnderwritingRunResponse> {
    return this.request<UnderwritingRunResponse>("/underwriting/runs", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async getMemo(memoId: string): Promise<MemoRetrievalResponse> {
    return this.request<MemoRetrievalResponse>(`/memos/${memoId}`);
  }

  async createAnalystAction(
    memoId: string,
    payload: AnalystActionRequest,
  ): Promise<AnalystActionResponse> {
    return this.request<AnalystActionResponse>(`/memos/${memoId}/analyst-actions`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async listAnalystActions(memoId: string): Promise<AnalystActionResponse[]> {
    return this.request<AnalystActionResponse[]>(`/memos/${memoId}/analyst-actions`);
  }

  private async request<T>(
    path: string,
    init: RequestInit = {},
    options: { jsonBody?: boolean } = {},
  ): Promise<T> {
    const headers = new Headers(init.headers ?? {});
    if (options.jsonBody ?? !(init.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }
    if (this.authToken) {
      headers.set("Authorization", `Bearer ${this.authToken}`);
    }
    if (this.tenantId) {
      headers.set("X-CreditFlow-Tenant-ID", this.tenantId);
    }

    const response = await this.fetchImpl(`${this.baseUrl}${path}`, {
      ...init,
      headers,
    });

    const text = await response.text();
    let payload: unknown = null;
    if (text.length > 0) {
      try {
        payload = JSON.parse(text) as unknown;
      } catch {
        if (!response.ok) {
          throw new ApiClientError(
            text.trim() || `Request failed with status ${response.status}.`,
            response.status,
            null,
          );
        }
        throw new Error("CreditFlow API returned a non-JSON success response.");
      }
    }

    if (!response.ok) {
      const structuredPayload = this.isApiError(payload) ? payload : null;
      throw new ApiClientError(
        structuredPayload?.message ?? `Request failed with status ${response.status}.`,
        response.status,
        structuredPayload,
      );
    }

    return payload as T;
  }

  private isApiError(payload: unknown): payload is ApiErrorResponse {
    if (typeof payload !== "object" || payload === null) {
      return false;
    }
    return "error_code" in payload && "message" in payload;
  }
}
