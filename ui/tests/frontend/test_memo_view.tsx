import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { MemoReviewPage } from "../../src/features/memo/MemoReviewPage";
import { CreditFlowApiClient } from "../../src/services/api";
import { sampleMemoRetrievalResponse, sampleSkippedCovenantAnalysis } from "./fixtures";

describe("MemoReviewPage", () => {
  it("renders memo sections, citations, critic findings, and persisted action state", async () => {
    const client = {
      getMemo: vi.fn().mockResolvedValue(sampleMemoRetrievalResponse),
      createAnalystAction: vi.fn(),
    } as unknown as CreditFlowApiClient;

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_001" />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Deal Summary" })).toBeInTheDocument(),
    );

    expect(screen.getByRole("heading", { name: "Financial Analysis" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Review findings" })).toBeInTheDocument();
    expect(
      screen.getByText("Leverage language should explicitly note covenant headroom."),
    ).toBeInTheDocument();
    expect(screen.getByText("Preliminary credit recommendation")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Proceed to analyst review. The current package contains citation-backed financial and covenant evidence.",
      ),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Accept" }).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/cite::doc_api_001::financial_snapshot::1/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/pdfplumber/i).length).toBeGreaterThan(0);
    expect(
      screen.getByText(/grounded directly from extracted document pages/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/No recorded analyst decisions yet/i)).toBeInTheDocument();
    expect(screen.queryByText(/development placeholder/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/placeholder output/i)).not.toBeInTheDocument();
  });

  it("renders named skipped analyses with required document types in the memo status banner", async () => {
    const client = {
      getMemo: vi.fn().mockResolvedValue({
        ...sampleMemoRetrievalResponse,
        payload: {
          ...sampleMemoRetrievalResponse.payload,
          recommendation:
            "Proceed to analyst review with explicit evidence limits. Certain analyses were skipped because required source documents were not uploaded.",
          skipped_analyses: [sampleSkippedCovenantAnalysis],
          covenant_section: {
            ...sampleMemoRetrievalResponse.payload.covenant_section,
            summary:
              "Covenant compliance was not executed because no credit agreement or compliance certificate was uploaded for this deal.",
            bullet_points: [
              "No covenant threshold claims are included in this memo.",
              "Upload a credit agreement or compliance certificate to enable citation-backed covenant testing.",
            ],
            citations: [],
            attributed_values: [],
          },
        },
      }),
      createAnalystAction: vi.fn(),
    } as unknown as CreditFlowApiClient;

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_001" />
      </MemoryRouter>,
    );

    expect(await screen.findByText("Preliminary credit recommendation")).toBeInTheDocument();
    expect(screen.getByText("Covenant compliance")).toBeInTheDocument();
    expect(screen.getByText(/Required documents: Credit agreement or Compliance certificate/i)).toBeInTheDocument();
    expect(screen.getByText("Review impact: Optional for preliminary review")).toBeInTheDocument();
    expect(
      screen.getByText(/Upload a credit agreement or compliance certificate to complete covenant analysis/i),
    ).toBeInTheDocument();
  });
});
