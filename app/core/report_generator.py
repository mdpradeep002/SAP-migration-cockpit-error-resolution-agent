"""
core.report_generator — Resolution report builder and exporter.

Framework-neutral: no sap_cloud_sdk, a2a, or langchain imports.
"""
from __future__ import annotations
import logging
from typing import Any

logger = logging.getLogger(__name__)

REPORT_HEADER = "SAP Migration Cockpit Error Resolution Agent"

_CATEGORY_ROLE_MAP = {
    "source_data": "Migration Consultant",
    "value_mapping": "Migration Consultant",
    "target_configuration": "Functional Consultant",
    "missing_dependent_master_data": "Functional Consultant",
    "authorization_technical": "Basis",
}


def generate_report(
    evidence_results: list[dict[str, Any]],
    migration_object: str,
    release: str,
    session_tool_responses: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build the resolution report from evidence results.

    Runs :func:`core.artefact_guard.validate_report_citations` before finalising.
    """
    from core.artefact_guard import validate_report_citations

    sections = []
    for ev in evidence_results:
        group = ev.get("group", {})
        category = group.get("category", "")
        notes = ev.get("notes", [])
        help_pages = ev.get("help_pages", [])
        odata_checks = ev.get("odata_checks", [])
        config_checks = ev.get("config_checks", [])
        needs_verification = list(ev.get("needs_verification", []))

        has_notes = bool(notes)
        has_help = bool(help_pages)
        has_evidence = bool(odata_checks) or bool(config_checks)
        if has_notes and (has_help or has_evidence):
            confidence = "High"
        elif has_notes or has_help or has_evidence:
            confidence = "Medium"
        else:
            confidence = "Low"
            if not needs_verification:
                needs_verification.append(
                    "No SAP Notes, Help pages, or live-system evidence retrieved for this group"
                )

        cited_sources = []
        for note in notes:
            fit = (
                "✓ release applies" if note.get("release_fit") is True
                else "✗ release may not apply" if note.get("release_fit") is False
                else "release fit unknown"
            )
            cited_sources.append(
                f"SAP Note {note.get('note_number', '')} — {note.get('title', '')} | "
                f"{note.get('link', '')} | {fit} | "
                f"[source: {note.get('source_tool', '')}, query: {note.get('query_used', '')}]"
            )
        for page in help_pages:
            cited_sources.append(
                f"SAP Help: {page.get('title', '')} | {page.get('url', '')} | "
                f"{page.get('release_applicability', '')} | "
                f"[source: {page.get('source_tool', '')}, query: {page.get('query_used', '')}]"
            )

        live_evidence = []
        for oc in odata_checks:
            if oc.get("result") == "found":
                live_evidence.append(
                    f"[OData/{oc.get('domain','')}] {oc.get('key_filters',{})} → FOUND: {oc.get('matched_values',{})}"
                )
            elif oc.get("result") == "not_found":
                live_evidence.append(
                    f"[OData/{oc.get('domain','')}] {oc.get('key_filters',{})} → NOT FOUND"
                )
                needs_verification.append(
                    f"Entity {oc.get('domain','')} with key {oc.get('key_filters',{})} not found — verify or create"
                )
            else:
                live_evidence.append(
                    f"[OData/{oc.get('domain','')}] {oc.get('key_filters',{})} → ERROR: {oc.get('error_message','')}"
                )
                needs_verification.append(
                    f"OData check for {oc.get('domain','')} failed — {oc.get('error_message','')}"
                )
        for cc in config_checks:
            if cc.get("result") == "found":
                live_evidence.append(
                    f"[Config/{cc.get('entity_name','')}] {cc.get('key_filters',{})} → FOUND "
                    f"({cc.get('source','')}: {cc.get('matched_values',{})})"
                )
            else:
                live_evidence.append(
                    f"[Config/{cc.get('entity_name','')}] {cc.get('key_filters',{})} → NOT FOUND ({cc.get('source','')})"
                )
                needs_verification.append(
                    f"Configuration entity {cc.get('entity_name','')} with key {cc.get('key_filters',{})} "
                    "not found — create in Customizing"
                )

        resolution_steps = ev.get("resolution_steps", [])
        if not resolution_steps and cited_sources:
            resolution_steps = [
                "Review the cited SAP Notes and Help pages for resolution guidance.",
                "Apply the fix described in the highest-relevance Note for your release.",
            ]
        elif not resolution_steps:
            resolution_steps = [
                "Needs verification — no resolution steps available without retrieved sources."
            ]

        log_groups = group.get("log_groups", [])
        message_refs = [
            f"{lg.get('message_class','')}/{lg.get('message_number','')}" for lg in log_groups
        ]
        total_count = sum(lg.get("total_count", 0) for lg in log_groups)
        sample_records: list = []
        for lg in log_groups:
            sample_records.extend(lg.get("sample_records", [])[:2])
        sample_records = sample_records[:5]

        section = {
            "group_id": group.get("group_id", ""),
            "message_refs": message_refs,
            "short_text": group.get("root_cause_summary", ""),
            "count": total_count,
            "category": _category_label(category),
            "sample_records": sample_records,
            "root_cause": group.get("root_cause_summary", ""),
            "live_evidence": live_evidence,
            "cited_sources": cited_sources,
            "resolution_steps": resolution_steps,
            "responsible_role": _CATEGORY_ROLE_MAP.get(category, "Migration Consultant"),
            "confidence": confidence,
            "needs_verification": needs_verification,
        }
        sections.append(section)

    if session_tool_responses:
        violations = validate_report_citations(sections, session_tool_responses)
        if violations:
            logger.warning(
                "Artefact guard found %d violation(s): %s", len(violations), violations
            )

    action = _determine_most_important_action(sections)
    resolved = sum(1 for s in sections if not s.get("needs_verification"))
    flagged = sum(1 for s in sections if s.get("needs_verification"))

    logger.info(
        'M5.achieved: report delivered — groups_resolved=%d, needs_verification=%d, '
        'most_important_action="%s"',
        resolved, flagged, action,
    )

    return {
        "migration_object": migration_object,
        "release": release,
        "sections": sections,
        "most_important_next_action": action,
    }


def _category_label(category: str) -> str:
    return {
        "source_data": "Source Data",
        "value_mapping": "Value Mapping",
        "target_configuration": "Target Configuration",
        "missing_dependent_master_data": "Missing Dependent Master Data",
        "authorization_technical": "Authorization / Technical",
    }.get(category, category)


def _determine_most_important_action(sections: list[dict]) -> str:
    priority_order = [
        "Target Configuration",
        "Missing Dependent Master Data",
        "Source Data",
        "Value Mapping",
        "Authorization / Technical",
    ]
    for priority_cat in priority_order:
        for section in sections:
            if section.get("category") == priority_cat and section.get("resolution_steps"):
                return f"[{priority_cat}] {section['resolution_steps'][0]}"
    if sections:
        return sections[0].get(
            "resolution_steps",
            ["Review the report and address the highest-confidence group first."],
        )[0]
    return "No actionable next step identified — review error groups manually."


# ---------------------------------------------------------------------------
# Exporters
# ---------------------------------------------------------------------------

def export_as_text(report: dict[str, Any]) -> str:
    lines = [
        "=" * 80,
        REPORT_HEADER.upper(),
        f"Migration Object: {report.get('migration_object', '')}",
        f"S/4HANA Release:  {report.get('release', '')}",
        "=" * 80,
        "",
        "SUMMARY TABLE",
        "-" * 80,
        f"{'Message Ref':<20} {'Short Text':<35} {'Count':>6} {'Category':<30} {'Confidence':<10}",
        "-" * 80,
    ]
    for s in report.get("sections", []):
        ref = ", ".join(s.get("message_refs", []))
        lines.append(
            f"{ref:<20} {s.get('short_text', '')[:34]:<35} {s.get('count', 0):>6} "
            f"{s.get('category', '')[:29]:<30} {s.get('confidence', ''):<10}"
        )
    lines += ["", "=" * 80, "DETAILED SECTIONS", "=" * 80]
    for i, s in enumerate(report.get("sections", []), 1):
        lines += [
            f"\n--- Group {i}: {', '.join(s.get('message_refs', []))} ---",
            f"Category:         {s.get('category', '')}",
            f"Confidence:       {s.get('confidence', '')}",
            f"Responsible Role: {s.get('responsible_role', '')}",
            f"Root Cause:       {s.get('root_cause', '')}",
            "",
            "Sample Affected Records:",
        ]
        for rec in s.get("sample_records", [])[:3]:
            lines.append(f"  {rec}")
        lines += ["", "Live System Evidence:"]
        for ev in s.get("live_evidence", []) or ["  None retrieved."]:
            lines.append(f"  {ev}")
        lines += ["", "Cited SAP Sources:"]
        for src in s.get("cited_sources", []) or ["  None retrieved — Needs verification."]:
            lines.append(f"  {src}")
        lines += ["", "Resolution Steps:"]
        for j, step in enumerate(s.get("resolution_steps", []), 1):
            lines.append(f"  {j}. {step}")
        if s.get("needs_verification"):
            lines += ["", "⚠  NEEDS VERIFICATION:"]
            for nv in s["needs_verification"]:
                lines.append(f"  - {nv}")

    lines += [
        "",
        "=" * 80,
        "MOST IMPORTANT NEXT ACTION",
        "-" * 80,
        report.get("most_important_next_action", ""),
        "=" * 80,
    ]
    return "\n".join(lines)


def export_as_docx(report: dict[str, Any]) -> bytes:
    try:
        from docx import Document  # type: ignore
        from docx.shared import RGBColor
        doc = Document()
        doc.add_heading(REPORT_HEADER, 0)
        doc.add_paragraph(f"Migration Object: {report.get('migration_object', '')}")
        doc.add_paragraph(f"S/4HANA Release: {report.get('release', '')}")
        doc.add_heading("Summary Table", level=1)
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        for idx, col in enumerate(["Message Ref", "Short Text", "Count", "Category", "Confidence"]):
            hdr[idx].text = col
        for s in report.get("sections", []):
            row = table.add_row().cells
            row[0].text = ", ".join(s.get("message_refs", []))
            row[1].text = s.get("short_text", "")[:60]
            row[2].text = str(s.get("count", 0))
            row[3].text = s.get("category", "")
            row[4].text = s.get("confidence", "")
        for i, s in enumerate(report.get("sections", []), 1):
            doc.add_heading(f"Group {i}: {', '.join(s.get('message_refs', []))}", level=1)
            doc.add_paragraph(
                f"Category: {s.get('category', '')} | Confidence: {s.get('confidence', '')} | "
                f"Role: {s.get('responsible_role', '')}"
            )
            doc.add_heading("Root Cause", level=2)
            doc.add_paragraph(s.get("root_cause", ""))
            doc.add_heading("Live System Evidence", level=2)
            for ev in s.get("live_evidence", []) or ["None retrieved."]:
                doc.add_paragraph(ev, style="List Bullet")
            doc.add_heading("Cited SAP Sources", level=2)
            for src in s.get("cited_sources", []) or ["None retrieved — Needs verification."]:
                doc.add_paragraph(src, style="List Bullet")
            doc.add_heading("Resolution Steps", level=2)
            for j, step in enumerate(s.get("resolution_steps", []), 1):
                doc.add_paragraph(f"{j}. {step}")
            if s.get("needs_verification"):
                doc.add_heading("⚠  Needs Verification", level=2)
                for nv in s["needs_verification"]:
                    p = doc.add_paragraph(nv, style="List Bullet")
                    p.runs[0].font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
        doc.add_heading("Most Important Next Action", level=1)
        doc.add_paragraph(report.get("most_important_next_action", ""))
        import io as _io
        buf = _io.BytesIO()
        doc.save(buf)
        return buf.getvalue()
    except ImportError:
        return export_as_text(report).encode("utf-8")
