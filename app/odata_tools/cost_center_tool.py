"""Cost Center OData tool — GET only. API: sap.s4:apiResource:API_COSTCENTER_SRV:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class CostCenterTool(ODataToolBase):
    _domain = "cost_center"
    _mcp_tool_name = "get_cost_center"

    async def get_cost_center(self, controlling_area: str, cost_center: str, **extra) -> dict[str, Any]:
        key_filters = {"ControllingArea": controlling_area, "CostCenter": cost_center}
        raw = await self._get({"ControllingArea": controlling_area, "CostCenter": cost_center, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_cost_center(call_mcp_tool: Callable | None = None):
    return CostCenterTool(call_mcp_tool)
