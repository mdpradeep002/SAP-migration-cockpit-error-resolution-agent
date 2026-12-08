"""GL Account OData tool — GET only. API: sap.s4:apiResource:API_GLACCOUNTINCHARTOFACCOUNTS_SRV:v1"""
from __future__ import annotations
from typing import Any, Callable
from odata_tools._base import ODataToolBase


class GLAccountTool(ODataToolBase):
    _domain = "gl_account"
    _mcp_tool_name = "get_gl_account"

    async def get_gl_account(self, chart_of_accounts: str, gl_account: str, **extra) -> dict[str, Any]:
        key_filters = {"ChartOfAccounts": chart_of_accounts, "GLAccount": gl_account}
        raw = await self._get({"ChartOfAccounts": chart_of_accounts, "GLAccount": gl_account, "$top": "1"})
        return self._make_result(key_filters, raw)


def get_gl_account(call_mcp_tool: Callable | None = None):
    return GLAccountTool(call_mcp_tool)
