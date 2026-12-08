"""
core.artefact_guard — Citation validator (R10).

Verifies that every Note/KBA/URL in the generated report is traceable to an
actual MCP tool response from the current session. Prevents hallucinated artefacts.

Framework-neutral: no sap_cloud_sdk, a2a, or langchain imports.
"""
from __future__ import annotations
import json
import re
from typing import Any

_NOTE_PATTERN = re.compile(r"\b(\d{7,10})\b")       # SAP Note numbers: 7-10 digits
_URL_PATTERN = re.compile(r"https?://[^\s\"'<>]+")
_TCODE_PATTERN = re.compile(r"\b([A-Z]{2,8}[0-9]{0,4})\b")


def validate_report_citations(
    sections: list[dict[str, Any]],
    session_tool_responses: dict[str, Any],
) -> list[dict[str, str]]:
    """
    For every cited Note number, KBA, and URL in *sections*, verify that it
    appears verbatim in *session_tool_responses*.

    Sections with violations have their ``needs_verification`` list updated in-place.

    Parameters
    ----------
    sections : list[dict]
        Report sections as produced by :mod:`core.report_generator`.
    session_tool_responses : dict
        Map of ``tool_name -> raw_response_str`` accumulated during the session.

    Returns
    -------
    list[dict]
        Violation records, each with keys:
        ``group_id``, ``field``, ``value``, ``reason``.
    """
    violations: list[dict[str, str]] = []
    all_response_text = _flatten_responses(session_tool_responses)

    for section in sections:
        group_id = section.get("group_id", "unknown")

        for source in section.get("cited_sources", []):
            # Note / KBA numbers
            for note_num in _NOTE_PATTERN.findall(source):
                if note_num not in all_response_text:
                    violations.append({
                        "group_id": group_id,
                        "field": "note_number",
                        "value": note_num,
                        "reason": "Note number not found in any MCP tool response from this session",
                    })
                    _add_needs_verification(
                        section,
                        f"Note {note_num} could not be verified against retrieved sources",
                    )
            # URLs
            for url in _URL_PATTERN.findall(source):
                if url not in all_response_text:
                    violations.append({
                        "group_id": group_id,
                        "field": "url",
                        "value": url,
                        "reason": "URL not found in any MCP tool response from this session",
                    })
                    _add_needs_verification(
                        section,
                        f"URL {url[:80]}… could not be verified against retrieved sources",
                    )

        # Transaction codes in resolution steps (heuristic)
        for step in section.get("resolution_steps", []):
            for tcode in _TCODE_PATTERN.findall(step):
                if len(tcode) <= 6 and not tcode.isalpha() and tcode not in all_response_text:
                    violations.append({
                        "group_id": group_id,
                        "field": "transaction_code",
                        "value": tcode,
                        "reason": "Transaction code not found in any retrieved SAP Note or Help page",
                    })
                    _add_needs_verification(
                        section,
                        f"Transaction code {tcode} could not be verified against retrieved sources",
                    )

    return violations


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _flatten_responses(session_tool_responses: dict[str, Any]) -> str:
    parts = []
    for v in session_tool_responses.values():
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, (list, dict)):
            parts.append(json.dumps(v))
    return " ".join(parts)


def _add_needs_verification(section: dict[str, Any], message: str) -> None:
    nv = section.setdefault("needs_verification", [])
    if message not in nv:
        nv.append(message)
