"""
core.check_configuration — Generic configuration-entity check tool (R07a).

Framework-neutral: no sap_cloud_sdk, a2a, or langchain imports.

Phase 1 (current): mock fixture backed.
Phase 2: set env var ZAPI_MIG_CONFIG_CHECK_URL to swap to a real OData V4 service
         without changing any agent code.
"""
from __future__ import annotations
import json
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data source abstraction (interface stable across both phases)
# ---------------------------------------------------------------------------

class ConfigDataSource(ABC):
    @abstractmethod
    def lookup(
        self, entity_name: str, key_filters: dict[str, str]
    ) -> tuple[str, dict[str, Any]]:
        """Return ``(result, matched_values)`` where result is ``'found'`` or ``'not_found'``."""


class MockConfigDataSource(ConfigDataSource):
    """Reads mock data from ``config/mock_config_data.json``."""

    def __init__(self, data_file: Optional[str] = None) -> None:
        if data_file:
            cfg_path = data_file
        else:
            # core/ lives inside app/; config/ is a sibling of core/
            cfg_path = str(Path(__file__).parent.parent / "config" / "mock_config_data.json")
        with open(cfg_path) as f:
            self._data: dict = json.load(f)

    def lookup(
        self, entity_name: str, key_filters: dict[str, str]
    ) -> tuple[str, dict[str, Any]]:
        entity_data = self._data.get(entity_name, {})
        if not entity_data:
            return "not_found", {}

        filter_values = list(key_filters.values())
        if len(filter_values) == 1:
            key = filter_values[0]
            if key in entity_data:
                return "found", entity_data[key]
        else:
            composite = "|".join(filter_values)
            if composite in entity_data:
                return "found", entity_data[composite]
            composite_rev = "|".join(reversed(filter_values))
            if composite_rev in entity_data:
                return "found", entity_data[composite_rev]
            first_val = filter_values[0]
            if first_val in entity_data:
                return "found", entity_data[first_val]

        return "not_found", {}


class ODataV4ConfigDataSource(ConfigDataSource):
    """
    Calls ``ZAPI_MIG_CONFIG_CHECK`` (OData V4) for real configuration lookups.
    Activated when ``ZAPI_MIG_CONFIG_CHECK_URL`` env var is set.
    """

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url

    def lookup(
        self, entity_name: str, key_filters: dict[str, str]
    ) -> tuple[str, dict[str, Any]]:
        raise NotImplementedError(
            "OData V4 config check service not yet implemented. "
            "Replace with real httpx GET call to ZAPI_MIG_CONFIG_CHECK."
        )


# ---------------------------------------------------------------------------
# Whitelist
# ---------------------------------------------------------------------------

_WHITELIST: Optional[list[str]] = None


def _load_whitelist(whitelist_file: Optional[str] = None) -> list[str]:
    global _WHITELIST
    if _WHITELIST is None or whitelist_file:
        if whitelist_file:
            cfg_path = whitelist_file
        else:
            cfg_path = str(
                Path(__file__).parent.parent / "config" / "config_entity_whitelist.json"
            )
        with open(cfg_path) as f:
            _WHITELIST = json.load(f)["entities"]
    return _WHITELIST


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_data_source() -> ConfigDataSource:
    """Return the active :class:`ConfigDataSource` (mock unless env var is set)."""
    odata_url = os.environ.get("ZAPI_MIG_CONFIG_CHECK_URL")
    if odata_url:
        return ODataV4ConfigDataSource(odata_url)
    return MockConfigDataSource()


def check_configuration(
    entity_name: str,
    key_filters: dict[str, str],
    data_source: Optional[ConfigDataSource] = None,
) -> dict[str, Any]:
    """
    Check whether a configuration key exists for a whitelisted entity.

    Parameters
    ----------
    entity_name : str
        Name of the configuration entity (must be on the whitelist).
    key_filters : dict
        Key/value pairs that identify the specific entry to look up.
    data_source : ConfigDataSource, optional
        Inject a custom data source (useful for testing). Defaults to
        :func:`get_data_source`.

    Returns
    -------
    dict
        ``entity_name``, ``key_filters``, ``result`` (found/not_found),
        ``matched_values``, ``source`` (mock_fixture or odata_v4).
    """
    whitelist = _load_whitelist()
    if entity_name not in whitelist:
        raise ValueError(
            f"Entity '{entity_name}' is not on the configuration check whitelist. "
            f"Allowed entities: {whitelist}"
        )

    ds = data_source or get_data_source()
    result, matched_values = ds.lookup(entity_name, key_filters)

    return {
        "entity_name": entity_name,
        "key_filters": key_filters,
        "result": result,
        "matched_values": matched_values,
        "source": "mock_fixture" if isinstance(ds, MockConfigDataSource) else "odata_v4",
    }
