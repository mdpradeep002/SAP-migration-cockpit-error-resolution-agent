"""
app/input_validator.py — Thin adapter: re-exports core.input_validator.
"""
from core.input_validator import (  # noqa: F401  (re-export)
    auto_detect_migration_object,
    validate_inputs,
    ValidationResult,
    set_skills_dir,
    _load_supported_objects,
    _normalise,
)
