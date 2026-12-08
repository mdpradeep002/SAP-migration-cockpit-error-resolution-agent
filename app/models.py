"""Shared data models for the SAP Migration Cockpit Error Resolution Agent."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class LogGroup:
    """A deduplicated error/warning group identified by message class + number."""
    message_class: str
    message_number: str
    message_title: str
    message_type: str  # Error / Warning
    total_count: int
    sample_records: list[dict[str, Any]] = field(default_factory=list)  # up to 5 raw rows


@dataclass
class ParsedLog:
    migration_object: str
    release: str
    unique_groups: list[LogGroup]
    total_rows: int
    retained_errors: int

    @property
    def unique_group_count(self) -> int:
        return len(self.unique_groups)


@dataclass
class RootCauseGroup:
    """One or more LogGroups sharing a single root cause."""
    group_id: str
    category: str  # source_data | value_mapping | target_configuration | missing_dependent_master_data | authorization_technical
    log_groups: list[LogGroup]
    root_cause_summary: str
    extracted_keys: dict[str, str] = field(default_factory=dict)  # e.g. {"plant": "1000", "valuation_class": "3000"}


@dataclass
class NoteResult:
    note_number: str
    title: str
    link: str
    component: str
    release_range: str
    release_fit: Optional[bool]  # True/False/None(unknown)
    source_tool: str
    query_used: str


@dataclass
class HelpPageResult:
    title: str
    url: str
    release_applicability: str
    source_tool: str
    query_used: str


@dataclass
class ODataCheckResult:
    domain: str
    key_filters: dict[str, str]
    result: str  # found | not_found | error
    matched_values: dict[str, Any] = field(default_factory=dict)
    error_message: str = ""


@dataclass
class ConfigCheckResult:
    entity_name: str
    key_filters: dict[str, str]
    result: str  # found | not_found
    matched_values: dict[str, Any] = field(default_factory=dict)
    source: str = "mock_fixture"  # mock_fixture | odata_v4


@dataclass
class EvidenceResult:
    group: RootCauseGroup
    notes: list[NoteResult] = field(default_factory=list)
    help_pages: list[HelpPageResult] = field(default_factory=list)
    odata_checks: list[ODataCheckResult] = field(default_factory=list)
    config_checks: list[ConfigCheckResult] = field(default_factory=list)
    needs_verification: list[str] = field(default_factory=list)
    confidence: str = "Low"  # High | Medium | Low


@dataclass
class ReportSection:
    group_id: str
    message_refs: list[str]  # "MsgClass/MsgNumber"
    short_text: str
    count: int
    category: str
    sample_records: list[dict[str, Any]]
    root_cause: str
    live_evidence: list[str]
    cited_sources: list[str]
    resolution_steps: list[str]
    responsible_role: str  # Migration Consultant | Functional Consultant | Basis
    confidence: str
    needs_verification: list[str]


@dataclass
class ResolutionReport:
    migration_object: str
    release: str
    sections: list[ReportSection]
    most_important_next_action: str
