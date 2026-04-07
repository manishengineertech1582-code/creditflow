import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { MemoReviewPage } from "../../src/features/memo/MemoReviewPage";
import { ApiClientError, CreditFlowApiClient } from "../../src/services/api";
import { readWorkspaceState } from "../../src/services/workspace";

describe("Critical UI states", () => {
  it("renders memo loading state deterministically", () => {
    const client = {
      getMemo: vi.fn().mockImplementation(
        () =>
          new Promise(() => {
            return undefined;
          }),
      ),
    } as unknown as CreditFlowApiClient;

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_001" />
      </MemoryRouter>,
    );

    expect(screen.getByText("Loading memo")).toBeInTheDocument();
  });

  it("renders memo error state when retrieval fails", async () => {
    const client = {
      getMemo: vi.fn().mockRejectedValue(new Error("memo failed")),
    } as unknown as CreditFlowApiClient;

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_001" />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Unable to load memo")).toBeInTheDocument());
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("clears stale memo state when the backend returns memo not found", async () => {
    window.localStorage.clear();
    window.localStorage.setItem(
      "creditflow:workspace:v3",
      JSON.stringify({
        version: 3,
        selectedBorrowerId: "borrower_001",
        lastMemoId: "memo_missing",
        lastDealId: "deal_001",
        borrowerProfiles: {},
        recentRuns: [
          {
            workflowId: "workflow_001",
            memoId: "memo_missing",
            dealId: "deal_001",
            borrowerId: "borrower_001",
            companyName: "HCA Healthcare",
            dealName: "HCA test",
            status: "COMPLETED",
            recommendation: "Pending",
            riskRatingRecommendation: "UNRATED",
            criticIssueCount: 0,
            createdAt: "2026-04-06T12:00:00Z",
            completedAt: "2026-04-06T12:01:00Z",
          },
        ],
        recentDocuments: [],
        memos: [
          {
            memoId: "memo_missing",
            workflowId: "workflow_001",
            dealId: "deal_001",
            borrowerId: "borrower_001",
            createdAt: "2026-04-06T12:01:00Z",
            riskRatingRecommendation: "UNRATED",
            recommendation: "Pending",
            criticIssueCount: 0,
            placeholderOutput: false,
            analystActions: [],
          },
        ],
        activity: [
          {
            activityId: "activity_001",
            kind: "RUN",
            borrowerId: "borrower_001",
            companyName: "HCA Healthcare",
            title: "Credit memo issued",
            description: "Stale memo activity",
            timestamp: "2026-04-06T12:01:00Z",
            tone: "positive",
            route: "/memos/memo_missing",
          },
        ],
      }),
    );
    window.localStorage.setItem("creditflow:lastMemoId", "memo_missing");
    window.localStorage.setItem("creditflow:lastDealId", "deal_001");

    const client = {
      getMemo: vi
        .fn()
        .mockRejectedValue(
          new ApiClientError(
            "Memo 'memo_missing' was not found.",
            404,
            { error_code: "not_found", message: "Memo 'memo_missing' was not found." },
          ),
        ),
    } as unknown as CreditFlowApiClient;

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_missing" />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Unable to load memo")).toBeInTheDocument());
    expect(
      screen.getByText(/local backend was restarted while using in-memory storage/i),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open runs" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Launch underwriting" })).toBeInTheDocument();

    await waitFor(() => {
      const workspace = readWorkspaceState();
      expect(workspace.lastMemoId).toBeNull();
      expect(workspace.recentRuns).toHaveLength(0);
      expect(workspace.memos).toHaveLength(0);
      expect(workspace.activity).toHaveLength(0);
    });
    expect(window.localStorage.getItem("creditflow:lastMemoId")).toBe("");
  });
});
