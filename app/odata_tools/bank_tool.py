"""Bank OData tool — GET only. API: sap.s4:apiResource:API_BANKDETAIL_SRV:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class BankTool(ODataToolBase):
    _domain = "bank"
    _mcp_tool_name = "get_bank"

    async def get_bank(self, bank_country: str, bank_internal_id: str, **extra) -> dict[str, Any]:
        key_filters = {"BankCountry": bank_country, "BankInternalID": bank_internal_id}
        raw = await self._get({"BankCountry": bank_country, "BankInternalID": bank_internal_id, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_bank(call_mcp_tool: Callable | None = None):
    return BankTool(call_mcp_tool)
