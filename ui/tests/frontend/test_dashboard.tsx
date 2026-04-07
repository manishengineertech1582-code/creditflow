import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { DashboardPage } from "../../src/features/dashboard/DashboardPage";
import { CreditFlowApiClient } from "../../src/services/api";
import { sampleHealthResponse, sampleVersionResponse } from "./fixtures";

describe("DashboardPage", () => {
  it("renders portfolio metrics and borrower watchlist rows", async () => {
    const client = {
      getHealth: vi.fn().mockResolvedValue(sampleHealthResponse),
      getVersion: vi.fn().mockResolvedValue(sampleVersionResponse),
    } as unknown as CreditFlowApiClient;

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <DashboardPage client={client} />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Commercial credit monitoring workspace")).toBeInTheDocument());
    expect(screen.getByText("Borrower surveillance table")).toBeInTheDocument();
    expect(screen.getByText("Priority review queue")).toBeInTheDocument();
    expect(screen.getByText("Recent activity")).toBeInTheDocument();
    expect(screen.getAllByText("Acme Corp").length).toBeGreaterThan(0);
    expect(screen.getByText(/portfolio exposure/i)).toBeInTheDocument();
  });
});
