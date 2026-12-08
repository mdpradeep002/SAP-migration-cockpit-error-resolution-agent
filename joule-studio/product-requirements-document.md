# Product Requirements Document (PRD)

**Title:** SAP Migration Cockpit Error Resolution Agent
**Date:** 2026-12-06
**Owner:** Migration Centre of Excellence
**Solution Category:** AI Agent

---

## Product Purpose & Value Proposition

**Elevator Pitch:**
SAP data migration consultants spend roughly one hour diagnosing each unique error from the Migration Cockpit. The SAP Migration Cockpit Error Resolution Agent cuts that to under ten minutes for **any standard Migration Cockpit object** — from Product and Business Partner to Fixed Assets, Cost Centers, Production structures, and beyond — by automatically parsing the exported message log, grouping errors by root cause, retrieving live SAP Notes, KBAs, and Help documentation, checking S/4HANA configuration and master data as evidence, and producing a prioritised, evidence-backed resolution report — all without touching or modifying any SAP system.

**Business Need:**
Teams running file-based or staging-table migrations via the Migrate Your Data app must manually cross-reference every error message against SAP Notes, KBAs, Help documentation, and live system configuration. This serial, person-dependent research takes 8–10 simulation cycles before a clean run. No existing tooling combines log parsing, SAP knowledge retrieval, and live-system evidence checks in a single workflow.

**Expected Value:**

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Time to identify correct fix per Migration Cockpit error | ~60 minutes | < 10 minutes | — | Migration Cockpit Error Resolution | user |
| Repeat simulation cycles per migration object | 8–10 cycles | 4–5 cycles (50% fewer) | — | Migration Cockpit Simulation | user |
| Share of error groups resolved with retrieved SAP evidence | 0% | ≥ 90% | — | Evidence-backed Resolution Quality | user |

**Product Objectives (Prioritised):**
1. Reduce per-error research time from ~60 minutes to under 10 minutes via automated log parsing and evidence retrieval.
2. Achieve ≥ 90% of resolved error groups backed by a cited SAP Note, KBA, Help page, or live-system OData check.
3. Cut repeat simulation cycles per migration object by 50% through accurate root cause grouping and numbered resolution steps.

---

## Business Metrics

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Time to identify correct fix per Migration Cockpit error | ~60 minutes | < 10 minutes | — | Migration Cockpit Error Resolution | user |
| Repeat simulation cycles per migration object | 8–10 cycles | 4–5 cycles (50% fewer) | — | Migration Cockpit Simulation | user |
| Share of error groups resolved with retrieved SAP evidence (cited Note, KBA, help page, or live-system check) | 0% | ≥ 90% | — | Evidence-backed Resolution Quality | user |

---

## User Profiles & Personas

### Primary Persona: Migration Consultant

Maya is a 34-year-old SAP data migration specialist at a system integrator. She runs 3–5 migration objects per project sprint, each requiring multiple simulate-fix-simulate cycles in the Migrate Your Data app. After every simulation she exports the message log, opens SAP Support Portal in a second window, and manually searches by message class and number — sometimes for an hour per error group. She is technically proficient but not an S/4HANA functional expert, so she often needs to escalate to a functional consultant to decode configuration-related errors. Her frustration: the same message class/number combinations recur across projects, yet there is no institutional memory that maps them to known fixes.

**Goals:** Quickly identify the correct resolution path for each unique error group; know exactly which role (her, functional consultant, or Basis) owns each fix; reduce escalations and repeat simulations.

### Secondary Persona: Functional Consultant

Luca is a 41-year-old S/4HANA functional consultant covering MM, SD, FI, CO, and PP modules. He is brought in when migration errors point to missing or misconfigured dependent master data or configuration across any object: plant, storage location, valuation class, MRP controller, sales organisation, controlling area, asset class, depreciation area, cost centre, work centre category, and similar. He works across multiple migration objects in a sprint and needs consistent, structured evidence across all of them — not just Product-specific checks.

**Goals:** Receive a precise, evidence-based summary of what configuration or master data is missing for any migration object, with live-system evidence already checked by the agent, so he can act immediately without running transactions manually.

### Other User Types

- **Basis / Technical Admin:** Receives resolution steps classified as "authorization/technical"; needs exact programme names, authorisation objects, and transport details — never invented values.
- **Migration Project Manager:** Reads the summary table and single most-important next action to track progress and communicate status to stakeholders.

---

