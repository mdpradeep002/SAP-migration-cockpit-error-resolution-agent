"""Product Master OData tool — GET only. API: sap.s4:apiResource:API_PRODUCT_SRV:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class ProductTool(ODataToolBase):
    _domain = "product"
    _mcp_tool_name = "get_product"

    async def get_product(self, product: str, **extra) -> dict[str, Any]:
        key_filters = {"Product": product, **extra}
        raw = await self._get({"Product": product, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_product(call_mcp_tool: Callable | None = None):
    return ProductTool(call_mcp_tool)
