"""Business Partner OData tool — GET only. API: sap.s4:apiResource:API_BUSINESS_PARTNER:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class BusinessPartnerTool(ODataToolBase):
    _domain = "business_partner"
    _mcp_tool_name = "get_business_partner"

    async def get_business_partner(self, business_partner: str, **extra) -> dict[str, Any]:
        key_filters = {"BusinessPartner": business_partner}
        raw = await self._get({"BusinessPartner": business_partner, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_business_partner(call_mcp_tool: Callable | None = None):
    return BusinessPartnerTool(call_mcp_tool)
