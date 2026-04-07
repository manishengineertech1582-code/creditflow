"""Unit tests for the deterministic financial calculator tool."""

from __future__ import annotations

import pytest

from agents.tools.base.contracts import FinancialCalculatorToolInput
from agents.tools.base.errors import ToolExecutionError


def test_financial_calculator_tool_computes_named_formulas(financial_calculator_tool) -> None:
    output = financial_calculator_tool.execute(
        FinancialCalculatorToolInput(
            request_id="req_calc_001",
            formula_name="leverage_ratio",
            inputs={"total_debt": 160.0, "ebitda": 50.0},
            units={"total_debt": "USDm", "ebitda": "USDm"},
        )
    )

    assert output.output_value == 3.2
    assert output.unit == "x"
    assert output.trace_id.startswith("calc_")


def test_financial_calculator_tool_rejects_unsupported_formula(financial_calculator_tool) -> None:
    with pytest.raises(ToolExecutionError):
        financial_calculator_tool.execute(
            FinancialCalculatorToolInput(
                request_id="req_calc_002",
                formula_name="unsupported_formula",
                inputs={"value": 1.0},
                units={"value": "unit"},
            )
        )