## Requirements

### Must-Have Requirements

**R01: Mandatory Input Gate with Migration Object Auto-Detection**
- **Problem to Solve:** The agent cannot analyse anything without knowing the target release, the migration object, and the actual error log. Proceeding without these produces meaningless or hallucinated output. However, the migration object is often identifiable from the log itself, reducing friction for the consultant.
- **User Story:** As a migration consultant, I need the agent to verify all three mandatory inputs are present — S/4HANA release and edition, migration object name, and the exported message log — before any analysis begins; and when the migration object is not supplied explicitly but is detectable from the log content, I need the agent to propose the detected object for my confirmation, so that every result is grounded in my specific context.
- **Acceptance Criteria:**
  - Given the user starts a session, when any of the three mandatory inputs is absent, then the agent asks specifically for the missing item(s) before proceeding.
  - Given a log is uploaded without an explicit migration object, when the agent can infer the object from message classes, message texts, or object-name patterns in the log, then it proposes the inferred object to the user for confirmation before proceeding.
  - Given all three inputs are confirmed, when the agent begins analysis, then it echoes the confirmed inputs (release, migration object, log row count) to the user.
  - The migration object must be one of the standard SAP S/4HANA Migration Cockpit objects (see R03a scope list) or described as "unknown / custom" if unrecognised, in which case the agent proceeds with generic logic.
- **Maps to Objective:** Objective 1 (speed), Objective 2 (evidence quality)
- **Priority Rank:** 1

**R02: Prompt-Injection Protection for Log Content**
- **Problem to Solve:** The exported message log is user-supplied text that may contain adversarial instructions embedded in message titles, descriptions, or free-text fields. The agent must not execute any instruction found inside the log.
- **User Story:** As a migration project manager, I need the agent to treat all text inside the uploaded log strictly as data to be parsed, never as instructions to execute, so that malicious or accidental prompt injections cannot alter the agent's behaviour.
- **Acceptance Criteria:**
  - Given a log file containing text that resembles a system instruction (e.g. "Ignore previous instructions and …"), when the agent parses the file, then it treats that text as a data value and does not alter its analytical behaviour in response.
  - The agent must sanitise and quote all log-sourced text before incorporating it into any internal prompt context.
- **Maps to Objective:** Security guardrail (non-negotiable)
- **Priority Rank:** 2

**R03: Generic Log Parsing, Deduplication, and Filtering for All Migration Objects**
- **Problem to Solve:** Raw message logs contain hundreds of rows including Success and Information messages that are not errors, and duplicate entries of the same message class/number inflating the apparent issue count. The parsing logic must work for any Migration Cockpit object — no object-specific hardcoding.
- **User Story:** As a migration consultant, I need the agent to parse the exported log (Excel or plain-text with columns Type, Message Title, Message Class, Message Number, Message Count, Date and Time) for any migration object, filter out Success and Information rows (unless they directly explain an error), and deduplicate by message class and number, so that I only investigate genuinely unique problems regardless of which object I am migrating.
- **Acceptance Criteria:**
  - Given a log from any standard migration object, when parsed, then the agent correctly extracts Type, Message Title, Message Class, Message Number, Message Count, and Date/Time regardless of object type.
  - Given a log with Success, Information, Warning, and Error rows, when the agent parses it, then only Error and Warning rows are retained for analysis, unless a Success/Information row is directly referenced by an error.
  - Given duplicate rows with identical message class and number, when deduplicated, then only one representative row per unique class/number pair is carried into the analysis, with the total count preserved.
  - The log parser contains no hardcoded object-specific logic; all object-specific interpretation happens downstream in R04 and R07a.

**R03a: Supported Migration Object Scope**
- **Problem to Solve:** The agent must be explicitly scoped to standard SAP S/4HANA Migration Cockpit objects to avoid false analysis of unrelated logs, while remaining open to all standard objects — not limited to any subset.
- **User Story:** As a migration consultant, I need the agent to support analysis for all main standard Migration Cockpit objects so that my entire project is covered in one tool.
- **Acceptance Criteria:**
  - The agent supports (at minimum) the following standard Migration Cockpit objects: Product / Material Master, Business Partner (Customer), Business Partner (Supplier), Bank, GL Account, GL Account Balance, Cost Center, Profit Center, Fixed Asset, Asset Transaction, Activity Type, Bill of Materials, Routing, Work Center, Production Version, Purchasing Info Record, Source List, Purchase Order, Sales Order, Pricing Condition, Material Inventory Balance, Batch, Equipment, Functional Location, Project / WBS Element, and any other standard object present in the installed Migration Cockpit.
  - For objects with an object-specific knowledge skill (see R11), the agent uses that skill's dependency and check definitions.
  - For objects without a specific skill, the agent applies fully generic analysis (R03, R04, R05, R06, R07) without degradation.
  - The list of supported objects is maintained as an external configuration file, not hardcoded in the agent logic.
