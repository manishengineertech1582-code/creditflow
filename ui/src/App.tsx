import { startTransition } from "react";
import { BrowserRouter, Navigate, Route, Routes, useNavigate } from "react-router-dom";

import { BorrowerDetailPage } from "./features/borrower/BorrowerDetailPage";
import { BorrowersPage } from "./features/borrower/BorrowersPage";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { AlertsPage } from "./features/dashboard/AlertsPage";
import { DocumentsPage } from "./features/dashboard/DocumentsPage";
import { PortfolioPage } from "./features/dashboard/PortfolioPage";
import { RunsPage } from "./features/dashboard/RunsPage";
import { MemoReviewPage } from "./features/memo/MemoReviewPage";
import { UnderwritingRunPage } from "./features/underwriting/UnderwritingRunPage";
import { WorkspaceLayout } from "./layouts/WorkspaceLayout";
import { CreditFlowApiClient } from "./services/api";
import type { UnderwritingRunResponse } from "./services/types";

const apiClient = new CreditFlowApiClient();

function RoutedWorkspace(): JSX.Element {
  const navigate = useNavigate();

  const handleCompletedRun = (result: UnderwritingRunResponse): void => {
    startTransition(() => {
      navigate(`/memos/${result.memo_id}`);
    });
  };

  return (
    <Routes>
      <Route element={<WorkspaceLayout client={apiClient} />}>
        <Route path="/" element={<DashboardPage client={apiClient} />} />
        <Route path="/portfolio" element={<PortfolioPage />} />
        <Route path="/borrowers" element={<BorrowersPage />} />
        <Route path="/borrowers/:borrowerId" element={<BorrowerDetailPage client={apiClient} />} />
        <Route path="/runs" element={<RunsPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="/alerts" element={<AlertsPage />} />
        <Route
          path="/underwriting"
          element={<UnderwritingRunPage client={apiClient} onCompleted={handleCompletedRun} />}
        />
        <Route path="/memos/:memoId" element={<MemoReviewPage client={apiClient} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default function App(): JSX.Element {
  return (
    <BrowserRouter>
      <RoutedWorkspace />
    </BrowserRouter>
  );
}
