import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { MemoReviewPage } from "../../src/features/memo/MemoReviewPage";
import { CreditFlowApiClient } from "../../src/services/api";
import {
  sampleAnalystActionResponse,
  sampleMemoRetrievalResponse,
} from "./fixtures";

describe("MemoReviewPage analyst action persistence", () => {
  it("submits an analyst action and re-renders persisted state after refresh", async () => {
    const getMemo = vi
      .fn()
      .mockResolvedValueOnce(sampleMemoRetrievalResponse)
      .mockResolvedValueOnce({
        ...sampleMemoRetrievalResponse,
        analyst_actions: [sampleAnalystActionResponse],
      });
    const createAnalystAction = vi.fn().mockResolvedValue(sampleAnalystActionResponse);
    const user = userEvent.setup();
    const client = {
      getMemo,
      createAnalystAction,
    } as unknown as CreditFlowApiClient;

    const { rerender } = render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_001" />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Deal Summary" })).toBeInTheDocument(),
    );

    await user.click(screen.getByRole("button", { name: "Accept" }));

    await waitFor(() => expect(createAnalystAction).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(screen.getByText("Pilot Analyst")).toBeInTheDocument());
    expect(screen.getByText("Accepted by Pilot Analyst")).toBeInTheDocument();
    expect(screen.getAllByText("Accepted").length).toBeGreaterThan(0);

    rerender(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MemoReviewPage client={client} memoId="memo_001" />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getAllByText("Pilot Analyst").length).toBeGreaterThan(0));
  });
});
