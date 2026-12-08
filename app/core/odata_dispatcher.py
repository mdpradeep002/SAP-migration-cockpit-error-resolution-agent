"""
core.odata_dispatcher — OData domain tool selector and dispatcher.

Framework-neutral: no sap_cloud_sdk, a2a, or langchain imports.
Domain-to-tool mapping loaded from config/odata_domain_map.json — not hardcoded.
All dispatched calls are GET only.
"""
from __future__ import annotations
import importlib
import json
import logging
import os
from pathlib import Path
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

_DOMAIN_MAP: Optional[dict] = None
_DOMAIN_MAP_FILE_OVERRIDE: Optional[str] = None


def set_domain_map_file(path: str) -> None:
    """Override the domain-map JSON path (for testing)."""
    global _DOMAIN_MAP_FILE_OVERRIDE, _DOMAIN_MAP
    _DOMAIN_MAP_FILE_OVERRIDE = path
    _DOMAIN_MAP = None


def _load_domain_map() -> dict:
    global _DOMAIN_MAP
    if _DOMAIN_MAP is None:
        if _DOMAIN_MAP_FILE_OVERRIDE:
            cfg_path = _DOMAIN_MAP_FILE_OVERRIDE
        else:
            cfg_path = str(Path(__file__).parent.parent / "config" / "odata_domain_map.json")
        with open(cfg_path) as f:
            _DOMAIN_MAP = json.load(f)
    return _DOMAIN_MAP


def _infer_domain_from_group(
    group: dict, object_skill: Optional[dict] = None
) -> Optional[str]:
    """
    Infer which OData domain to call based on:
    1. Object-skill hints (if loaded)
    2. Extracted key names
    3. Category + migration object fallback
    """
    domain_map = _load_domain_map()
    migration_object = group.get("migration_object", "")
    category = group.get("category", "")
    extracted_keys = group.get("extracted_keys", {})

    if object_skill:
        for hint_domain in object_skill.get("odata_domains", []):
            if hint_domain in domain_map:
                return hint_domain

    key_domain_hints = {
        "product": ["product", "material", "matnr"],
        "business_partner": ["businesspartner", "customer", "supplier", "vendor", "bp"],
        "gl_account": ["glaccount", "gl", "account", "chartofaccounts"],
        "cost_center": ["costcenter", "cost_center", "cc"],
        "profit_center": ["profitcenter", "profit_center", "pc"],
        "fixed_asset": ["asset", "fixedasset", "masterasset"],
        "bank": ["bank", "bankkey", "bankid"],
    }
    key_names_lower = [
        k.lower().replace("_", "").replace(" ", "") for k in extracted_keys.keys()
    ]
    for domain, hints in key_domain_hints.items():
        if any(h in " ".join(key_names_lower) for h in hints):
            if domain in domain_map:
                return domain

    if category == "missing_dependent_master_data":
        mo_lower = migration_object.lower()
        for domain, entry in domain_map.items():
            for obj in entry.get("migration_objects", []):
                if obj.lower() in mo_lower or mo_lower in obj.lower():
                    return domain

    return None


async def dispatch_odata_check(
    group: dict,
    call_mcp_tool: Callable,
    object_skill: Optional[dict] = None,
) -> Optional[dict[str, Any]]:
    """
    Select and call the appropriate OData domain tool for *group*.

    Parameters
    ----------
    group : dict
        Error group as produced by the grouper (must contain ``migration_object``,
        ``category``, ``extracted_keys``).
    call_mcp_tool : Callable
        Async ``(tool_name, params) -> dict`` callable. Injected by the caller so
        this module has no knowledge of the MCP transport layer.
    object_skill : dict, optional
        Loaded skill YAML content for the migration object (optional hints).

    Returns
    -------
    dict | None
        OData check result dict, or ``None`` when no applicable tool found.

    Raises
    ------
    PermissionError
        When a non-GET call is attempted (propagated from tool layer).
    """
    domain = _infer_domain_from_group(group, object_skill)
    if not domain:
        return None

    domain_map = _load_domain_map()
    entry = domain_map.get(domain)
    if not entry:
        return None

    module_name = entry["tool_module"]
    function_name = entry["tool_function"]

    try:
        mod = importlib.import_module(module_name)
        factory = getattr(mod, function_name)
        tool_instance = factory(call_mcp_tool)
    except (ImportError, AttributeError) as exc:
        logger.error("Failed to load OData tool for domain %s: %s", domain, exc)
        return None

    extracted_keys = group.get("extracted_keys", {})
    if not extracted_keys:
        logger.debug(
            "No extracted keys for group %s — skipping OData check",
            group.get("group_id"),
        )
        return None

    try:
        getter_name = f"get_{domain}"
        getter = getattr(tool_instance, getter_name, None)
        if getter is None:
            getter = next(
                (
                    getattr(tool_instance, m)
                    for m in dir(tool_instance)
                    if m.startswith("get_") and callable(getattr(tool_instance, m))
                ),
                None,
            )
        if getter is None:
            logger.error("No getter method found for domain %s", domain)
            return None
        return await getter(**extracted_keys)
    except PermissionError:
        raise
    except Exception as exc:
        logger.error("OData check failed for domain %s: %s", domain, exc)
        return {
            "domain": domain,
            "key_filters": extracted_keys,
            "result": "error",
            "matched_values": {},
            "error_message": str(exc),
        }
