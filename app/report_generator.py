"""
app/report_generator.py — Thin adapter: re-exports core.report_generator.
"""
from core.report_generator import (  # noqa: F401  (re-export)
    generate_report,
    export_as_text,
    export_as_docx,
    REPORT_HEADER,
    _category_label,
    _determine_most_important_action,
    _CATEGORY_ROLE_MAP,
)
