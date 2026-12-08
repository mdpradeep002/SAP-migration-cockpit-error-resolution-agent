"""
app/log_parser.py — Thin adapter: re-exports core.log_parser for Joule/LangChain use.
Add framework-specific concerns here; keep core/ framework-neutral.
"""
from core.log_parser import (  # noqa: F401  (re-export)
    parse_log,
    sanitise_log_text,
    _extract_value,
    _INJECTION_PATTERNS,
    _RETAINED_TYPES,
)
