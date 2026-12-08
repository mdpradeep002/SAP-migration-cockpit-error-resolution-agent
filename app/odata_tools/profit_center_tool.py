"""Profit Center OData tool — GET only. API: sap.s4:apiResource:API_PROFITCENTER_SRV:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class ProfitCenterTool(ODataToolBase):
    _domain = "profit_center"
    _mcp_tool_name = "get_profit_center"

    async def get_profit_center(self, controlling_area: str, profit_center: str, **extra) -> dict[str, Any]:
        key_filters = {"ControllingArea": controlling_area, "ProfitCenter": profit_center}
        raw = await self._get({"ControllingArea": controlling_area, "ProfitCenter": profit_center, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_profit_center(call_mcp_tool: Callable | None = None):
    return ProfitCenterTool(call_mcp_tool)
