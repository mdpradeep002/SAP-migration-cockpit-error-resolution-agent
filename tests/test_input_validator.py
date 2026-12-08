"""Tests for input_validator.py (R01)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

from input_validator import validate_inputs, auto_detect_migration_object


def test_all_inputs_present():
    result = validate_inputs("S/4HANA 2023 FPS02", "Product / Material Master", "Type\tMessage Class\n")
    assert result.valid is True
    assert result.missing == []


def test_missing_release():
    result = validate_inputs(None, "Cost Center", "some log content\n")
    assert result.valid is False
    assert any("release" in m.lower() for m in result.missing)


def test_missing_log():
    result = validate_inputs("S/4HANA 2023", "Cost Center", None)
    assert result.valid is False
    assert any("log" in m.lower() for m in result.missing)


def test_missing_all():
    result = validate_inputs(None, None, None)
    assert result.valid is False
    assert len(result.missing) >= 2


def test_auto_detect_product():
    log_text = "Error\tMaterial number MATNR-001 does not exist\tM3\t305\t1\t"
    result = validate_inputs("S/4HANA 2023", None, log_text)
    # Should infer something or fall back to unknown/custom — either way valid=True if release+log present
    assert result.valid is True


def test_auto_detect_returns_match():
    detection = auto_detect_migration_object("Error in MARA record for Material Master migration")
    assert detection is not None
    canonical, confidence = detection
    assert "material" in canonical.lower() or "product" in canonical.lower()
    assert confidence > 0


def test_unknown_object_allowed():
    result = validate_inputs("S/4HANA 2023", None, "some custom log content xyz")
    # No detection → unknown/custom; still valid because release+log present
    assert result.valid is True
