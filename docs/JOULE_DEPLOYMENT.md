# SAP Migration Cockpit Error Resolution Agent

A read-only AI agent that helps SAP data migration consultants diagnose errors from the SAP S/4HANA Migration Cockpit (Migrate Your Data app) for **any standard migration object** — from Product and Business Partner to Fixed Assets, Cost Centers, Routings, and beyond.

## What It Does

1. Accepts three mandatory inputs: S/4HANA release and edition, migration object name, exported message log (Excel or text)
2. Parses and deduplicates the log by message class + number
3. Groups errors by shared root cause and classifies each group (Source Data / Value Mapping / Target Configuration / Missing Dependent Master Data / Authorization & Technical)
4. Retrieves SAP Notes and KBAs via `SAP_NOTES_MCP` and SAP Help pages via `SAP_DOCS_MCP`
5. Checks live S/4HANA master data and configuration via 8 OData APIs (GET only)
6. Produces a prioritised, evidence-backed resolution report (text or Word download)

**Strictly read-only** — the agent never creates, updates, or deletes any data or configuration in SAP.

---

## Running Locally

### Prerequisites

- Python 3.11+
- Access to an SAP AI Core instance with `sap/anthropic--claude-4.5-sonnet` deployed
- (Optional) Access to an S/4HANA system at `YOUR_S4HANA_HOST.s4hana.cloud.sap` or similar

### Quick Start

```bash
# 1. Clone / unzip the solution
cd migration-cockpit-error-resolution-agent

# 2. Create a virtual environment
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env — fill in AICORE_* credentials and S4HANA_BASE_URL at minimum

# 5. Run with mock MCP data (no live SAP calls)
IBD_TESTING=1 python -m app.main

# 6. Run with live SAP connections
IBD_TESTING=0 python -m app.main
```

The agent starts on `http://localhost:5000`.  
Check `GET http://localhost:5000/.well-known/agent.json` for the A2A agent card.

---

## Configuration Files

### `.env` (copy from `.env.example`)

| Variable | Purpose |
|---|---|
| `AICORE_AUTH_URL` | SAP AI Core OAuth token endpoint |
| `AICORE_CLIENT_ID` / `AICORE_CLIENT_SECRET` | AI Core service credentials |
| `AICORE_BASE_URL` | AI Core inference base URL |
| `LLM_MODEL` | Model to use (default: `sap/anthropic--claude-4.5-sonnet`) |
| `S4HANA_BASE_URL` | S/4HANA system base URL (e.g. `https://YOUR_S4HANA_HOST.s4hana.cloud.sap`) |
| `S4HANA_API_KEY` | API key or Base64 Basic auth token for S/4HANA |
| `SAP_NOTES_MCP_URL` | SAP Notes MCP server URL (leave empty to skip) |
| `SAP_NOTES_MCP_TOKEN` | Bearer token for SAP Notes MCP |
| `SAP_DOCS_MCP_URL` | SAP Help documentation MCP server URL (leave empty to skip) |
| `SAP_DOCS_MCP_TOKEN` | Bearer token for SAP Help MCP |
| `IBD_TESTING` | Set to `1` to use mock MCP data (offline testing) |
| `ZAPI_MIG_CONFIG_CHECK_URL` | (Future) OData V4 config check service URL |

### `mcp_servers.json`

Configures the two external MCP servers (`SAP_NOTES_MCP`, `SAP_DOCS_MCP`) and the S/4HANA OData base URL for local runs. Set `enabled: true` and provide `url` + `auth` for each server you want active.

**Graceful degradation:** If a server is disabled, its URL is empty, or it is unreachable at runtime, the agent skips that evidence source and marks the affected error groups **"Needs verification"** — it never crashes or returns fabricated data.

---

## 8 OData API Connections

All connections are **GET only**. Configure the base URL via `S4HANA_BASE_URL` in `.env`.

