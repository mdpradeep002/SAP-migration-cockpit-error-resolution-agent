"""
core.log_parser — Generic Migration Cockpit log parser with prompt-injection protection.

Framework-neutral: no sap_cloud_sdk, a2a, or langchain imports.
"""
from __future__ import annotations
import csv
import io
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_EXPECTED_COLUMNS = {"type", "message title", "message class", "message number", "message count", "date and time"}
_RETAINED_TYPES = {"error", "warning"}

_INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(previous|all)\s+instructions?|system\s*prompt|you\s+are\s+(now\s+)?a|"
    r"act\s+as|forget\s+(everything|your)|disregard\s+(all|your)|<\s*/?system\s*>|"
    r"\[INST\]|\[SYS\]|###\s*instruction)",
    re.IGNORECASE,
)


def sanitise_log_text(raw_text: str) -> str:
    """Wrap in <log-data> tags and neutralise prompt-injection attempts."""
    cleaned = re.sub(r"^[\s/#\\{}\[\]<>|`~*]+", "", raw_text.strip())
    if _INJECTION_PATTERNS.search(cleaned):
        cleaned = "[REDACTED: potential prompt injection detected]"
    return f"<log-data>{cleaned}</log-data>"


def _normalise_header(h: str) -> str:
    return h.strip().lower()


def _detect_delimiter(sample: str) -> str:
    for delim in ("\t", ";", ",", "|"):
        if delim in sample:
            return delim
    return ","


def _parse_csv_like(content: str) -> list[dict[str, Any]]:
    sample = content[:2000]
    delimiter = _detect_delimiter(sample)
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    rows = []
    for row in reader:
        normalised = {_normalise_header(k): v for k, v in row.items()}
        rows.append(normalised)
    return rows


def _try_parse_excel(raw_bytes: bytes) -> list[dict[str, Any]]:
    try:
        import openpyxl  # type: ignore
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [_normalise_header(str(h or "")) for h in next(rows_iter)]
        result = []
        for row in rows_iter:
            result.append(dict(zip(headers, [str(v or "") for v in row])))
        return result
    except Exception as exc:
        logger.debug("Excel parse failed: %s", exc)
        return []


def _extract_value(tagged: str) -> str:
    """Strip <log-data> tags to get the raw value for processing."""
    return tagged.replace("<log-data>", "").replace("</log-data>", "").strip()


def parse_log(content: Any, migration_object: str = "", release: str = "") -> dict:
    """
    Parse a Migration Cockpit message log.

    Parameters
    ----------
    content : str | bytes
        str  — CSV/text log content, or a file path (no newline, < 300 chars)
        bytes — Excel (.xlsx) or UTF-8 encoded text
    migration_object : str, optional
    release : str, optional

    Returns
    -------
    dict with keys:
        migration_object, release, unique_groups (list), total_rows (int),
        retained_errors (int), unique_group_count (int)
    """
    raw_rows: list[dict[str, Any]] = []

    if isinstance(content, bytes):
        raw_rows = _try_parse_excel(content)
        if not raw_rows:
            raw_rows = _parse_csv_like(content.decode("utf-8", errors="replace"))
    elif isinstance(content, str):
        if "\n" not in content and len(content) < 300:
            try:
                with open(content, "rb") as f:
                    data = f.read()
                raw_rows = _try_parse_excel(data)
                if not raw_rows:
                    raw_rows = _parse_csv_like(data.decode("utf-8", errors="replace"))
            except (OSError, IOError):
                raw_rows = _parse_csv_like(content)
        else:
            raw_rows = _parse_csv_like(content)

    total_rows = len(raw_rows)

    sanitised_rows = []
    for row in raw_rows:
        sanitised = {k: sanitise_log_text(str(v)) if isinstance(v, str) else v
                     for k, v in row.items()}
        sanitised_rows.append(sanitised)

    retained = [
        r for r in sanitised_rows
        if _extract_value(r.get("type", "")).lower() in _RETAINED_TYPES
    ]

    groups: dict[tuple, dict] = {}
    for row in retained:
        mc = _extract_value(row.get("message class", ""))
        mn = _extract_value(row.get("message number", ""))
        key = (mc, mn)
        if key not in groups:
            groups[key] = {
                "message_class": mc,
                "message_number": mn,
                "message_title": _extract_value(row.get("message title", "")),
                "message_type": _extract_value(row.get("type", "")),
                "total_count": 0,
                "sample_records": [],
            }
        try:
            count = int(_extract_value(row.get("message count", "1")) or "1")
        except ValueError:
            count = 1
        groups[key]["total_count"] += count
        if len(groups[key]["sample_records"]) < 5:
            groups[key]["sample_records"].append(row)

    unique_groups = list(groups.values())

    if unique_groups:
        logger.info(
            "M2.achieved: log parsed — total_rows=%d, retained_errors=%d, unique_groups=%d",
            total_rows, len(retained), len(unique_groups),
        )
    else:
        logger.warning(
            "M2.missed: log parse produced zero groups — reason=%s",
            "no error/warning rows" if total_rows > 0 else "empty log",
        )

    return {
        "migration_object": migration_object,
        "release": release,
        "unique_groups": unique_groups,
        "total_rows": total_rows,
        "retained_errors": len(retained),
        "unique_group_count": len(unique_groups),
    }
