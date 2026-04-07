import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { UnderwritingRunPage } from "../../src/features/underwriting/UnderwritingRunPage";
import { CreditFlowApiClient } from "../../src/services/api";
import {
  sampleDealIntakeResponse,
  sampleDocumentUploadResponse,
  sampleUnderwritingRunResponse,
} from "./fixtures";

function deferred<T>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

describe("UnderwritingRunPage", () => {
  it("submits a deal intake followed by an underwriting run", async () => {
    window.localStorage.clear();
    const client = {
      getDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      intakeDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      runUnderwriting: vi.fn().mockResolvedValue(sampleUnderwritingRunResponse),
      getSessionContext: vi.fn().mockReturnValue({
        authTokenPresent: true,
        tenantId: "tenant_default",
        actorLabel: "Pilot Analyst",
      }),
    } as unknown as CreditFlowApiClient;
    const onCompleted = vi.fn();
    const user = userEvent.setup();

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <UnderwritingRunPage client={client} onCompleted={onCompleted} />
      </MemoryRouter>,
    );

    await user.clear(screen.getByLabelText("Deal name"));
    await user.type(screen.getByLabelText("Deal name"), "Test Sponsor Term Loan");
    await user.click(screen.getByRole("button", { name: /submit underwriting run/i }));

    await waitFor(() => expect(onCompleted).toHaveBeenCalledWith(sampleUnderwritingRunResponse));
    expect(client.intakeDeal).toHaveBeenCalledTimes(1);
    expect(client.runUnderwriting).toHaveBeenCalledWith({ deal_id: sampleDealIntakeResponse.deal_id });
    expect(screen.getByText(/workflow workflow_001 completed/i)).toBeInTheDocument();
    expect(screen.getByText("Analyst Review Pending")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Proceed to analyst review. The current package contains citation-backed financial and covenant evidence.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/development placeholder/i)).not.toBeInTheDocument();
  });

  it("uploads staged documents before triggering the run", async () => {
    window.localStorage.clear();
    const client = {
      getDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      intakeDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      uploadDocument: vi.fn().mockResolvedValue(sampleDocumentUploadResponse),
      runUnderwriting: vi.fn().mockResolvedValue(sampleUnderwritingRunResponse),
      getSessionContext: vi.fn().mockReturnValue({
        authTokenPresent: true,
        tenantId: "tenant_default",
        actorLabel: "Pilot Analyst",
      }),
    } as unknown as CreditFlowApiClient;
    const user = userEvent.setup();

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <UnderwritingRunPage client={client} />
      </MemoryRouter>,
    );

    const fileInput = screen.getByLabelText(/select files/i, { selector: "input" });
    const file = new File(["Revenue 200 EBITDA 62"], "quarterly_package.txt", {
      type: "text/plain",
    });
    await user.upload(fileInput, file);

    expect(await screen.findByText("quarterly_package.txt")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /submit underwriting run/i }));

    await waitFor(() => expect(client.uploadDocument).toHaveBeenCalledTimes(1));
    expect(client.runUnderwriting).toHaveBeenCalledWith({ deal_id: sampleDealIntakeResponse.deal_id });
  });

  it("warns before submission when covenant documents are missing and records the warning at submit time", async () => {
    window.localStorage.clear();
    const client = {
      getDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      intakeDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      uploadDocument: vi.fn().mockResolvedValue({
        ...sampleDocumentUploadResponse,
        normalized_source_document: {
          ...sampleDocumentUploadResponse.normalized_source_document,
          document_type: "audited_financials",
          file_name: "annual_report.pdf",
        },
      }),
      runUnderwriting: vi.fn().mockResolvedValue(sampleUnderwritingRunResponse),
      getSessionContext: vi.fn().mockReturnValue({
        authTokenPresent: true,
        tenantId: "tenant_default",
        actorLabel: "Pilot Analyst",
      }),
    } as unknown as CreditFlowApiClient;
    const user = userEvent.setup();

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <UnderwritingRunPage client={client} />
      </MemoryRouter>,
    );

    await user.selectOptions(screen.getByLabelText("Default document type"), "audited_financials");

    const fileInput = screen.getByLabelText(/select files/i, { selector: "input" });
    const file = new File(["Revenue 205 EBITDA 64"], "annual_report.txt", {
      type: "text/plain",
    });
    await user.upload(fileInput, file);

    expect(await screen.findByText("Covenant analysis will be skipped")).toBeInTheDocument();
    expect(
      screen.getByText(/Required documents: Credit agreement or Compliance certificate/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /submit underwriting run/i }));

    await waitFor(() => expect(client.uploadDocument).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/Submission warning recorded for Acme Corp/i)).toBeInTheDocument();
    expect(screen.getByText(/Covenant compliance will be skipped\./i)).toBeInTheDocument();
  });

  it("creates a custom borrower context when the company name diverges from the seeded borrower", async () => {
    window.localStorage.clear();
    const client = {
      getDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      intakeDeal: vi.fn().mockResolvedValue({
        ...sampleDealIntakeResponse,
        borrower_id: "borrower_custom_hca_healthcare",
        deal_name: "HCA Healthcare FY2025 Annual Report Review",
      }),
      runUnderwriting: vi.fn().mockResolvedValue({
        ...sampleUnderwritingRunResponse,
        borrower_id: "borrower_custom_hca_healthcare",
      }),
      getSessionContext: vi.fn().mockReturnValue({
        authTokenPresent: true,
        tenantId: "tenant_default",
        actorLabel: "Pilot Analyst",
      }),
    } as unknown as CreditFlowApiClient;
    const user = userEvent.setup();

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <UnderwritingRunPage client={client} />
      </MemoryRouter>,
    );

    await user.clear(screen.getByRole("textbox", { name: /company name/i }));
    await user.type(screen.getByRole("textbox", { name: /company name/i }), "HCA Healthcare");

    const borrowerSelect = screen.getByLabelText("Borrower ID") as HTMLSelectElement;
    expect(borrowerSelect.value).toBe("borrower_custom_hca_healthcare");
    expect(borrowerSelect.selectedOptions[0]?.textContent).toBe("HCA Healthcare");

    await user.click(screen.getByRole("button", { name: /submit underwriting run/i }));

    await waitFor(() => expect(client.intakeDeal).toHaveBeenCalledTimes(1));
    expect(client.intakeDeal).toHaveBeenCalledWith(
      expect.objectContaining({
        borrower_id: "borrower_custom_hca_healthcare",
        extensions: expect.objectContaining({
          company_name: "HCA Healthcare",
        }),
      }),
    );
  });

  it("surfaces explicit workflow warnings after a successful degraded run", async () => {
    window.localStorage.clear();
    const client = {
      getDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      intakeDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      runUnderwriting: vi.fn().mockResolvedValue({
        ...sampleUnderwritingRunResponse,
        warnings: [
          "Skipped covenant_compliance because no credit agreement or compliance certificate is registered for this deal.",
        ],
      }),
      getSessionContext: vi.fn().mockReturnValue({
        authTokenPresent: true,
        tenantId: "tenant_default",
        actorLabel: "Pilot Analyst",
      }),
    } as unknown as CreditFlowApiClient;
    const user = userEvent.setup();

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <UnderwritingRunPage client={client} />
      </MemoryRouter>,
    );

    await user.click(screen.getByRole("button", { name: /submit underwriting run/i }));

    expect(await screen.findByText("Workflow completed with explicit limits")).toBeInTheDocument();
    expect(
      screen.getAllByText(
        "Skipped covenant_compliance because no credit agreement or compliance certificate is registered for this deal.",
      ).length,
    ).toBeGreaterThan(0);
  });

  it("locks the workflow controls while a submission is in progress", async () => {
    window.localStorage.clear();
    const uploadDeferred = deferred<typeof sampleDocumentUploadResponse>();
    const runDeferred = deferred<typeof sampleUnderwritingRunResponse>();
    const client = {
      getDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      intakeDeal: vi.fn().mockResolvedValue(sampleDealIntakeResponse),
      uploadDocument: vi.fn().mockImplementation(() => uploadDeferred.promise),
      runUnderwriting: vi.fn().mockImplementation(() => runDeferred.promise),
      getSessionContext: vi.fn().mockReturnValue({
        authTokenPresent: true,
        tenantId: "tenant_default",
        actorLabel: "Pilot Analyst",
      }),
    } as unknown as CreditFlowApiClient;
    const user = userEvent.setup();

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <UnderwritingRunPage client={client} />
      </MemoryRouter>,
    );

    await user.selectOptions(screen.getByLabelText("Default document type"), "audited_financials");

    const fileInput = screen.getByLabelText(/select files/i, { selector: "input" });
    const file = new File(["Revenue 205 EBITDA 64"], "annual_report.txt", {
      type: "text/plain",
    });
    await user.upload(fileInput, file);

    await user.click(screen.getByRole("button", { name: /submit underwriting run/i }));

    await waitFor(() =>
      expect(screen.getByText("Executing underwriting workflow")).toBeInTheDocument(),
    );
    expect(screen.getByRole("button", { name: /running underwriting/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /clear staged documents/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /load demo packet/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /select files/i })).toBeDisabled();
    expect(screen.getByLabelText("Borrower ID")).toBeDisabled();
    expect(screen.getByLabelText("Deal name")).toBeDisabled();
    expect(screen.getByLabelText("Company name")).toBeDisabled();
    expect(screen.getByRole("button", { name: /remove/i })).toBeDisabled();

    uploadDeferred.resolve(sampleDocumentUploadResponse);
    await waitFor(() => expect(client.runUnderwriting).toHaveBeenCalledTimes(1));
    runDeferred.resolve(sampleUnderwritingRunResponse);
    await waitFor(() => expect(screen.getByText(/workflow workflow_001 completed/i)).toBeInTheDocument());
  });
});
