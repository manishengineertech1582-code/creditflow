import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { RecentActivityPanel } from "../../src/components/RecentActivityPanel";
import type { WorkspaceActivityRecord } from "../../src/services/workspace";

describe("RecentActivityPanel", () => {
  it("renders investor-safe wording for legacy activity text", () => {
    const items: WorkspaceActivityRecord[] = [
      {
        activityId: "activity_001",
        kind: "RUN",
        borrowerId: "borrower_001",
        companyName: "Acme Corp",
        title: "Underwriting completed for Acme Corp",
        description: "NR-DEV recommendation with 2 critic finding(s).",
        timestamp: "2026-03-27T12:01:02Z",
        tone: "positive",
        route: "/memos/memo_001",
      },
    ];

    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <RecentActivityPanel
          title="Recent activity"
          items={items}
          emptyMessage="No activity available."
        />
      </MemoryRouter>,
    );

    expect(screen.getByText("Credit memo issued for Acme Corp")).toBeInTheDocument();
    expect(
      screen.getByText("Analyst Review Pending view with 2 quality review finding(s)."),
    ).toBeInTheDocument();
    expect(screen.queryByText(/NR-DEV/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/critic finding/i)).not.toBeInTheDocument();
  });
});
