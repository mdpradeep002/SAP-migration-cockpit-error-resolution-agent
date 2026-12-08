"""Product Classification OData tool — GET only. API: sap.s4:apiResource:API_CLFN_PRODUCT_SRV:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class ClassificationTool(ODataToolBase):
    _domain = "product_classification"
    _mcp_tool_name = "get_classification"

    async def get_classification(self, product: str, class_type: str = "001", **extra) -> dict[str, Any]:
        key_filters = {"Product": product, "ClassType": class_type}
        raw = await self._get({"Product": product, "ClassType": class_type, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_classification(call_mcp_tool: Callable | None = None):
    return ClassificationTool(call_mcp_tool)