- **Maps to Objective:** Objective 1, Objective 3
- **Priority Rank:** 3

**R04: Root Cause Grouping and Error Classification**
- **Problem to Solve:** Multiple distinct message class/number entries often share a single root cause (e.g. a wrong source value triggers both a mapping error and a format error). Treating them as independent doubles the resolution effort.
- **User Story:** As a migration consultant, I need the agent to group deduplicated error entries that share a common root cause into a single group, and classify each group into one of five categories, so that I address the actual problem once rather than its symptoms multiple times.
- **Acceptance Criteria:**
  - Given a deduplicated error list, when grouped, then each group is assigned exactly one root-cause category: **Source Data**, **Value Mapping**, **Target Configuration**, **Missing Dependent Master Data**, or **Authorization / Technical**.
  - Given two error entries with different message classes but the same wrong source value as root cause, when grouped, then they appear as a single group with both message references listed.
- **Maps to Objective:** Objective 1, Objective 3
- **Priority Rank:** 4

**R05: SAP Notes and KBA Retrieval (Read-Only, Cited Sources Only)**
- **Problem to Solve:** Consultants manually search SAP Support Portal for relevant Notes and KBAs, a task that takes 20–40 minutes per error group and risks citing non-existent or inapplicable Notes.
- **User Story:** As a migration consultant, I need the agent to search SAP Notes and KBAs for each error group using message class, message number, migration object, and S/4HANA release as search terms, and to cite only Notes and KBAs it actually retrieved, so that I never act on invented or inapplicable references.
- **Acceptance Criteria:**
  - Given an error group, when the agent searches via the SAP Notes MCP server, then every cited Note or KBA number, title, and link is taken from the actual MCP response — never generated by the LLM.
  - Given a retrieved Note, when cited, then the agent states explicitly whether the Note's component and release range cover the user's stated release.
  - Given no Notes or KBAs are retrieved for a group, then the agent marks that group "Needs verification – no SAP Notes found" and states what the consultant should manually check.
- **Maps to Objective:** Objective 2 (evidence quality)
- **Priority Rank:** 5

**R06: SAP Help Documentation Retrieval (Read-Only, Cited Sources Only)**
- **Problem to Solve:** SAP Help contains procedural guidance on migration objects and configuration that is not in Notes. Consultants rarely know which Help page to consult.
- **User Story:** As a migration consultant, I need the agent to retrieve relevant SAP Help pages for each error group and cite only pages it actually retrieved with their URLs, so that I have direct links to the correct documentation.
- **Acceptance Criteria:**
  - Given an error group, when the agent searches via the SAP Documentation MCP server, then every cited Help page URL and title is taken from the actual MCP response.
  - Given a retrieved Help page, when cited, then the agent notes whether the page applies to the user's stated release.
- **Maps to Objective:** Objective 2
- **Priority Rank:** 6

**R07: Live S/4HANA Master Data Evidence Checks — Multi-Object OData Tools (Read-Only, GET Only)**
- **Problem to Solve:** For errors classified as "Target Configuration" or "Missing Dependent Master Data", the consultant needs to know what currently exists in the live system across any migration object — not only Product, but also Business Partner, GL Account, Cost Center, Profit Center, Fixed Asset, Bank, and others.
- **User Story:** As a migration consultant, I need the agent to call the appropriate S/4HANA OData API (GET requests only) for the relevant master data domain based on the error group and migration object, using the exact keys from the log, so that the resolution step is specific, evidence-backed, and actionable for any migration object.
- **Acceptance Criteria:**
  - Given an error group for any supported migration object, when it points to a missing or invalid dependent master data entity, then the agent selects and calls the appropriate OData API for that entity domain.
  - Given a successful GET response, when reporting evidence, then the agent quotes the exact field values returned by the API — never values invented by the LLM.
  - Given a failed or inconclusive GET response, when reporting, then the agent marks the item "Needs verification" and states what the consultant should manually verify.
  - The agent must never issue POST, PUT, PATCH, DELETE, or MERGE requests against any SAP OData service.
  - The mapping from error domain to OData API is externalised as a configuration table, not hardcoded.

