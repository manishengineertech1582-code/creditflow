import { useRef, useState } from "react";

import { ApiClientError, CreditFlowApiClient } from "../services/api";
import type {
  DealIntakeRequest,
  DealIntakeResponse,
  DocumentUploadRequest,
  DocumentUploadResponse,
  UnderwritingRunRequest,
  UnderwritingRunResponse,
} from "../services/types";

export type UnderwritingSubmissionStatus =
  | "idle"
  | "creating_deal"
  | "uploading_documents"
  | "running_underwriting"
  | "completed"
  | "error";

export interface UnderwritingSubmissionResult {
  dealId: string;
  intakeResult: DealIntakeResponse | null;
  uploadedDocuments: DocumentUploadResponse[];
  runResult: UnderwritingRunResponse;
}

interface SubmitUnderwritingRunInput {
  intakePayload: DealIntakeRequest;
  existingDealId?: string | null;
  uploadPayloads?: Omit<DocumentUploadRequest, "deal_id">[];
  runPayload?: Omit<UnderwritingRunRequest, "deal_id">;
}

interface UseUnderwritingRunResult {
  status: UnderwritingSubmissionStatus;
  result: UnderwritingSubmissionResult | null;
  errorMessage: string | null;
  submitRun: (input: SubmitUnderwritingRunInput) => Promise<UnderwritingSubmissionResult | null>;
  reset: () => void;
}

export function useUnderwritingRun(client: CreditFlowApiClient): UseUnderwritingRunResult {
  const [status, setStatus] = useState<UnderwritingSubmissionStatus>("idle");
  const [result, setResult] = useState<UnderwritingSubmissionResult | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const activeSubmissionRef = useRef<Promise<UnderwritingSubmissionResult | null> | null>(null);

  const submitRun = async (
    input: SubmitUnderwritingRunInput,
  ): Promise<UnderwritingSubmissionResult | null> => {
    if (activeSubmissionRef.current) {
      return activeSubmissionRef.current;
    }

    const submissionTask = (async (): Promise<UnderwritingSubmissionResult | null> => {
      setErrorMessage(null);
      setResult(null);

      try {
        let resolvedDealId = input.existingDealId ?? null;
        let intakeResult: DealIntakeResponse | null = null;

        if (!resolvedDealId) {
          setStatus("creating_deal");
          intakeResult = await client.intakeDeal(input.intakePayload);
          resolvedDealId = intakeResult.deal_id;
        }

        const uploadedDocuments: DocumentUploadResponse[] = [];
        if ((input.uploadPayloads ?? []).length > 0) {
          setStatus("uploading_documents");
          for (const uploadPayload of input.uploadPayloads ?? []) {
            uploadedDocuments.push(
              await client.uploadDocument({
                ...uploadPayload,
                deal_id: resolvedDealId,
              }),
            );
          }
        }

        setStatus("running_underwriting");
        const runResult = await client.runUnderwriting({
          deal_id: resolvedDealId,
          ...(input.runPayload ?? {}),
        });

        const submissionResult: UnderwritingSubmissionResult = {
          dealId: resolvedDealId,
          intakeResult,
          uploadedDocuments,
          runResult,
        };
        setResult(submissionResult);
        setStatus("completed");
        return submissionResult;
      } catch (error) {
        const message =
          error instanceof ApiClientError
            ? error.payload?.message ?? error.message
            : error instanceof Error
              ? error.message
              : "Unexpected underwriting submission failure.";
        setErrorMessage(message);
        setStatus("error");
        return null;
      } finally {
        activeSubmissionRef.current = null;
      }
    })();

    activeSubmissionRef.current = submissionTask;
    return submissionTask;
  };

  const reset = (): void => {
    setStatus("idle");
    setResult(null);
    setErrorMessage(null);
  };

  return {
    status,
    result,
    errorMessage,
    submitRun,
    reset,
  };
}
