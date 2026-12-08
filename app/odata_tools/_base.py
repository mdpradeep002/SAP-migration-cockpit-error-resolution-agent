"""Base class for OData tool wrappers. All calls are GET only."""
from __future__ import annotations
import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)


def make_get_only_guard(tool_function: Callable) -> Callable:
    """Decorator that blocks any non-GET call attempt."""
    async def guarded(*args, http_method: str = "GET", **kwargs):
        if http_method.upper() != "GET":
            msg = f"BLOCKED: non-GET call '{http_method}' attempted on read-only OData tool. Refusing."
            logger.error(msg)
            raise PermissionError(msg)
        return await tool_function(*args, **kwargs)
    guarded.__name__ = tool_function.__name__
    return guarded


class ODataToolBase:
    """
    Base class for OData domain tools. Subclasses override _mcp_tool_name
    and _domain. The agent calls get_xxx() methods; they delegate to the
    MCP tool (injected via call_mcp_tool) with GET semantics only.
    """
    _domain: str = "unknown"
    _mcp_tool_name: str = ""

    def __init__(self, call_mcp_tool: Callable | None = None):
        """
        call_mcp_tool: async callable(tool_name, params) -> dict
        When None, falls back to a mock returning not_found (for tests).
        """
        self._call = call_mcp_tool

    async def _get(self, params: dict[str, Any]) -> dict[str, Any]:
        if self._call is None:
            return {"result": "not_found", "note": "MCP tool not wired (testing mode)"}
        return await self._call(self._mcp_tool_name, params)

    def _make_result(self, key_filters: dict, raw: dict) -> dict[str, Any]:
        if raw.get("error") or raw.get("result") == "not_found":
            return {
                "domain": self._domain,
                "key_filters": key_filters,
                "result": "not_found",
                "matched_values": {},
                "error_message": raw.get("error", ""),
            }
        return {
            "domain": self._domain,
            "key_filters": key_filters,
            "result": "found",
            "matched_values": raw,
            "error_message": "",
        }
