"""
core.input_validator — Mandatory input gate and migration-object auto-detection.

Framework-neutral: no sap_cloud_sdk, a2a, or langchain imports.
"""
from __future__ import annotations
import json
import logging
import os
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Lazily loaded from supported-objects.json (adjacent skills/ directory).
_SUPPORTED_OBJECTS: Optional[list[dict]] = None

# Allow callers to override the data-file location (useful for tests).
_SKILLS_DIR_OVERRIDE: Optional[str] = None


def set_skills_dir(path: str) -> None:
    """Override the directory that contains supported-objects.json (for testing)."""
    global _SKILLS_DIR_OVERRIDE, _SUPPORTED_OBJECTS
    _SKILLS_DIR_OVERRIDE = path
    _SUPPORTED_OBJECTS = None  # flush cache


def _load_supported_objects() -> list[dict]:
    global _SUPPORTED_OBJECTS
    if _SUPPORTED_OBJECTS is None:
        if _SKILLS_DIR_OVERRIDE:
            cfg_path = os.path.join(_SKILLS_DIR_OVERRIDE, "supported-objects.json")
        else:
            # core/ lives inside app/; skills/ is a sibling of core/
            cfg_path = str(Path(__file__).parent.parent / "skills" / "supported-objects.json")
        with open(cfg_path) as f:
            _SUPPORTED_OBJECTS = json.load(f)["objects"]
    return _SUPPORTED_OBJECTS


def _normalise(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def auto_detect_migration_object(log_text: str) -> Optional[tuple[str, float]]:
    """
    Scan *log_text* against the supported-objects list.

    Returns ``(canonical_name, confidence_0_to_1)`` or ``None``.
    """
    objects = _load_supported_objects()
    log_norm = _normalise(log_text)
    best_match: Optional[str] = None
    best_score = 0.0

    for obj in objects:
        candidates = [obj["canonical"]] + obj.get("aliases", [])
        for candidate in candidates:
            cand_norm = _normalise(candidate)
            if cand_norm and cand_norm in log_norm:
                score = len(cand_norm) / max(len(log_norm), 1)
                if score > best_score:
                    best_score = score
                    best_match = obj["canonical"]

    if best_match and best_score > 0:
        return (best_match, min(best_score * 10, 1.0))
    return None


class ValidationResult:
    """Result of :func:`validate_inputs`."""

    def __init__(
        self,
        valid: bool,
        missing: list[str],
        inferred_object: Optional[str] = None,
        inferred_confidence: float = 0.0,
    ) -> None:
        self.valid = valid
        self.missing = missing
        self.inferred_object = inferred_object
        self.inferred_confidence = inferred_confidence


def validate_inputs(
    release: Optional[str],
    migration_object: Optional[str],
    log_content: Optional[str],
) -> ValidationResult:
    """
    Validate mandatory inputs. Auto-detects *migration_object* from *log_content*
    when not supplied explicitly.

    Emits M1 milestone log on success or failure.
    """
    missing: list[str] = []
    if not release or not release.strip():
        missing.append("S/4HANA release and edition")
    if not log_content or not log_content.strip():
        missing.append("message log")

    inferred_object: Optional[str] = None
    inferred_confidence = 0.0

    if not migration_object or not migration_object.strip():
        if log_content:
            detection = auto_detect_migration_object(log_content)
            if detection:
                inferred_object, inferred_confidence = detection
            # else: effective_object stays "unknown/custom" at call site

    row_count = len(log_content.splitlines()) if log_content else 0

    if missing:
        logger.warning(
            "M1.missed: mandatory input(s) absent — missing=%s; analysis blocked", missing
        )
        return ValidationResult(
            valid=False,
            missing=missing,
            inferred_object=inferred_object,
            inferred_confidence=inferred_confidence,
        )

    effective = inferred_object or migration_object or "unknown/custom"
    logger.info(
        "M1.achieved: inputs validated — release=%s, object=%s, log_rows=%d",
        release, effective, row_count,
    )
    return ValidationResult(
        valid=True,
        missing=[],
        inferred_object=inferred_object,
        inferred_confidence=inferred_confidence,
    )
