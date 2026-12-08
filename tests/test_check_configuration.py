"""Tests for check_configuration.py (R07a)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

import pytest
from check_configuration import check_configuration, MockConfigDataSource


def test_found_plant():
    result = check_configuration("plant", {"Plant": "1000"})
    assert result["result"] == "found"
    assert result["entity_name"] == "plant"
    assert result["matched_values"]["Plant"] == "1000"
    assert result["source"] == "mock_fixture"


def test_not_found_plant():
    result = check_configuration("plant", {"Plant": "9999"})
    assert result["result"] == "not_found"
    assert result["matched_values"] == {}


def test_found_company_code():
    result = check_configuration("company_code", {"CompanyCode": "1000"})
    assert result["result"] == "found"


def test_not_on_whitelist():
    with pytest.raises(ValueError, match="not on the configuration check whitelist"):
        check_configuration("unknown_entity_xyz", {"key": "value"})


def test_all_whitelist_entities_recognised():
    """Every entity on the whitelist must be accepted without ValueError."""
    import json
    cfg_path = os.path.join(os.path.dirname(__file__), '..', 'app', 'config', 'config_entity_whitelist.json')
    with open(cfg_path) as f:
        whitelist = json.load(f)["entities"]
    for entity in whitelist:
        # Should not raise
        result = check_configuration(entity, {"key": "NONEXISTENT_XYZ_999"})
        assert result["result"] in ("found", "not_found")


def test_mock_data_source_composite_key():
    result = check_configuration("storage_location", {"Plant": "1000", "StorageLocation": "0001"})
    assert result["result"] == "found"


def test_interface_contract_mock():
    ds = MockConfigDataSource()
    result_str, matched = ds.lookup("currency", {"Currency": "EUR"})
    assert result_str == "found"
    assert matched["Currency"] == "EUR"


def test_interface_contract_not_found():
    ds = MockConfigDataSource()
    result_str, matched = ds.lookup("currency", {"Currency": "ZZZ"})
    assert result_str == "not_found"
    assert matched == {}
