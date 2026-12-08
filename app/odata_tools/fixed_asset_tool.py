"""Fixed Asset OData tool — GET only. API: sap.s4:apiResource:CE_FIXEDASSET_0001:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class FixedAssetTool(ODataToolBase):
    _domain = "fixed_asset"
    _mcp_tool_name = "get_fixed_asset"

    async def get_fixed_asset(self, company_code: str, asset: str, asset_subnumber: str = "0", **extra) -> dict[str, Any]:
        key_filters = {"CompanyCode": company_code, "MasterFixedAsset": asset, "FixedAsset": asset_subnumber}
        raw = await self._get({"CompanyCode": company_code, "MasterFixedAsset": asset, "FixedAsset": asset_subnumber, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_fixed_asset(call_mcp_tool: Callable | None = None):
    return FixedAssetTool(call_mcp_tool)
