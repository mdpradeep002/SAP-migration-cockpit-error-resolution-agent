"""Tests for report_generator.py (R08)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

from report_generator import generate_report, export_as_text


def _make_evidence(group_id, category, notes=None, help_pages=None, odata_checks=None):
    return {
        "group": {
            "group_id": group_id,
            "category": category,
            "log_groups": [
                {"message_class": "M3", "message_number": "305", "message_title": "Material does not exist",
                 "message_type": "Error", "total_count": 3, "sample_records": [{"row": 1}]}
            ],
            "root_cause_summary": f"Test root cause for {group_id}",
            "extracted_keys": {},
        },
        "notes": notes or [],
        "help_pages": help_pages or [],
        "odata_checks": odata_checks or [],
        "config_checks": [],
        "needs_verification": [],
        "resolution_steps": [],
    }


def test_summary_table_row_count():
    ev = [_make_evidence("G1", "source_data"), _make_evidence("G2", "target_configuration")]
    report = generate_report(ev, "Product / Material Master", "S/4HANA 2023")
    assert len(report["sections"]) == 2


def test_all_required_fields_present():
    ev = [_make_evidence("G1", "source_data")]
    report = generate_report(ev, "Product / Material Master", "S/4HANA 2023")
    section = report["sections"][0]
    for field in ["group_id", "message_refs", "short_text", "count", "category",
                  "sample_records", "root_cause", "live_evidence", "cited_sources",
                  "resolution_steps", "responsible_role", "confidence", "needs_verification"]:
        assert field in section, f"Missing field: {field}"


def test_needs_verification_for_no_evidence():
    ev = [_make_evidence("G1", "target_configuration")]  # no notes, no help, no odata
    report = generate_report(ev, "Cost Center", "S/4HANA 2023")
    section = report["sections"][0]
    assert section["confidence"] == "Low"
    assert len(section["needs_verification"]) > 0


def test_high_confidence_with_notes_and_evidence():
    ev = [_make_evidence("G1", "missing_dependent_master_data",
                         notes=[{"note_number": "3456789", "title": "Test", "link": "http://x",
                                 "component": "MM", "release_range": "2023+", "release_fit": True,
                                 "source_tool": "SAP_NOTES_MCP", "query_used": "M3 305"}],
                         odata_checks=[{"domain": "product", "key_filters": {"Product": "P1"},
                                        "result": "found", "matched_values": {"Product": "P1"}, "error_message": ""}])]
    report = generate_report(ev, "Product", "S/4HANA 2023",
                              session_tool_responses={"notes": "3456789 http://x"})
    assert report["sections"][0]["confidence"] == "High"


def test_most_important_next_action_present():
    ev = [_make_evidence("G1", "source_data")]
    report = generate_report(ev, "Product", "S/4HANA 2023")
    assert report["most_important_next_action"]
    assert len(report["most_important_next_action"]) > 5


def test_responsible_role_mapping():
    for category, expected_role in [
        ("source_data", "Migration Consultant"),
        ("value_mapping", "Migration Consultant"),
        ("target_configuration", "Functional Consultant"),
        ("missing_dependent_master_data", "Functional Consultant"),
        ("authorization_technical", "Basis"),
    ]:
        ev = [_make_evidence("G1", category)]
        report = generate_report(ev, "Object", "S/4HANA 2023")
        assert report["sections"][0]["responsible_role"] == expected_role


def test_export_as_text():
    ev = [_make_evidence("G1", "source_data")]
    report = generate_report(ev, "Product / Material Master", "S/4HANA 2023")
    text = export_as_text(report)
    assert "SAP MIGRATION COCKPIT ERROR RESOLUTION AGENT" in text
    assert "Product / Material Master" in text
    assert "MOST IMPORTANT NEXT ACTION" in text
