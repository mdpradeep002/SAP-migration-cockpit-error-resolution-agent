"""Tests for artefact_guard.py (R10)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

from artefact_guard import validate_report_citations


def _make_section(group_id, cited_sources=None, resolution_steps=None):
    return {
        "group_id": group_id,
        "cited_sources": cited_sources or [],
        "resolution_steps": resolution_steps or [],
        "needs_verification": [],
    }


def test_fabricated_note_caught():
    # Note number 9999999 must NOT appear in session_responses to trigger a violation
    sections = [_make_section("G1", cited_sources=["SAP Note 9999999 — Invented Note | https://abc.def.ghi | release fit unknown | [source: SAP_NOTES_MCP, query: M3 305]"])]
    session_responses = {"notes_response": "completely unrelated content about other messages"}
    violations = validate_report_citations(sections, session_responses)
    # Either the note number 9999999 or the URL is flagged
    flagged_values = [v["value"] for v in violations]
    assert "9999999" in flagged_values or any("abc.def" in v for v in flagged_values)
    assert sections[0]["needs_verification"]  # flag was added


def test_valid_note_from_mock_passes():
    sections = [_make_section("G2", cited_sources=["SAP Note 1234567 — Valid Note | https://launchpad.support.sap.com/1234567 | ✓ release applies | [source: SAP_NOTES_MCP, query: M3 305]"])]
    session_responses = {"notes_response": "1234567 https://launchpad.support.sap.com/1234567 some other content"}
    violations = validate_report_citations(sections, session_responses)
    # 1234567 should pass because it IS in the session response
    note_violations = [v for v in violations if v["value"] == "1234567"]
    assert len(note_violations) == 0


def test_no_sources_no_violations():
    sections = [_make_section("G3")]
    violations = validate_report_citations(sections, {})
    assert violations == []


def test_needs_verification_added_for_violation():
    sections = [_make_section("G4", cited_sources=["SAP Note 8888888 — Fabricated | https://fake.url | unknown | [source: MCP, query: test]"])]
    validate_report_citations(sections, {"data": "nothing matching"})
    assert len(sections[0]["needs_verification"]) > 0


def test_multiple_sections_independent():
    s1 = _make_section("G5", cited_sources=["SAP Note 1111111 — Note1 | link | fit | [source: MCP, query: q]"])
    s2 = _make_section("G6", cited_sources=["SAP Note 2222222 — Note2 | link | fit | [source: MCP, query: q]"])
    session_responses = {"r1": "1111111", "r2": "other data"}
    violations = validate_report_citations([s1, s2], session_responses)
    # 1111111 passes; 2222222 fails
    failing = [v["value"] for v in violations]
    assert "2222222" in failing
    assert "1111111" not in failing