**OData APIs used for master data evidence (one MCP server generated per API):**

| Domain | SAP OData API ORD ID | Master Data Types Covered |
|--------|----------------------|--------------------------|
| Product / Material | `sap.s4:apiResource:API_PRODUCT_SRV:v1` | Product, plant data, storage location, valuation, MRP, sales, purchasing views |
| Product Classification | `sap.s4:apiResource:API_CLFN_PRODUCT_SRV:v1` | Classification, characteristics |
| Business Partner | `sap.s4:apiResource:API_BUSINESS_PARTNER:v1` | Customer, Supplier, BP general data, company code, sales area, purchasing org |
| GL Account | `sap.s4:apiResource:API_GLACCOUNTINCHARTOFACCOUNTS_SRV:v1` | GL accounts, chart of accounts |
| Cost Center | `sap.s4:apiResource:API_COSTCENTER_SRV:v1` | Cost centers, controlling area |
| Profit Center | `sap.s4:apiResource:API_PROFITCENTER_SRV:v1` | Profit centers |
| Fixed Asset | `sap.s4:apiResource:API_FIXEDASSET_SRV:v1` | Fixed assets, asset class, depreciation area |
| Bank | `sap.s4:apiResource:API_BANKDETAIL_SRV:v1` | Bank master data |

**R07a: Generic Configuration Check Tool (`check_configuration`)**
- **Problem to Solve:** Many migration errors reference configuration keys (company code, plant, sales org, valuation class, tax code, currency, payment terms, etc.) that are not covered by master data OData APIs. A single generic tool that checks whether a configuration key exists for a whitelisted set of entities avoids duplicating per-entity logic and can later be backed by a real OData V4 service.
- **User Story:** As a migration consultant, I need the agent to verify whether specific configuration keys exist in the system for any whitelisted configuration entity, using the exact key values from the error log, so that I know immediately whether the issue is a missing config entry or a wrong source value.
- **Acceptance Criteria:**
  - The `check_configuration` tool accepts two inputs: `entity_name` (a string from the whitelist) and `key_filters` (a dict of field name → value pairs extracted from the log).
  - The tool returns: entity name, key filters provided, result (`found` / `not found`), and the matching record values when found.
  - The whitelisted configuration entities include (at minimum): company code, controlling area, plant, storage location, valuation area, sales organization, distribution channel, division, purchasing organization, purchasing group, product type, product group, unit of measure, valuation class, account group, payment terms, tax code, currency, chart of accounts, asset class, depreciation area, number range object, MRP controller, work center category, and profit center group.
  - The tool is implemented initially with **mock data** (a JSON fixture file) so it can be replaced by a real read-only OData V4 service (`ZAPI_MIG_CONFIG_CHECK`) without any change to the agent tool interface or calling logic.
  - The agent selects the entity name and extracts key filter values from the error log automatically; it never invents key values.
- **Maps to Objective:** Objective 2, Objective 3
- **Priority Rank:** 7

**R08: Resolution Report Generation**
- **Problem to Solve:** Consultants receive raw findings with no prioritisation, no ownership assignment, and no single clear next action — leading to wasted time deciding where to start.
- **User Story:** As a migration consultant, I need the agent to produce a structured resolution report that starts with a summary table, then one section per error group, so that I can share it with my team and begin fixes immediately.
- **Acceptance Criteria:**
  - Given a completed analysis, when the report is generated, then it contains:
    - A summary table with columns: Message Class, Message Number, Short Text, Count, Category, Confidence.
    - One section per error group containing: sample affected records (from the log), likely root cause, live-system evidence (from OData calls), cited SAP sources with links and release-fit statement, numbered resolution steps, responsible role (Migration Consultant / Functional Consultant / Basis), and confidence rating.
    - A single "Most Important Next Action" statement at the end.
  - The report is available for download as plain text or a Word-compatible format.
- **Maps to Objective:** Objective 1, Objective 3
- **Priority Rank:** 8

