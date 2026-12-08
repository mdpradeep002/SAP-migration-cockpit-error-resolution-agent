"""
End-to-end integration test: log upload → validation → parse → group → evidence → report.
Runs fully offline with mocked MCP and mocked LLM responses.
"""
import sys, os, asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

from input_validator import validate_inputs
from log_parser import parse_log
from check_configuration import check_configuration
from report_generator import generate_report, export_as_text


SAMPLE_LOG = """Type\tMessage Title\tMessage Class\tMessage Number\tMessage Count\tDate and Time
Error\tMaterial M-TEST-001 does not exist in plant 1000\tM3\t305\t3\t2024-01-15 10:00:00
Error\tValuation class 3000 not found for plant 1000\tM3\t801\t1\t2024-01-15 10:01:00
Warning\tStorage location 0001 not assigned to plant 9999\tM7\t022\t2\t2024-01-15 10:02:00
Success\tRecord processed successfully\tM3\t000\t5\t2024-01-15 10:03:00
"""


def test_full_pipeline_offline():
    # Step 1: Validate inputs
    validation = validate_inputs("S/4HANA 2023 FPS02", "Product / Material Master", SAMPLE_LOG)
    assert validation.valid is True

    # Step 2: Parse log
    parsed = parse_log(SAMPLE_LOG, "Product / Material Master", "S/4HANA 2023 FPS02")
    assert parsed["unique_group_count"] == 3
    assert parsed["total_rows"] > 0

    # Step 3: Config check (mock)
    cfg_plant = check_configuration("plant", {"Plant": "1000"})
    assert cfg_plant["result"] == "found"

    cfg_missing = check_configuration("plant", {"Plant": "9999"})
    assert cfg_missing["result"] == "not_found"

    # Step 4: Build evidence results manually (simulating grouper + orchestrator output)
    evidence_results = []
    for group_data in parsed["unique_groups"]:
        mc = group_data["message_class"]
        mn = group_data["message_number"]
        evidence_results.append({
            "group": {
                "group_id": f"{mc}/{mn}",
                "category": "target_configuration",
                "log_groups": [group_data],
                "root_cause_summary": f"Configuration or master data issue: {group_data['message_title']}",
                "extracted_keys": {},
            },
            "notes": [],
            "help_pages": [],
            "odata_checks": [],
            "config_checks": [cfg_plant] if mc == "M3" else [],
            "needs_verification": [],
            "resolution_steps": [],
        })

    # Step 5: Generate report
    report = generate_report(
        evidence_results,
        "Product / Material Master",
        "S/4HANA 2023 FPS02",
        session_tool_responses={}
    )

    assert len(report["sections"]) == 3
    assert report["most_important_next_action"]

    # Step 6: Export
    text = export_as_text(report)
    assert "SAP MIGRATION COCKPIT ERROR RESOLUTION AGENT" in text
    assert "Product / Material Master" in text
    assert "S/4HANA 2023 FPS02" in text
