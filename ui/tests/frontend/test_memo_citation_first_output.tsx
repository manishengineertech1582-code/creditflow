import { useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { CitationPanel } from "../../src/components/CitationPanel";
import { MemoSectionCard } from "../../src/components/MemoSectionCard";
import type { MemoCitation, MemoSection } from "../../src/services/types";

const revenueCitation: MemoCitation = {
  citation_id: "cite::doc_001::revenue::p4",
  document_id: "doc_001",
  section_id: "financial_snapshot",
  page_number: 4,
  excerpt: "Revenue totaled 220.0 for the reporting period.",
  file_name: "financials.pdf",
  extraction_method: "pdfplumber",
  ocr_used: false,
  confidence: 0.99,
};

const debtCitation: MemoCitation = {
  citation_id: "cite::doc_001::debt::p5",
  document_id: "doc_001",
  section_id: "debt_table",
  page_number: 5,
  excerpt: "Total debt was 180.0 at quarter end.",
  file_name: "financials.pdf",
  extraction_method: "pdfplumber",
  ocr_used: false,
  confidence: 0.98,
};

const section: MemoSection = {
  section_id: "financial_analysis_section",
  title: "Financial Analysis",
  summary: "Core financial metrics are rendered below as citation-backed values.",
  bullet_points: ["Every material financial value is drillable to source page and excerpt."],
  citations: [revenueCitation, debtCitation],
  retrieval_diagnostics: [],
  attributed_values: [
    {
      value_id: "financial_analysis_section:revenue",
      label: "Revenue",
      value: "220.00 USDm",
      supporting_text: "Extracted reported revenue for the requested reporting period.",
      citations: [revenueCitation],
    },
    {
      value_id: "financial_analysis_section:total_debt",
      label: "Total Debt",
      value: "180.00 USDm",
      supporting_text: "Document-backed debt balance used in downstream leverage calculations.",
      citations: [debtCitation],
    },
  ],
  confidence_score: 0.84,
};

function CitationFirstHarness(): JSX.Element {
  const [focusedValueId, setFocusedValueId] = useState<string | null>(null);
  const focusedValue =
    section.attributed_values.find((attributedValue) => attributedValue.value_id === focusedValueId) ?? null;

  return (
    <div>
      <MemoSectionCard
        section={section}
        isActive
        onSelect={() => undefined}
        focusedValueId={focusedValueId}
        onFocusValue={(_, valueId) => setFocusedValueId(valueId)}
      />
      <CitationPanel
        title="Financial Analysis evidence"
        citations={focusedValue?.citations ?? section.citations}
        allCitations={[]}
        retrievalDiagnostics={[]}
        focusLabel={focusedValue?.label ?? null}
      />
    </div>
  );
}

test("memo value click narrows the evidence drawer to the selected cited value", async () => {
  const user = userEvent.setup();

  render(<CitationFirstHarness />);

  expect(screen.getByText("Revenue totaled 220.0 for the reporting period.")).toBeInTheDocument();
  expect(screen.getByText("Total debt was 180.0 at quarter end.")).toBeInTheDocument();

  await user.click(screen.getByRole("button", { name: /Total Debt/i }));

  expect(screen.getByText("Focused Value: Total Debt")).toBeInTheDocument();
  expect(screen.getByText("Total debt was 180.0 at quarter end.")).toBeInTheDocument();
  expect(screen.queryByText("Revenue totaled 220.0 for the reporting period.")).not.toBeInTheDocument();
});