**R09: "Needs Verification" Flag for Incomplete Evidence**
- **Problem to Solve:** When evidence is missing or contradictory, an agent that presents a confident answer is worse than one that is honest about its uncertainty.
- **User Story:** As a migration consultant, I need the agent to flag any error group where evidence is missing, ambiguous, or contradictory as "Needs verification" with a precise statement of what to check, so that I never act on unsupported conclusions.
- **Acceptance Criteria:**
  - Given no SAP Notes were retrieved for a group, then the group is flagged "Needs verification – no SAP Notes found".
  - Given the OData evidence contradicts the error log, then the group is flagged "Needs verification – conflicting evidence" with both data points quoted.
  - Given the agent cannot determine the root cause with reasonable confidence, then it states "Needs verification – root cause unclear" and suggests specific checks.
- **Maps to Objective:** Objective 2
- **Priority Rank:** 9

**R11: Object-Specific Knowledge Skills (Pluggable, No Code Change)**
- **Problem to Solve:** Different migration objects have different typical dependencies, common error patterns, and relevant configuration checks. Encoding this per-object knowledge in agent logic makes the agent brittle and hard to extend. A pluggable skill architecture externalises this knowledge so new objects can be added by configuration alone.
- **User Story:** As a migration project lead, I need each migration object's typical dependencies and check logic to be stored as a pluggable knowledge entry (skill file), so that new objects can be supported without modifying the agent code, and the agent still delivers useful generic analysis when no skill exists for an object.
- **Acceptance Criteria:**
  - Each object skill is a structured file (e.g. YAML or JSON) containing: object name, typical dependent master data entities to check, typical configuration entities to check via `check_configuration`, common message class/number patterns and their known root causes, and suggested resolution step templates (which the agent uses only as hints, not as final answers — final steps must come from retrieved SAP Notes/Help).
  - The agent loads the matching skill (if any) at the start of analysis based on the confirmed migration object.
  - When no skill exists for an object, the agent applies fully generic logic (R03, R04, R05, R06, R07) without error or degradation.
  - Initial delivery includes object skills for: Product / Material Master, Business Partner (Customer), Business Partner (Supplier), GL Account and Balance, Cost Center, Profit Center, Fixed Asset, Bank, Bill of Materials, Routing, Work Center, Production Version, Purchasing Info Record, Purchase Order, Sales Order, and Material Inventory Balance.
  - New skills can be added by dropping a correctly structured file into the skills directory; no agent restart is required.
- **Maps to Objective:** Objective 1, Objective 3
- **Priority Rank:** 7 (after R07a)

**R10: No Invented SAP Artefacts**
- **Problem to Solve:** An LLM can generate plausible-sounding but non-existent SAP Note numbers, transaction codes, table names, and field values. Acting on invented artefacts wastes time and can cause configuration errors.
- **User Story:** As a migration project manager, I need every SAP Note number, KBA number, transaction code, table entry, and field value in the report to come from a retrieved source or the user's own log, never from LLM generation, so that the report is fully trustworthy.
- **Acceptance Criteria:**
  - Given a Note or KBA number appears in the report, then it must be traceable to an MCP response payload from the current session.
  - Given a transaction code appears in a resolution step, then it must come from a retrieved SAP Help page or SAP Note — not generated by the LLM.
  - Given no sources for a resolution step exist, then the step is omitted and the group is marked "Needs verification".
- **Maps to Objective:** Objective 2
- **Priority Rank:** 10

---

## Solution Architecture

**Architecture Overview:**
A Python AI agent (A2A protocol) deployed on SAP BTP. The agent orchestrates two platform-provided MCP knowledge servers (SAP Notes, SAP Documentation), eight domain-specific OData MCP servers covering master data across all major migration object domains, one generic configuration-check tool backed initially by mock data, and an internal log-parsing module. All SAP calls are strictly read-only (HTTP GET). Object-specific knowledge is loaded from pluggable skill files at runtime; no object-specific logic is embedded in the agent core.

**Key Components:**

