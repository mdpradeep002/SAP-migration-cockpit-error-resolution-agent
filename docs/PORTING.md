# Porting Guide — SAP Migration Cockpit Error Resolution Agent

This guide explains how to run the agent's core logic in three alternative
environments without touching the SAP Joule / BTP deployment.

---

## 1. Claude Desktop (via the standalone MCP server)

The bundled `mcp_server/server.py` exposes all core tools as a standard MCP
server over stdio — the protocol Claude Desktop uses natively.

### Step 1 — Install dependencies

```bash
cd migration-cockpit-error-resolution-agent
pip install mcp httpx openpyxl python-docx pyyaml
```

### Step 2 — Set environment variables

```bash
cp .env.example .env
# Edit .env — set S4HANA_BASE_URL and optionally S4HANA_API_KEY
```

### Step 3 — Register in Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`
(macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "sap-migration-cockpit": {
      "command": "python",
      "args": [
        "/absolute/path/to/mcp_server/server.py"
      ],
      "env": {
        "S4HANA_BASE_URL": "https://sandbox.api.sap.com",
        "S4HANA_API_KEY": "your-api-key"
      }
    }
  }
}
```

Restart Claude Desktop. The five tools appear in the tool panel:
`parse_migration_log`, `check_configuration`, `query_s4_odata`,
`generate_resolution_report`, `validate_citations`.

**Usage example in Claude:**
> *"Use parse_migration_log to analyse this log: [paste CSV content].
> Migration object: Cost Center. Release: S/4HANA 2023 FPS02."*

---

## 2. VS Code Copilot (MCP extension)

VS Code Copilot supports MCP servers via the GitHub Copilot MCP extension.

### Step 1 — Start the HTTP transport

```bash
cd migration-cockpit-error-resolution-agent
MCP_SERVER_TRANSPORT=streamable-http MCP_SERVER_PORT=8090 \
  S4HANA_BASE_URL=https://sandbox.api.sap.com \
  S4HANA_API_KEY=your-api-key \
  python mcp_server/server.py
```

### Step 2 — Register in VS Code settings

Add to `.vscode/settings.json`:

```json
{
  "github.copilot.chat.mcpServers": {
    "sap-migration-cockpit": {
      "url": "http://localhost:8090/mcp"
    }
  }
}
```

---

## 3. LangGraph (custom Python agent)

Use `core/` directly — no MCP transport needed.

```python
import sys
sys.path.insert(0, "app")

from core.log_parser import parse_log
from core.input_validator import validate_inputs
from core.check_configuration import check_configuration
from core.report_generator import generate_report, export_as_text
from core.odata_client import S4ODataClient

# --- 1. Validate inputs ---
result = validate_inputs(
    release="S/4HANA 2023 FPS02",
    migration_object="Cost Center",
    log_content=open("tests/fixtures/logs/cost_center.txt").read(),
)
assert result.valid, f"Missing inputs: {result.missing}"

# --- 2. Parse log ---
parsed = parse_log(
    open("tests/fixtures/logs/cost_center.txt").read(),
    migration_object="Cost Center",
    release="S/4HANA 2023 FPS02",
)
print(f"Found {parsed['unique_group_count']} unique error groups")

# --- 3. Check live configuration (mock) ---
cc_result = check_configuration("controlling_area", {"ControllingArea": "1000"})
print(cc_result)   # {'result': 'found', 'matched_values': {...}}

# --- 4. Direct OData call (real system) ---
import asyncio
client = S4ODataClient()   # reads S4HANA_BASE_URL from env
product = asyncio.run(
    client.get("API_PRODUCT_SRV", "A_Product", params={"$filter": "Product eq 'TG-11'", "$top": "1"})
)
print(product)

# --- 5. Build report ---
report = generate_report(
    evidence_results=[],   # fill with real evidence in production
    migration_object="Cost Center",
    release="S/4HANA 2023 FPS02",
)
print(export_as_text(report))
```

### Wiring into LangGraph

```python
from langgraph.graph import StateGraph, END
from langchain_core.tools import tool

@tool
def parse_log_tool(log_content: str, migration_object: str, release: str) -> dict:
    """Parse a Migration Cockpit message log."""
    from core.log_parser import parse_log
    return parse_log(log_content, migration_object, release)

@tool
def check_config_tool(entity_name: str, key_filters: dict) -> dict:
    """Check a configuration entity."""
    from core.check_configuration import check_configuration
    return check_configuration(entity_name, key_filters)

# Build your LangGraph workflow using these tools + prompts/system_prompt.md
# and prompts/tools.json (OpenAI function-calling format).
```

---

## 4. Streamlit UI (quick demo)

```python
# streamlit_app.py
import sys, streamlit as st
sys.path.insert(0, "app")

from core.log_parser import parse_log
from core.report_generator import generate_report, export_as_text

st.title("SAP Migration Cockpit Error Resolver")

release = st.text_input("S/4HANA Release", "S/4HANA 2023 FPS02")
migration_object = st.text_input("Migration Object", "Product / Material Master")
log_file = st.file_uploader("Upload message log (.txt / .xlsx)", type=["txt","csv","xlsx"])

if log_file and st.button("Analyse"):
    content = log_file.read()
    parsed = parse_log(content, migration_object=migration_object, release=release)
    st.metric("Error Groups Found", parsed["unique_group_count"])
    st.metric("Total Error Rows", parsed["retained_errors"])

    report = generate_report([], migration_object, release)
    st.text(export_as_text(report))
```

Run: `streamlit run streamlit_app.py`

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `S4HANA_BASE_URL` | For OData calls | e.g. `https://sandbox.api.sap.com` or `https://my000000.s4hana.cloud.sap` |
| `S4HANA_API_KEY` | For sandbox | APIKey header (Business Accelerator Hub) |
| `S4HANA_USERNAME` | For real system | Basic-auth username |
| `S4HANA_PASSWORD` | For real system | Basic-auth password |
| `S4HANA_VERIFY_SSL` | Dev only | Set `false` to skip TLS check |
| `ZAPI_MIG_CONFIG_CHECK_URL` | Phase 2 | Activates real OData V4 config check service |
| `MCP_SERVER_TRANSPORT` | MCP server | `stdio` (default) or `streamable-http` |
| `MCP_SERVER_PORT` | MCP server | Port for HTTP transport (default: 8090) |
| `AICORE_AUTH_URL` | Joule only | SAP AI Core OAuth URL |
| `AICORE_CLIENT_ID` | Joule only | SAP AI Core client ID |
| `AICORE_CLIENT_SECRET` | Joule only | SAP AI Core client secret |
| `AICORE_BASE_URL` | Joule only | SAP AI Core API base URL |
| `LLM_MODEL` | Joule only | Model name (default: `sap/anthropic--claude-4.5-sonnet`) |

See `.env.example` for a complete template.
