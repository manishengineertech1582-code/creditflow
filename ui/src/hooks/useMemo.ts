import { useEffect, useState } from "react";

import { ApiClientError, CreditFlowApiClient } from "../services/api";
import {
  invalidateMemoReference,
  recordMemoSnapshot,
  recordVisitedMemo,
} from "../services/workspace";
import type { MemoRetrievalResponse } from "../services/types";

interface UseMemoRecordResult {
  isLoading: boolean;
  memo: MemoRetrievalResponse | null;
  errorMessage: string | null;
  isMissingMemo: boolean;
  refresh: () => Promise<void>;
}

export function useMemoRecord(
  client: CreditFlowApiClient,
  memoId: string | undefined,
): UseMemoRecordResult {
  const [isLoading, setIsLoading] = useState<boolean>(Boolean(memoId));
  const [memo, setMemo] = useState<MemoRetrievalResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isMissingMemo, setIsMissingMemo] = useState<boolean>(false);

  const loadMemo = async (): Promise<void> => {
    if (!memoId) {
      setMemo(null);
      setIsLoading(false);
      setIsMissingMemo(false);
      return;
    }

    setIsLoading(true);
    setErrorMessage(null);
    setIsMissingMemo(false);
    try {
      const response = await client.getMemo(memoId);
      setMemo(response);
      recordMemoSnapshot(response);
      recordVisitedMemo(response.memo_id);
    } catch (error) {
      const message = (() => {
        if (error instanceof ApiClientError && error.statusCode === 404) {
          invalidateMemoReference(memoId);
          setIsMissingMemo(true);
          return `Memo '${memoId}' was not found. This usually means the local backend was restarted while using in-memory storage. Launch a new underwriting run to regenerate the memo.`;
        }
        return error instanceof ApiClientError
          ? error.payload?.message ?? error.message
          : "Unexpected memo retrieval failure.";
      })();
      setErrorMessage(message);
      setMemo(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    void loadMemo();
  }, [client, memoId]);

  return {
    isLoading,
    memo,
    errorMessage,
    isMissingMemo,
    refresh: loadMemo,
  };
}
