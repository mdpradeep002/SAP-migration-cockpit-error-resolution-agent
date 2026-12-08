"""
app/artefact_guard.py — Thin adapter: re-exports core.artefact_guard.
"""
from core.artefact_guard import (  # noqa: F401  (re-export)
    validate_report_citations,
    _flatten_responses,
    _add_needs_verification,
)