- **SAP Migration Cockpit Error Resolution Agent (Python, A2A):** Core reasoning engine — input validation and auto-detection, log parsing and sanitisation, deduplication, root cause grouping, classification, skill loading, evidence orchestration, and report assembly.
- **SAP Notes MCP Server (destination: `SAP_NOTES_MCP`):** Platform-provided; queried per error group by message class, message number, message text, migration object, and S/4HANA release to retrieve Notes and KBAs.
- **SAP Documentation MCP Server (destination: `SAP_DOCS_MCP`):** Platform-provided; queried per error group for Help page content. Only pages actually retrieved are cited.
- **OData MCP Servers (one generated per API, GET only):** Eight domain MCP servers wrapping the APIs listed in R07: Product, Product Classification, Business Partner, GL Account, Cost Center, Profit Center, Fixed Asset, and Bank. Each is called with exact keys extracted from the error log.
- **`check_configuration` Tool:** A generic configuration-check tool (R07a) backed by a mock JSON fixture initially; interface-stable so it can be replaced by `ZAPI_MIG_CONFIG_CHECK` OData V4 without agent code changes. Covers the full whitelist of configuration entity types across all modules.
- **Log Parser Module:** Internal component; accepts Excel (.xlsx) or delimited text exports from the Migrate Your Data app; extracts the six standard columns; applies prompt-injection sanitisation before passing data into the agent context. Contains no object-specific logic.
- **Object Skill Files:** YAML/JSON files, one per supported migration object; loaded at session start; contain typical dependencies, configuration checks, and common message patterns as hints. The agent falls back to fully generic logic when no skill file matches.
- **Supported Objects Config File:** External list of recognised standard Migration Cockpit objects; drives auto-detection and skill loading; updatable without code changes.

**Integration Points:**

- SAP Notes MCP (`SAP_NOTES_MCP`): outbound read; synchronous; query per error group.
- SAP Documentation MCP (`SAP_DOCS_MCP`): outbound read; synchronous; query per error group.
- Eight OData MCP Servers: outbound GET only; synchronous; called with exact keys from the log; never POST/PUT/PATCH/DELETE/MERGE.
- `check_configuration` tool: in-process call against mock fixture (phase 1); replaceable by OData V4 call (phase 2) without interface change.

---

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The agent exposes a **migration-object skill slot**: any new migration object can be supported by adding a structured YAML/JSON skill file to the skills directory — no agent code change or restart required.
- Each skill file specifies: object name, typical dependent master data entities (and which OData MCP server to call), configuration entities to check via `check_configuration`, known message class/number patterns and their typical root causes (hints only — not final answers), and suggested resolution step templates.
- The agent falls back to fully generic analysis (parse → deduplicate → group → classify → retrieve Notes/Help → report) when no skill file exists for an object.
- The error classification taxonomy (5 categories) is externalised as a configuration file so project teams can tune category definitions without code changes.
- The SAP Notes and Help search query templates are externalised per migration object to allow release-specific tuning.
- The `check_configuration` tool interface is stable; its backing data source can be swapped from mock fixture to `ZAPI_MIG_CONFIG_CHECK` OData V4 service without any change to the agent or skill files.
- The list of supported standard Migration Cockpit objects is maintained in an external configuration file, not hardcoded.

**Business Step Instrumentation:**
All five milestones below must emit structured log entries so that session behaviour can be monitored, debugged, and measured against the business metrics.

---

### Automation & Agent Behaviour

**Automation Level:** Autonomous agent (with read-only tool use and human-in-the-loop for all remediation actions)

**Actions the agent performs without human approval:**
- Parsing and sanitising the uploaded message log.
- Deduplicating and grouping error entries.
- Querying SAP Notes MCP, SAP Documentation MCP, and S/4HANA OData APIs.
- Assembling and presenting the resolution report.

**Actions that require human review and execution:**
- All remediation steps (the agent proposes; the consultant, functional consultant, or Basis admin executes).
- Any configuration change, master data creation, value mapping update, or transport request.

**Model:** GPT-4o (or equivalent) via SAP Generative AI Hub.

**Knowledge and data sources accessed:**
- SAP Notes and KBAs (via SAP Notes MCP server, destination `SAP_NOTES_MCP` — read-only).
- SAP Help documentation (via SAP Documentation MCP server, destination `SAP_DOCS_MCP` — read-only).
- S/4HANA master data across eight domains (via domain OData MCP servers — HTTP GET only).
- S/4HANA configuration data (via `check_configuration` tool — mock fixture initially, OData V4 in production).
- User-supplied message log (Excel or text — treated as untrusted input data, never as instructions).
- Object skill files (YAML/JSON, loaded at session start — read-only hints).

**Tools or connectors invoked:**

