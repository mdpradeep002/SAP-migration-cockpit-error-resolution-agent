"""
Graceful MCP server loader for external destinations (SAP_NOTES_MCP, SAP_DOCS_MCP).

When running outside Joule/BTP, reads mcp_servers.json to discover external MCP
server URLs and auth. If a server is disabled, its URL is empty, or it is
unreachable, the loader skips it silently and returns an empty tool list for
that server — the caller is responsible for flagging affected evidence groups
as "Needs verification".

This module is import-safe: it never raises on missing config or unreachable
servers; it logs a warning instead.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_CONFIG_FILE = Path(__file__).parent.parent / "mcp_servers.json"


def _load_config() -> dict[str, Any]:
    if not _CONFIG_FILE.exists():
        logger.debug("mcp_servers.json not found at %s — external MCPs disabled", _CONFIG_FILE)
        return {}
    try:
        return json.loads(_CONFIG_FILE.read_text())
    except Exception as exc:
        logger.warning("Failed to parse mcp_servers.json: %s — external MCPs disabled", exc)
        return {}


def _resolve_auth(auth_cfg: dict[str, Any]) -> dict[str, str]:
    """Resolve auth tokens from config or environment variables."""
    auth_type = auth_cfg.get("type", "bearer")
    if auth_type == "bearer":
        token = auth_cfg.get("bearer_token") or ""
        return {"Authorization": f"Bearer {token}"} if token else {}

    if auth_type == "oauth2_client_credentials":
        import urllib.request
        import urllib.parse

        token_url = auth_cfg.get("token_url", "")
        client_id = auth_cfg.get("client_id", "")
        client_secret = auth_cfg.get("client_secret", "")
        if not (token_url and client_id and client_secret):
            return {}
        try:
            data = urllib.parse.urlencode({
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            }).encode()
            req = urllib.request.Request(token_url, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read())
            token = payload.get("access_token", "")
            return {"Authorization": f"Bearer {token}"} if token else {}
        except Exception as exc:
            logger.warning("OAuth2 token fetch failed for %s: %s", token_url, exc)
            return {}

    return {}


def is_external_mcp_available(server_key: str) -> bool:
    """Return True if the named external MCP server is configured and enabled."""
    config = _load_config()
    srv = config.get("external_mcp_servers", {}).get(server_key, {})
    return bool(srv.get("enabled") and srv.get("url"))


def get_external_mcp_headers(server_key: str) -> dict[str, str]:
    """Return HTTP headers (incl. auth) for the named external MCP server."""
    config = _load_config()
    srv = config.get("external_mcp_servers", {}).get(server_key, {})
    if not srv.get("enabled") or not srv.get("url"):
        return {}
    # Env var overrides take precedence (e.g. SAP_NOTES_MCP_TOKEN from .env)
    env_token_key = f"{server_key}_TOKEN"
    env_token = os.environ.get(env_token_key)
    if env_token:
        return {"Authorization": f"Bearer {env_token}"}
    return _resolve_auth(srv.get("auth", {}))


def get_external_mcp_url(server_key: str) -> str:
    """Return the base URL for the named external MCP server, or empty string."""
    config = _load_config()
    srv = config.get("external_mcp_servers", {}).get(server_key, {})
    if not srv.get("enabled"):
        return ""
    # Env var overrides
    env_url_key = f"{server_key}_URL"
    env_url = os.environ.get(env_url_key)
    if env_url:
        return env_url
    return srv.get("url", "")


def get_s4hana_base_url() -> str:
    """Return the S/4HANA OData base URL from env var or mcp_servers.json."""
    config = _load_config()
    env_var = config.get("s4hana_odata", {}).get("base_url_env_var", "S4HANA_BASE_URL")
    return os.environ.get(env_var, "")


def call_external_mcp_tool(
    server_key: str,
    tool_name: str,
    params: dict[str, Any],
) -> dict[str, Any]:
    """
    Call a tool on an external MCP server over HTTP.

    Returns the parsed response dict on success.
    Returns {"_skipped": True, "reason": "..."} when the server is unavailable,
    so callers can mark evidence as "Needs verification" without raising.
    """
    url = get_external_mcp_url(server_key)
    if not url:
        logger.info(
            "External MCP server %s is not configured or disabled — skipping",
            server_key,
        )
        return {"_skipped": True, "reason": f"{server_key} not configured or disabled"}

    import urllib.request

    headers = get_external_mcp_headers(server_key)
    headers.setdefault("Content-Type", "application/json")

    payload = json.dumps({"tool": tool_name, "params": params}).encode()
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

    config = _load_config()
    timeout = config.get("external_mcp_servers", {}).get(server_key, {}).get("timeout_seconds", 30)

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except Exception as exc:
        logger.warning(
            "External MCP server %s unreachable (tool=%s): %s — skipping",
            server_key, tool_name, exc,
        )
        return {
            "_skipped": True,
            "reason": f"{server_key} unreachable: {exc}",
        }
