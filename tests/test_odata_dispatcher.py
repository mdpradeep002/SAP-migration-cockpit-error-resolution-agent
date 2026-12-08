"""Tests for odata_dispatcher.py (R07)."""
import sys, os, asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

import pytest
from odata_dispatcher import _infer_domain_from_group, dispatch_odata_check
from odata_tools._base import ODataToolBase


def test_infer_product_from_keys():
    group = {"category": "missing_dependent_master_data", "extracted_keys": {"Product": "PUMP-001"}, "migration_object": ""}
    domain = _infer_domain_from_group(group)
    assert domain == "product"


def test_infer_business_partner_from_keys():
    group = {"category": "missing_dependent_master_data", "extracted_keys": {"BusinessPartner": "10001234"}, "migration_object": ""}
    domain = _infer_domain_from_group(group)
    assert domain == "business_partner"


def test_infer_cost_center_from_keys():
    group = {"category": "missing_dependent_master_data", "extracted_keys": {"CostCenter": "CC001"}, "migration_object": ""}
    domain = _infer_domain_from_group(group)
    assert domain == "cost_center"


def test_infer_bank_from_keys():
    group = {"category": "missing_dependent_master_data", "extracted_keys": {"BankInternalID": "DEUTDEDB"}, "migration_object": ""}
    domain = _infer_domain_from_group(group)
    assert domain == "bank"


def test_no_keys_returns_none():
    group = {"category": "source_data", "extracted_keys": {}, "migration_object": ""}
    domain = _infer_domain_from_group(group)
    assert domain is None


def test_no_non_get_calls():
    """Verify that ODataToolBase raises PermissionError for non-GET calls."""
    from odata_tools._base import make_get_only_guard

    async def fake_tool(tool_name, params, http_method="GET"):
        return {"result": "found"}

    guarded = make_get_only_guard(fake_tool)

    async def run():
        with pytest.raises(PermissionError):
            await guarded("tool", {}, http_method="POST")

    asyncio.get_event_loop().run_until_complete(run())


def test_domain_map_all_entries_valid():
    """Every domain in odata_domain_map.json must have required fields."""
    import json
    cfg_path = os.path.join(os.path.dirname(__file__), '..', 'app', 'config', 'odata_domain_map.json')
    with open(cfg_path) as f:
        domain_map = json.load(f)
    for domain, entry in domain_map.items():
        assert "api_ord_id" in entry, f"Missing api_ord_id for {domain}"
        assert "access" in entry, f"Missing access for {domain}"
        assert entry["access"] == "GET only", f"Non-GET access for {domain}"
        assert "migration_objects" in entry, f"Missing migration_objects for {domain}"
        assert len(entry["migration_objects"]) > 0, f"Empty migration_objects for {domain}"
