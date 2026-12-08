"""
mcp_server/server.py — Standalone MCP server for the SAP Migration Cockpit
Error Resolution Agent.

Exposes the agent's core capabilities as standard MCP tools, allowing any
MCP-compatible client (Claude Desktop, VS Code Copilot, LangGraph, etc.) to
use them without deploying to SAP Joule / BTP.

Supported transports
--------------------
  stdio     (default)  — Claude Desktop, VS Code Copilot, CLI
  streamable-http      — HTTP clients (port configured via MCP_SERVER_PORT env var, default 8090)

Usage
-----
  # stdio (Claude Desktop / VS Code Copilot)
  python mcp_server/server.py

  # Streamable HTTP
  MCP_SERVER_TRANSPORT=streamable-http python mcp_server/server.py

Environment variables
---------------------
  S4HANA_BASE_URL        Required for query_s4_odata. e.g. https://my000000.s4hana.cloud.sap
  S4HANA_API_KEY         Optional. APIKey header (Business Accelerator Hub sandbox).
  S4HANA_USERNAME        Optional. Basic-auth user (real system).
  S4HANA_PASSWORD        Optional. Basic-auth password (real system).
  MCP_SERVER_PORT        Port for streamable-http transport (default: 8090).
  MCP_SERVER_TRANSPORT   "stdio" (default) or "streamable-http".

Tools exposed
-------------
  parse_migration_log      — Parse a Migration Cockpit message log (CSV/text).
  check_configuration      — Check whether a config key exists (whitelisted entities).
  query_s4_odata           — GET-only call to one of the 8 whitelisted S/4 OData APIs.
  generate_resolution_report — Build a resolution report from pre-collected evidence.
  validate_citations       — Validate that cited artefacts came from actual tool responses.
"""
from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

# Ensure app/ is on the path so core/ and config/ are importable
_APP_DIR = Path(__file__).parent.parent / "app"
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp import types as mcp_types
import mcp.server.stdio as mcp_stdio

from core.log_parser import parse_log
from core.input_validator import validate_inputs
from core.check_configuration import check_configuration
from core.artefact_guard import validate_report_citations
from core.report_generator import generate_report, export_as_text
from core.odata_client import S4ODataClient, _ALLOWED_PATHS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Server definition
# ---------------------------------------------------------------------------

server = Server("sap-migration-cockpit-mcp")

# ---------------------------------------------------------------------------
# Tool: parse_migration_log
# ---------------------------------------------------------------------------

@server.list_tools()
async def list_tools() -> list[mcp_types.Tool]:
    return [
        mcp_types.Tool(
            name="parse_migration_log",
            description=(
                "Parse a SAP Migration Cockpit message log exported as CSV or plain text. "
                "Sanitises content against prompt-injection, deduplicates by message class + number, "
                "and returns structured error groups ready for root-cause analysis."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "log_content": {
                        "type": "string",
                        "description": "Raw log content (CSV or tab-separated text from Migration Cockpit export).",
                    },
                    "migration_object": {
                        "type": "string",
                        "description": "Migration object name, e.g. 'Product / Material Master'. Optional — auto-detected if omitted.",
                    },
                    "release": {
                        "type": "string",
                        "description": "S/4HANA release, e.g. 'S/4HANA 2023 FPS02'.",
                    },
                },
                "required": ["log_content"],
            },
        ),
        mcp_types.Tool(
            name="check_configuration",
            description=(
                "Verify whether a configuration key exists for a whitelisted SAP configuration entity "
                "(company code, plant, controlling area, GL account, etc.). "
                "Currently backed by mock data; replace env var ZAPI_MIG_CONFIG_CHECK_URL to use a real system."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "entity_name": {
                        "type": "string",
                        "description": (
                            "Name of the configuration entity. Must be on the whitelist: "
                            "company_code, plant, controlling_area, storage_location, "
                            "sales_organization, distribution_channel, division, "
                            "purchasing_organization, gl_account, cost_center, profit_center, "
                            "asset_class, depreciation_area, payment_terms, tax_code, currency, "
                            "unit_of_measure, valuation_class, account_group, product_type, "
                            "product_group, purchasing_group, valuation_area, "
                            "chart_of_accounts, number_range, mrp_controller, "
                            "work_center_category, and others."
                        ),
                    },
                    "key_filters": {
                        "type": "object",
                        "description": "Key/value pairs to look up, e.g. {\"CompanyCode\": \"1000\"}.",
                        "additionalProperties": {"type": "string"},
                    },
                },
                "required": ["entity_name", "key_filters"],
            },
        ),
        mcp_types.Tool(
            name="query_s4_odata",
            description=(
                "Perform a GET-only OData query against one of the 8 whitelisted S/4HANA APIs. "
                "Requires S4HANA_BASE_URL env var. Supports $filter, $select, $top (max 100). "
                "Allowed services: " + ", ".join(sorted(_ALLOWED_PATHS))
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": f"OData service name. Must be one of: {sorted(_ALLOWED_PATHS)}.",
                        "enum": sorted(_ALLOWED_PATHS),
                    },
                    "entity_set": {
                        "type": "string",
                        "description": "Entity set name, e.g. 'A_Product', 'A_BusinessPartner'.",
                    },
                    "filter": {
                        "type": "string",
                        "description": "OData $filter expression, e.g. \"Product eq 'TG-11'\".",
                    },
                    "select": {
                        "type": "string",
                        "description": "Comma-separated $select fields.",
                    },
                    "top": {
                        "type": "integer",
                        "description": "Maximum records to return (capped at 100).",
                        "maximum": 100,
                    },
                    "key": {
                        "type": "string",
                        "description": "Single-entity key predicate, e.g. \"Product='TG-11'\".",
                    },
                },
                "required": ["service", "entity_set"],
            },
        ),
        mcp_types.Tool(
            name="generate_resolution_report",
            description=(
                "Build a structured resolution report from pre-collected evidence. "
                "Returns a text report suitable for display or download. "
                "Runs artefact-guard validation before finalising."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "evidence_results": {
                        "type": "array",
                        "description": (
                            "List of evidence dicts, one per error group. Each dict must contain: "
                            "group (dict with group_id, category, root_cause_summary, log_groups, extracted_keys), "
                            "notes (list), help_pages (list), odata_checks (list), config_checks (list), "
                            "resolution_steps (list)."
                        ),
                        "items": {"type": "object"},
                    },
                    "migration_object": {"type": "string"},
                    "release": {"type": "string"},
                    "session_tool_responses": {
                        "type": "object",
                        "description": "Map of tool_name → raw_response for citation validation.",
                        "additionalProperties": {},
                    },
                },
                "required": ["evidence_results", "migration_object", "release"],
            },
        ),
        mcp_types.Tool(
            name="validate_citations",
            description=(
                "Validate that every SAP Note number, KBA, URL, and transaction code cited in "
                "report sections actually appeared in a tool response from this session. "
                "Returns a list of violations; empty list means all citations are verified."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "sections": {
                        "type": "array",
                        "description": "Report sections as returned by generate_resolution_report.",
                        "items": {"type": "object"},
                    },
                    "session_tool_responses": {
                        "type": "object",
                        "description": "Map of tool_name → raw_response accumulated during the session.",
                        "additionalProperties": {},
                    },
                },
                "required": ["sections", "session_tool_responses"],
            },
        ),
    ]


