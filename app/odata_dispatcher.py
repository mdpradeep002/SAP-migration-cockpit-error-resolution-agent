"""
app/odata_dispatcher.py — Thin adapter: re-exports core.odata_dispatcher.
"""
from core.odata_dispatcher import (  # noqa: F401  (re-export)
    dispatch_odata_check,
    set_domain_map_file,
    _load_domain_map,
    _infer_domain_from_group,
)