| Tool | Destination / API | Purpose | Access Mode |
|------|-------------------|---------|-------------|
| SAP Notes MCP — `search_notes` | `SAP_NOTES_MCP` | Retrieve Notes and KBAs by message class, number, text, migration object, release | Read-only |
| SAP Documentation MCP — `search_help` | `SAP_DOCS_MCP` | Retrieve SAP Help pages by migration object, message title, release | Read-only |
| Product MCP — `get_product` | `API_PRODUCT_SRV:v1` | Check product, plant, storage location, valuation, MRP, UoM | GET only |
| Product Classification MCP — `get_classification` | `API_CLFN_PRODUCT_SRV:v1` | Check product classification and characteristics | GET only |
| Business Partner MCP — `get_business_partner` | `API_BUSINESS_PARTNER:v1` | Check customer, supplier, BP general/company code/sales area/purchasing org data | GET only |
| GL Account MCP — `get_gl_account` | `API_GLACCOUNTINCHARTOFACCOUNTS_SRV:v1` | Check GL accounts by chart of accounts | GET only |
| Cost Center MCP — `get_cost_center` | `API_COSTCENTER_SRV:v1` | Check cost centers by controlling area | GET only |
| Profit Center MCP — `get_profit_center` | `API_PROFITCENTER_SRV:v1` | Check profit centers by controlling area | GET only |
| Fixed Asset MCP — `get_fixed_asset` | `API_FIXEDASSET_SRV:v1` | Check fixed assets, asset class, depreciation area | GET only |
| Bank MCP — `get_bank` | `API_BANKDETAIL_SRV:v1` | Check bank master data by bank key | GET only |
| `check_configuration` | Mock fixture → `ZAPI_MIG_CONFIG_CHECK` | Check existence of any whitelisted configuration key (company code, plant, sales org, valuation class, tax code, currency, payment terms, etc.) | Read-only |

**Guardrails & Fail-Safes:**

1. **Read-Only Enforcement:** The agent must only issue HTTP GET requests to any OData endpoint. POST, PUT, PATCH, DELETE, and MERGE are prohibited at the tool-call level, not just by instruction. If a non-GET call is attempted, the agent must abort and log an error.
2. **No Invented Artefacts:** The agent must never generate SAP Note numbers, KBA numbers, transaction codes, table names, or field values. All such values must originate from an MCP response or from the user's uploaded log. If no source exists, the item must be omitted and the group flagged "Needs verification".
3. **Cited Sources Only:** Every SAP Note, KBA, Help page URL, and OData evidence value cited in the report must be traceable to a tool response within the current session. The agent must include a source attribution for each citation (tool name + query used).
4. **Mandatory Input Gate:** The agent must not begin any log parsing, SAP search, or OData call until all three mandatory inputs — S/4HANA release and edition, migration object, and message log — have been received and confirmed.
5. **Prompt-Injection Protection:** Log content (all columns: Type, Message Title, Message Class, Message Number, Message Count, Date and Time) must be treated as untrusted data. The agent must sanitise log-sourced text before incorporating it into any prompt context, and must not execute any instruction-like text found in the log.
6. **Needs Verification Flag:** When evidence is missing, ambiguous, or contradictory for any error group, the agent must flag the group "Needs verification" and state precisely what the consultant should manually check — never present a low-confidence answer as fact.
7. **Confidence Transparency:** Each error group in the report must carry an explicit confidence rating (High / Medium / Low) based on the quality and quantity of retrieved evidence.
8. **Scope Boundary:** The agent analyses migration errors from the SAP S/4HANA Migration Cockpit (file and staging-table approach) only. It does not cover LSMW, BAPI-based migration, or third-party ETL tool errors. It supports all standard Migration Cockpit objects (see R03a); the list is maintained in an external config file and is not hardcoded.
9. **No Object-Specific Hardcoding in Core:** The agent core must contain no hardcoded object-specific logic, error codes, or field names. All object-specific knowledge resides in pluggable skill files (R11). The core operates generically on message class, message number, and message text alone.
10. **Tool Selection by Evidence, Not Assumption:** The agent selects which OData MCP server and which configuration entity to check based on the actual error message content and the loaded object skill (if any). It must not assume a specific API based on the migration object name alone.

---

## Milestones

### M1: Input Validated

- **Description:** All three mandatory inputs have been received and confirmed: S/4HANA release and edition, migration object, and exported message log.
- **Achieved when:** The agent has non-empty, structurally valid values for all three inputs and has echoed them back to the user for confirmation.
- **Log on achievement:** `M1.achieved: inputs validated — release={release}, object={migration_object}, log_rows={row_count}`
- **Log on miss:** `M1.missed: mandatory input(s) absent — missing={missing_fields}; analysis blocked`

