"""Deterministic market data adapter for local industry-risk workflows."""

from __future__ import annotations

from dataclasses import dataclass

from agents.tools.base.contracts import MarketDataPoint, MarketDataToolInput, MarketDataToolOutput
from agents.tools.base.errors import ToolExecutionError
from agents.tools.base.interface import BaseTool
from agents.tools.base.types import ToolCapability

_DEFAULT_METRICS = ("average_leverage", "average_dscr", "average_ebitda_margin", "demand_index", "margin_pressure_index")


@dataclass(slots=True)
class MarketDataTool(BaseTool[MarketDataToolInput, MarketDataToolOutput]):
    """Return deterministic local benchmark metrics for a requested sector."""

    name = "market_data_tool"
    description = "Deterministic market benchmark provider for local development and testing."
    capability = ToolCapability.MARKET_DATA

    def validate_input(self, input_data: MarketDataToolInput | dict[str, object]) -> MarketDataToolInput:
        return MarketDataToolInput.model_validate(input_data)

    def execute(self, validated_input: MarketDataToolInput) -> MarketDataToolOutput:
        metrics = validated_input.metrics or list(_DEFAULT_METRICS)
        sector_seed = (sum(ord(char) for char in validated_input.sector.lower()) % 10) / 10.0
        data_points: list[MarketDataPoint] = []
        for metric in metrics:
            value, unit = self._metric_value(metric, sector_seed)
            data_points.append(
                MarketDataPoint(
                    metric_name=metric,
                    value=round(value, 4),
                    unit=unit,
                    as_of_date=None,
                )
            )
        return self.validate_output(
            MarketDataToolOutput(
                request_id=validated_input.request_id,
                sector=validated_input.sector,
                data_points=data_points,
            )
        )

    def validate_output(self, output_data: MarketDataToolOutput | dict[str, object]) -> MarketDataToolOutput:
        return MarketDataToolOutput.model_validate(output_data)

    def _metric_value(self, metric_name: str, sector_seed: float) -> tuple[float, str]:
        """Return a deterministic metric value and unit for the requested market metric."""

        if metric_name == "average_leverage":
            return 4.0 + (sector_seed * 0.5), "x"
        if metric_name == "average_dscr":
            return 1.45 + (sector_seed * 0.25), "x"
        if metric_name == "average_ebitda_margin":
            return 18.0 + (sector_seed * 3.0), "%"
        if metric_name == "demand_index":
            return 66.0 + (sector_seed * 8.0), "index"
        if metric_name == "margin_pressure_index":
            return 42.0 + (sector_seed * 10.0), "index"
        raise ToolExecutionError(f"Unsupported market metric '{metric_name}'.")
