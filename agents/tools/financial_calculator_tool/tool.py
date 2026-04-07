"""Deterministic financial calculator used by local specialist agents."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from agents.tools.base.contracts import FinancialCalculatorToolInput, FinancialCalculatorToolOutput
from agents.tools.base.errors import ToolExecutionError
from agents.tools.base.interface import BaseTool
from agents.tools.base.types import ToolCapability


@dataclass(slots=True)
class FinancialCalculatorTool(BaseTool[FinancialCalculatorToolInput, FinancialCalculatorToolOutput]):
    """Execute deterministic named formulas for Phase 3 local workflows."""

    name = "financial_calculator_tool"
    description = "Deterministic calculator for local financial ratios, thresholds, and headroom."
    capability = ToolCapability.FINANCIAL_CALCULATION

    def validate_input(self, input_data: FinancialCalculatorToolInput | dict[str, object]) -> FinancialCalculatorToolInput:
        return FinancialCalculatorToolInput.model_validate(input_data)

    def execute(self, validated_input: FinancialCalculatorToolInput) -> FinancialCalculatorToolOutput:
        output_value, unit = self._execute_formula(validated_input)
        trace_id = self._trace_id(validated_input)
        return self.validate_output(
            FinancialCalculatorToolOutput(
                request_id=validated_input.request_id,
                output_value=round(output_value, 4),
                unit=unit,
                trace_id=trace_id,
            )
        )

    def validate_output(
        self,
        output_data: FinancialCalculatorToolOutput | dict[str, object],
    ) -> FinancialCalculatorToolOutput:
        return FinancialCalculatorToolOutput.model_validate(output_data)

    def _execute_formula(self, validated_input: FinancialCalculatorToolInput) -> tuple[float, str]:
        """Dispatch the requested deterministic formula."""

        inputs = validated_input.inputs
        formula = validated_input.formula_name
        if formula == "identity":
            if len(inputs) != 1:
                raise ToolExecutionError("The identity formula expects exactly one input.")
            field_name, value = next(iter(inputs.items()))
            return value, validated_input.units.get(field_name, "unit")
        if formula == "leverage_ratio":
            return self._safe_divide(inputs, numerator="total_debt", denominator="ebitda"), "x"
        if formula == "dscr":
            debt_service = inputs.get("debt_service")
            if debt_service is None:
                debt_service = inputs.get("interest_expense", 0.0) + inputs.get("scheduled_principal", 0.0)
            return self._safe_divide({"ebitda": inputs.get("ebitda", 0.0), "debt_service": debt_service}, "ebitda", "debt_service"), "x"
        if formula == "headroom_pct_upper":
            threshold = self._required_input(inputs, "threshold")
            current_value = self._required_input(inputs, "current_value")
            return ((threshold - current_value) / threshold) * 100.0, "%"
        if formula == "headroom_pct_lower":
            threshold = self._required_input(inputs, "threshold")
            current_value = self._required_input(inputs, "current_value")
            return ((current_value - threshold) / threshold) * 100.0, "%"
        if formula == "ebitda_margin":
            return self._safe_divide(inputs, numerator="ebitda", denominator="revenue") * 100.0, "%"
        raise ToolExecutionError(f"Unsupported formula '{formula}'.")

    def _trace_id(self, validated_input: FinancialCalculatorToolInput) -> str:
        """Generate a deterministic trace identifier from the formula and inputs."""

        serialized_inputs = "|".join(f"{key}={validated_input.inputs[key]:.4f}" for key in sorted(validated_input.inputs))
        digest = hashlib.sha1(f"{validated_input.formula_name}:{serialized_inputs}".encode("utf-8")).hexdigest()
        return f"calc_{digest[:12]}"

    def _required_input(self, inputs: dict[str, float], name: str) -> float:
        """Return a required numeric input or raise a tool execution error."""

        if name not in inputs:
            raise ToolExecutionError(f"Missing required calculator input '{name}'.")
        return inputs[name]

    def _safe_divide(self, inputs: dict[str, float], numerator: str, denominator: str) -> float:
        """Divide two required inputs safely."""

        numerator_value = self._required_input(inputs, numerator)
        denominator_value = self._required_input(inputs, denominator)
        if denominator_value == 0:
            raise ToolExecutionError(f"Cannot divide by zero for '{denominator}'.")
        return numerator_value / denominator_value