# ---------------------------------------------------------------------------
# Tool call handler
# ---------------------------------------------------------------------------

@server.call_tool()
async def call_tool(
    name: str, arguments: dict[str, Any]
) -> list[mcp_types.TextContent]:

    try:
        result = await _dispatch(name, arguments)
        return [mcp_types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
    except PermissionError as exc:
        return [mcp_types.TextContent(type="text", text=json.dumps({"error": f"BLOCKED: {exc}"}))]
    except Exception as exc:
        logger.exception("Tool %s failed", name)
        return [mcp_types.TextContent(type="text", text=json.dumps({"error": str(exc)}))]


async def _dispatch(name: str, args: dict[str, Any]) -> Any:
    if name == "parse_migration_log":
        return parse_log(
            content=args["log_content"],
            migration_object=args.get("migration_object", ""),
            release=args.get("release", ""),
        )

    elif name == "check_configuration":
        return check_configuration(
            entity_name=args["entity_name"],
            key_filters=args["key_filters"],
        )

    elif name == "query_s4_odata":
        client = S4ODataClient()   # reads env vars
        params: dict[str, str] = {}
        if args.get("filter"):
            params["$filter"] = args["filter"]
        if args.get("select"):
            params["$select"] = args["select"]
        if args.get("top"):
            params["$top"] = str(min(int(args["top"]), 100))
        return await client.get(
            service=args["service"],
            entity_set=args["entity_set"],
            params=params or None,
            key=args.get("key"),
        )

    elif name == "generate_resolution_report":
        report = generate_report(
            evidence_results=args["evidence_results"],
            migration_object=args["migration_object"],
            release=args["release"],
            session_tool_responses=args.get("session_tool_responses"),
        )
        return {"report": export_as_text(report), "structured": report}

    elif name == "validate_citations":
        violations = validate_report_citations(
            sections=args["sections"],
            session_tool_responses=args["session_tool_responses"],
        )
        return {"violations": violations, "valid": len(violations) == 0}

    else:
        raise ValueError(f"Unknown tool: {name}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

async def main() -> None:
    transport = os.environ.get("MCP_SERVER_TRANSPORT", "stdio").lower()

    if transport == "streamable-http":
        try:
            from mcp.server.streamable_http import streamablehttp_server
        except ImportError:
            from mcp.server.sse import sse_server as streamablehttp_server  # older mcp sdk

        port = int(os.environ.get("MCP_SERVER_PORT", "8090"))
        logger.info("Starting MCP server (streamable-http) on port %d", port)
        async with streamablehttp_server(server, port=port) as (read_stream, write_stream, _):
            init_options = server.create_initialization_options()
            await server.run(read_stream, write_stream, init_options)
    else:
        logger.info("Starting MCP server (stdio)")
        async with mcp_stdio.stdio_server() as (read_stream, write_stream):
            init_options = server.create_initialization_options()
            await server.run(read_stream, write_stream, init_options)


if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
