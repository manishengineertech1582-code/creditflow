"""Unit tests for the deterministic market data tool."""

from __future__ import annotations

import pytest

from agents.tools.base.contracts import MarketDataToolInput
from agents.tools.base.errors import ToolExecutionError


def test_market_data_tool_returns_requested_metrics(market_data_tool) -> None:
    output = market_data_tool.execute(
        MarketDataToolInput(
            request_id="req_market_001",
            sector="Commercial Services",
            geography="US",
            metrics=["average_leverage", "average_dscr"],
        )
    )

    assert output.sector == "Commercial Services"
    assert [point.metric_name for point in output.data_points] == ["average_leverage", "average_dscr"]
    assert output.data_points[0].unit == "x"
    assert output.data_points[1].unit == "x"


def test_market_data_tool_rejects_unknown_metric(market_data_tool) -> None:
    with pytest.raises(ToolExecutionError):
        market_data_tool.execute(
            MarketDataToolInput(
                request_id="req_market_002",
                sector="Commercial Services",
                geography="US",
                metrics=["unsupported_metric"],
            )
        )
