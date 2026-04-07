import { useEffect, useMemo, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";

import { Sidebar } from "../components/Sidebar";
import { TopBar } from "../components/TopBar";
import { ApiClientError, CreditFlowApiClient } from "../services/api";
import {
  getPortfolioBorrowers,
  getRecentActivity,
  getSelectedBorrowerId,
  subscribeToWorkspaceUpdates,
} from "../services/workspace";
import type { HealthResponse, VersionResponse } from "../services/types";

interface WorkspaceLayoutProps {
  client: CreditFlowApiClient;
}

export function WorkspaceLayout({ client }: WorkspaceLayoutProps): JSX.Element {
  const location = useLocation();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [version, setVersion] = useState<VersionResponse | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [workspaceTick, setWorkspaceTick] = useState<number>(0);
  const [currentTime, setCurrentTime] = useState<Date>(() => new Date());

  useEffect(() => {
    const loadRuntimeStatus = async (): Promise<void> => {
      try {
        const [healthResponse, versionResponse] = await Promise.all([
          client.getHealth(),
          client.getVersion(),
        ]);
        setHealth(healthResponse);
        setVersion(versionResponse);
        setStatusError(null);
      } catch (error) {
        const message =
          error instanceof ApiClientError
            ? error.payload?.message ?? error.message
            : "Runtime status is temporarily unavailable.";
        setStatusError(message);
      }
    };

    void loadRuntimeStatus();
    const unsubscribe = subscribeToWorkspaceUpdates(() => {
      setWorkspaceTick((current) => current + 1);
    });
    const intervalId = window.setInterval(() => {
      setCurrentTime(new Date());
    }, 30_000);

    return () => {
      unsubscribe();
      window.clearInterval(intervalId);
    };
  }, [client]);

  useEffect(() => {
    window.localStorage.setItem("creditflow:lastRoute", location.pathname);
  }, [location.pathname]);

  const sessionContext = client.getSessionContext();
  const borrowers = getPortfolioBorrowers();
  const selectedBorrowerId = getSelectedBorrowerId();
  const selectedBorrower =
    borrowers.find((borrower) => borrower.borrowerId === selectedBorrowerId) ?? borrowers[0] ?? null;
  const recentActivity = getRecentActivity(3);

  const latestMemoRoute = useMemo(() => {
    const latestMemoId = window.localStorage.getItem("creditflow:lastMemoId");
    return latestMemoId ? `/memos/${latestMemoId}` : null;
  }, [workspaceTick]);

  return (
    <div className="grid min-h-screen grid-cols-1 bg-bg text-ink lg:grid-cols-analyst">
      <Sidebar
        selectedBorrower={selectedBorrower}
        latestMemoRoute={latestMemoRoute}
        recentActivity={recentActivity}
      />
      <div className="flex min-w-0 flex-col">
        <TopBar
          environmentLabel="Production Demo"
          health={health}
          version={version}
          sessionContext={sessionContext}
          statusError={statusError}
          currentTime={currentTime}
        />
        <main className="h-[calc(100vh-68px)] overflow-y-auto px-4 py-4 lg:px-5 lg:py-5">
          <div className="mx-auto flex max-w-[1800px] flex-col gap-4">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