| # | API ORD ID | Purpose | Migration Objects |
|---|---|---|---|
| 1 | `API_PRODUCT_SRV:v1` | Product master data | Product/Material Master, Inventory Balance, Batch, BOM, Purch. Info Record, Source List |
| 2 | `API_CLFN_PRODUCT_SRV:v1` | Product classification | Product/Material Master, Batch |
| 3 | `API_BUSINESS_PARTNER:v1` | Business partner | BP Customer, BP Supplier, Sales Order, Purchase Order, Pricing Condition |
| 4 | `API_GLACCOUNTINCHARTOFACCOUNTS_SRV:v1` | GL accounts | GL Account, GL Balance, Fixed Asset, Cost Center, Inventory Balance |
| 5 | `API_COSTCENTER_SRV:v1` | Cost centers | Cost Center, Activity Type, Work Center, Routing, Production Version, Equipment, Functional Location |
| 6 | `API_PROFITCENTER_SRV:v1` | Profit centers | Profit Center, Product/Material Master, Sales Order, GL Balance, Project/WBS |
| 7 | `CE_FIXEDASSET_0001:v1` | Fixed asset master data | Fixed Asset, Asset Transaction, Equipment |
| 8 | `API_BANKDETAIL_SRV:v1` | Bank master data | Bank, BP Customer (bank details), BP Supplier (bank details) |

---

## Supported Migration Objects

Product/Material Master · Business Partner (Customer) · Business Partner (Supplier) · Bank · GL Account · GL Account Balance · Cost Center · Profit Center · Fixed Asset · Asset Transaction · Activity Type · Bill of Materials · Routing · Work Center · Production Version · Purchasing Info Record · Source List · Purchase Order · Sales Order · Pricing Condition · Material Inventory Balance · Batch · Equipment · Functional Location · Project/WBS Element

Object-specific knowledge (typical dependencies, config checks, common message patterns) is stored as pluggable YAML skill files under `app/skills/`. Add a new skill file to extend to new objects — no code change required.

---

## Configuration Check Tool (`check_configuration`)

Checks whether a configuration key exists for any of 31 whitelisted configuration entity types (company code, plant, sales org, valuation class, etc.).

- **Phase 1 (default):** Uses `app/config/mock_config_data.json` fixture — works offline
- **Phase 2 (production):** Set `ZAPI_MIG_CONFIG_CHECK_URL` to point to the `ZAPI_MIG_CONFIG_CHECK` OData V4 service — no agent code change required

---

## Running Tests

```bash
cd migration-cockpit-error-resolution-agent
pip install -r requirements-test.txt
IBD_TESTING=1 pytest tests/ -v
```

44 tests covering input validation, log parsing, injection protection, root cause classification, OData dispatcher, configuration check, artefact guard, report generation, and end-to-end pipeline.

---

## Deployment to SAP BTP / Joule Studio

The agent is deployed as part of solution `sap-migration-cockpit-79e89`.  
Use the Joule Studio UI or `solution.yaml` to deploy all assets including the 8 MCP server assets.

For the 8 S/4HANA OData connections, configure the destination `YOUR_S4HANA_HOST.s4hana.cloud.sap` in your BTP subaccount → Connectivity → Destinations with the following properties:
- **URL:** `https://YOUR_S4HANA_HOST.s4hana.cloud.sap`
- **Authentication:** `OAuth2ClientCredentials` or `BasicAuthentication`
- **Additional Properties:** `sap-client=100` (adjust to your client number)

SAP Notes MCP and SAP Docs MCP are platform-provided runtime destinations — configure their ORD IDs in the agent `asset.yaml` `requires` block once the platform registers them in your landscape.

---

## Guardrails

| Guardrail | Enforcement |
|---|---|
| Read-only SAP access | GET-only at tool level; non-GET calls raise `PermissionError` and are logged |
| No invented SAP artefacts | `artefact_guard.py` validates every Note/KBA/URL against session tool responses |
| Cited sources only | Every citation includes `source_tool` and `query_used` attributes |
| Needs verification flag | Applied when evidence is missing, ambiguous or contradictory |
| Mandatory input gate | Analysis blocked until release, migration object, and log are all confirmed |
| Prompt-injection protection | Log text sanitised with `<log-data>` tags; injection patterns redacted |
| MCP server unreachable | Skipped gracefully; affected groups flagged "Needs verification" |
