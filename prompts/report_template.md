# SAP Migration Cockpit Error Resolution Report — Template

> This template describes the expected output structure. The agent populates it
> programmatically via `core.report_generator.export_as_text()` / `export_as_docx()`.
> Use this file to understand the report layout when porting to a new UI.

---

## Header

```
================================================================================
SAP MIGRATION COCKPIT ERROR RESOLUTION AGENT
Migration Object: <migration_object>
S/4HANA Release:  <release>
================================================================================
```

---

## Summary Table

| Message Ref | Short Text | Count | Category | Confidence |
|-------------|------------|------:|----------|------------|
| `<class>/<number>` | `<root_cause_summary[:34]>` | `N` | `Source Data \| Value Mapping \| Target Configuration \| Missing Dependent Master Data \| Authorization / Technical` | `High \| Medium \| Low` |

---

## Detailed Sections (one per error group)

### Group N: `<message_class>/<message_number>`

| Field | Value |
|-------|-------|
| **Category** | `<category>` |
| **Confidence** | `High / Medium / Low` |
| **Responsible Role** | `Migration Consultant / Functional Consultant / Basis` |
| **Root Cause** | `<root_cause_summary>` |

**Sample Affected Records** (up to 5 rows from the log):
```
<sanitised row 1>
<sanitised row 2>
...
```

**Live System Evidence** (OData and config-check results):
```
[OData/product] {'Product': 'TG-11'} → NOT FOUND
[Config/plant] {'Plant': '1000'} → FOUND (mock_fixture: {...})
```

**Cited SAP Sources** (only sources actually retrieved via MCP tools):
```
SAP Note <number> — <title> | <url> | ✓ release applies | [source: SAP_NOTES_MCP, query: ...]
SAP Help: <title> | <url> | <release_applicability> | [source: SAP_DOCS_MCP, query: ...]
```

**Resolution Steps** (numbered; derived from cited sources only — never invented):
1. `<step 1>`
2. `<step 2>`

**⚠ NEEDS VERIFICATION** *(present only when evidence is missing or contradictory)*:
- `<precise statement of what to check>`

---

## Footer

```
================================================================================
MOST IMPORTANT NEXT ACTION
--------------------------------------------------------------------------------
[<Category>] <first resolution step of the highest-priority group>
================================================================================
```

---

## Confidence Rules

| Condition | Confidence |
|-----------|------------|
| SAP Notes retrieved **and** (Help pages or live evidence) | **High** |
| Any one of: Notes, Help pages, live evidence | **Medium** |
| No evidence from any source | **Low** (+ auto-adds "Needs verification") |

## Category → Responsible Role Mapping

| Category | Responsible Role |
|----------|-----------------|
| Source Data | Migration Consultant |
| Value Mapping | Migration Consultant |
| Target Configuration | Functional Consultant |
| Missing Dependent Master Data | Functional Consultant |
| Authorization / Technical | Basis |
