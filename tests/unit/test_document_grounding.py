from __future__ import annotations

from types import SimpleNamespace

from backend.common.document_grounding import find_numeric_evidence


def _section(section_id: str, page: int, text: str) -> SimpleNamespace:
    return SimpleNamespace(
        section_id=section_id,
        citation_id=f"cite::{section_id}",
        page_refs=[page],
        text=text,
        metadata={
            "source_file": "HCA-2025-Annual-Report-to-Shareholders-FINAL.pdf",
            "extraction_method": "pdfplumber",
            "confidence": 0.92,
        },
    )


def test_hca_style_financial_metrics_remain_grounded_to_correct_values() -> None:
    sections = [
        _section(
            "page_101",
            101,
            "ASSETS Currentassets: Cashandcashequivalents $ 1,040 $ 1,933 "
            "Long-termdebt,lessdebtissuancecostsanddiscounts 41,603 38,333",
        ),
        _section(
            "page_117",
            117,
            "Totaldebt 46,492 43,031 Lessamountsduewithinoneyear 4,889 4,698 $ 41,603 $ 38,333",
        ),
        _section(
            "page_123",
            123,
            "Interestexpense 2,248 2,061 1,938 "
            "AdjustedsegmentEBITDA: NationalGroup $ 5,103 $ 4,392 $ 4,000 "
            "AtlanticGroup 5,642 4,938 4,492 AmericanGroup 6,296 5,729 5,208 "
            "17,041 15,059 13,700 Revenues: NationalGroup $ 21,278 $ 19,656 $ 18,105 "
            "AtlanticGroup 24,709 23,380 21,167 AmericanGroup 26,445 24,668 22,318 "
            "Corporateandother 3,168 2,899 3,378 $ 75,600 $ 70,603 $ 64,968",
        ),
    ]

    revenue = find_numeric_evidence(sections, "revenue")
    ebitda = find_numeric_evidence(sections, "ebitda")
    total_debt = find_numeric_evidence(sections, "total_debt")
    interest_expense = find_numeric_evidence(sections, "interest_expense")
    scheduled_principal = find_numeric_evidence(sections, "scheduled_principal")
    liquidity = find_numeric_evidence(sections, "liquidity")

    assert revenue is not None and revenue.value == 75600.0 and revenue.page_number == 123
    assert ebitda is not None and ebitda.value == 17041.0 and ebitda.page_number == 123
    assert total_debt is not None and total_debt.value == 46492.0 and total_debt.page_number == 117
    assert interest_expense is not None and interest_expense.value == 2248.0 and interest_expense.page_number == 123
    assert scheduled_principal is not None and scheduled_principal.value == 4889.0 and scheduled_principal.page_number == 117
    assert liquidity is not None and liquidity.value == 1040.0 and liquidity.page_number == 101
