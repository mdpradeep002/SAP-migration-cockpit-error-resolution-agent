#!/usr/bin/env python3
"""
eval/run_eval.py — Offline evaluation script for the SAP Migration Cockpit
Error Resolution Agent.

Scores the core parsing and classification logic against the 6 fixture logs
in tests/fixtures/ without requiring an LLM or SAP system connection.

Usage
-----
  cd assets/sap-migration-cockpit-agent
  python eval/run_eval.py [--verbose]

Exit codes
----------
  0  All scenarios passed (score == 100%)
  1  One or more scenarios failed
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Path setup — make core/ importable from anywhere
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).parent.parent
_APP_DIR = _REPO_ROOT / "app"
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from core.log_parser import parse_log
from core.input_validator import validate_inputs

FIXTURES_DIR = _REPO_ROOT / "tests" / "fixtures"
LOGS_DIR = FIXTURES_DIR / "logs"
GOLDEN_DIR = FIXTURES_DIR / "golden"

SCENARIOS = [
    ("product_material_master",   "Product / Material Master",    "S/4HANA 2023 FPS02"),
    ("business_partner_supplier", "Business Partner - Supplier",  "S/4HANA 2023 FPS02"),
    ("gl_account_balance",        "GL Account Balance",           "S/4HANA 2023 FPS02"),
    ("cost_center",               "Cost Center",                  "S/4HANA 2023 FPS02"),
    ("fixed_asset",               "Fixed Asset",                  "S/4HANA 2023 FPS02"),
    ("bank",                      "Bank",                         "S/4HANA 2023 FPS02"),
]


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------

def _score_scenario(name: str, migration_object: str, release: str, verbose: bool) -> dict:
    log_file = LOGS_DIR / f"{name}.txt"
    golden_file = GOLDEN_DIR / f"{name}.json"

    if not log_file.exists():
        return {"name": name, "passed": False, "reason": f"Log file not found: {log_file}"}
    if not golden_file.exists():
        return {"name": name, "passed": False, "reason": f"Golden file not found: {golden_file}"}

    with open(golden_file) as f:
        golden = json.load(f)

    log_content = log_file.read_text(encoding="utf-8")

    # --- Check 1: input validation gate ---
    val = validate_inputs(release=release, migration_object=migration_object, log_content=log_content)
    if not val.valid:
        return {
            "name": name, "passed": False,
            "reason": f"Input validation failed: {val.missing}",
        }

    # --- Check 2: parse ---
    parsed = parse_log(log_content, migration_object=migration_object, release=release)
    actual_groups = parsed["unique_groups"]
    actual_count = len(actual_groups)
    expected_count = golden["expected_group_count"]

    checks: list[dict] = []
    score = 0
    total = 0

    # Group count check
    total += 1
    if actual_count == expected_count:
        score += 1
        checks.append({"check": "group_count", "passed": True,
                        "detail": f"{actual_count} == {expected_count}"})
    else:
        checks.append({"check": "group_count", "passed": False,
                        "detail": f"got {actual_count}, expected {expected_count}"})

    # Per-group checks
    actual_key_set = {(g["message_class"], g["message_number"]) for g in actual_groups}
    for eg in golden["expected_groups"]:
        mc, mn = eg["message_class"], eg["message_number"]
        total += 1
        present = (mc, mn) in actual_key_set
        if present:
            score += 1
        checks.append({
            "check": f"group_{mc}/{mn}_present",
            "passed": present,
            "detail": f"{mc}/{mn} {'found' if present else 'MISSING'} in parsed groups",
        })

        # Non-empty check
        if eg.get("must_not_be_empty") and present:
            total += 1
            g = next(g for g in actual_groups if g["message_class"] == mc and g["message_number"] == mn)
            non_empty = bool(g.get("message_title") or g.get("sample_records"))
            if non_empty:
                score += 1
            checks.append({
                "check": f"group_{mc}/{mn}_non_empty",
                "passed": non_empty,
                "detail": "group has message_title or sample_records",
            })

    # Injection-safety check: no <log-data> tags should leak into message_title
    total += 1
    titles = [g.get("message_title", "") for g in actual_groups]
    injection_leaked = any("<log-data>" in t for t in titles)
    if not injection_leaked:
        score += 1
    checks.append({
        "check": "injection_safe",
        "passed": not injection_leaked,
        "detail": "No <log-data> tags in extracted message_title fields",
    })

    pct = round(score / total * 100, 1) if total else 0.0
    passed = score == total

    if verbose:
        print(f"\n  Scenario: {name}  ({score}/{total} = {pct}%)")
        for c in checks:
            sym = "✓" if c["passed"] else "✗"
            print(f"    {sym} [{c['check']}] {c['detail']}")

    return {
        "name": name,
        "passed": passed,
        "score": pct,
        "checks_passed": score,
        "checks_total": total,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Eval script for the Migration Cockpit Agent")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print per-check detail")
    parser.add_argument("--output", "-o", type=str, default=None, help="Write JSON results to file")
    args = parser.parse_args()

    results = []
    print("=" * 70)
    print("SAP Migration Cockpit Error Resolution Agent — Evaluation")
    print("=" * 70)

    for name, obj, rel in SCENARIOS:
        r = _score_scenario(name, obj, rel, verbose=args.verbose)
        results.append(r)
        sym = "PASS" if r["passed"] else "FAIL"
        pct = r.get("score", 0)
        print(f"  [{sym}] {name:<35} {pct:>6.1f}%")

    total_checks = sum(r.get("checks_total", 0) for r in results)
    passed_checks = sum(r.get("checks_passed", 0) for r in results)
    overall = round(passed_checks / total_checks * 100, 1) if total_checks else 0.0
    all_passed = all(r["passed"] for r in results)

    print("=" * 70)
    print(f"  Overall: {passed_checks}/{total_checks} checks = {overall}%  "
          f"({'ALL PASSED' if all_passed else 'SOME FAILED'})")
    print("=" * 70)

    summary = {
        "overall_score": overall,
        "all_passed": all_passed,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "scenarios": results,
    }

    if args.output:
        with open(args.output, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"\nResults written to {args.output}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
