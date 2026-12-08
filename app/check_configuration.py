"""
app/check_configuration.py — Thin adapter: re-exports core.check_configuration.
"""
from core.check_configuration import (  # noqa: F401  (re-export)
    ConfigDataSource,
    MockConfigDataSource,
    ODataV4ConfigDataSource,
    get_data_source,
    check_configuration,
    _load_whitelist,
)