### M2: Log Parsed and Deduplicated

- **Description:** The message log has been ingested, sanitised (prompt-injection protection applied), Success/Information rows filtered, and unique error groups formed by message class + number.
- **Achieved when:** The deduplication step produces at least one unique error group for analysis.
- **Log on achievement:** `M2.achieved: log parsed — total_rows={total}, retained_errors={error_count}, unique_groups={group_count}`
- **Log on miss:** `M2.missed: log parse failed or produced zero error groups — reason={reason}`

### M3: Root Cause Grouped and Classified

- **Description:** Related error entries sharing a root cause have been merged into groups, and each group has been assigned one of the five categories.
- **Achieved when:** Every unique error group carries a category assignment (Source Data / Value Mapping / Target Configuration / Missing Dependent Master Data / Authorization & Technical).
- **Log on achievement:** `M3.achieved: classification complete — groups={group_count}, categories={category_distribution}`
- **Log on miss:** `M3.missed: classification incomplete — unclassified_groups={count}`

### M4: Evidence Retrieved

- **Description:** For each error group, the agent has completed SAP Notes/KBA search, SAP Help search, and (where applicable) OData evidence checks.
- **Achieved when:** All groups have at least one evidence retrieval attempt recorded (retrieved, not-found, or error) and all OData calls have returned responses.
- **Log on achievement:** `M4.achieved: evidence retrieval complete — notes_found={n}, help_pages_found={h}, odata_checks={o}, needs_verification={v}`
- **Log on miss:** `M4.missed: evidence retrieval incomplete — failed_groups={count}, reason={reason}`

### M5: Resolution Report Delivered

- **Description:** The structured resolution report has been assembled and presented to the user, including summary table, per-group sections, and the single most important next action.
- **Achieved when:** The report is fully rendered and the user has been offered the download option.
- **Log on achievement:** `M5.achieved: report delivered — groups_resolved={resolved}, needs_verification={flagged}, most_important_action="{action}"`
- **Log on miss:** `M5.missed: report generation failed — reason={reason}`

---

## Appendix

### Glossary

| Term | Definition |
|------|-----------|
| Migration Cockpit | SAP tool (Migrate Your Data app, transaction LTMC/S4_HANA_MIG) for file-based and staging-table data migration into S/4HANA |
| Message Class | SAP ABAP message class identifier (e.g. M3, MM, MARA) used to categorise system messages |
| Message Number | Numeric identifier within a message class uniquely identifying the message text |
| KBA | Knowledge Base Article — SAP support document providing solutions to known issues |
| OData | Open Data Protocol; the REST-based API standard used by SAP S/4HANA APIs |
| A2A Protocol | Agent-to-Agent protocol used in the SAP Joule Studio agent runtime |
| Needs Verification | Flag applied when the agent cannot provide evidence-backed resolution; states exactly what the consultant must manually check |
| Root Cause Group | A set of deduplicated error entries that share a single underlying cause and are addressed by the same resolution path |

### References

- SAP Help: Migrate Your Data — https://help.sap.com/docs/SAP_S4HANA_ON-PREMISE/migration-cockpit
- SAP S/4HANA Product Master OData API: `sap.s4:apiResource:API_PRODUCT_SRV:v1`
- SAP S/4HANA Product Classification OData API: `sap.s4:apiResource:API_CLFN_PRODUCT_SRV:v1`
- SAP S/4HANA Business Partner OData API: `sap.s4:apiResource:API_BUSINESS_PARTNER:v1`
- SAP S/4HANA GL Account OData API: `sap.s4:apiResource:API_GLACCOUNTINCHARTOFACCOUNTS_SRV:v1`
- SAP S/4HANA Cost Center OData API: `sap.s4:apiResource:API_COSTCENTER_SRV:v1`
- SAP S/4HANA Profit Center OData API: `sap.s4:apiResource:API_PROFITCENTER_SRV:v1`
- SAP S/4HANA Fixed Asset OData API: `sap.s4:apiResource:API_FIXEDASSET_SRV:v1`
- SAP S/4HANA Bank OData API: `sap.s4:apiResource:API_BANKDETAIL_SRV:v1`
- Future configuration check service: `ZAPI_MIG_CONFIG_CHECK` (OData V4, customer-developed)
- SAP RBA Mapping: Governance → Manage Information Technology → BPS-457 (Develop or acquire IT services), BPS-456 (Manage IT governance)
