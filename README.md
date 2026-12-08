# Migration Cockpit Error Resolution Agent for SAP S/4HANA

An open-source, **read-only AI agent** that helps SAP data migration consultants resolve errors from the
**SAP S/4HANA Migration Cockpit** (*Migrate Your Data* app, file and staging-table approach).

Give it three things:

| Input | Example |
|---|---|
| S/4HANA release | S/4HANA 2023 FPS02, on-premise / Private Cloud / Public Cloud |
| Migration object | Product, Business Partner, GL Account Balance, Fixed Asset, … |
| Message log | Excel export from *Migrate Your Data*, or pasted rows |

It returns an evidence-backed resolution report:

- Errors **de-duplicated and grouped by root cause**, not one finding per message line
- Each group classified as **source data, value mapping, target configuration, missing dependent master data, or authorization/technical**
- **Live, read-only checks** against S/4HANA OData APIs (does the plant, company code, GL account or business partner actually exist?)
- **SAP documentation search** through MCP, with citations only from sources actually retrieved
- **"Needs verification"** instead of guesses. The agent never invents SAP Note numbers or transaction codes.

> Originally designed and built with **SAP Joule Studio** (intent-based development), then made portable so it runs in any MCP-compatible AI client.

---

## Try it in 2 minutes (Claude Code / Codex / any coding agent)

```bash
git clone https://github.com/mdpradeep002/SAP-migration-cockpit-error-resolution-agent.git
cd SAP-migration-cockpit-error-resolution-agent
pip install -r requirements-standalone.txt
```

**Claude Code:** open the folder (`claude`). The `.mcp.json` registers the agent's MCP server and the SAP Docs MCP server automatically, and `CLAUDE.md` / `AGENTS.md` tell the assistant how to behave. Then ask:

```
S/4HANA release: S/4HANA 2023. Migration object: Product.
Analyse tests/fixtures/logs/product_material_master.txt and give me the resolution report.
```

**Codex CLI:** `AGENTS.md` is read automatically. Add the MCP server to `~/.codex/config.toml`:

```toml
[mcp_servers.migration-cockpit-agent]
command = "python"
args = ["/absolute/path/to/migration-cockpit-error-resolution-agent/mcp_server/server.py"]
```

**Claude Desktop / VS Code Copilot / Cursor:** see [docs/PORTING.md](docs/PORTING.md).

### Live S/4HANA checks (optional, free)
1. Get a free API key on the [SAP Business Accelerator Hub](https://api.sap.com) (log in, then "Show API Key").
2. Set:
   ```bash
   export S4HANA_BASE_URL=https://sandbox.api.sap.com/s4hanacloud
   export S4HANA_API_KEY=<your-key>
   ```
   For a real system, use its host and `S4HANA_USERNAME` / `S4HANA_PASSWORD` (see `.env.example`).

Without these, everything works except `query_s4_odata`, and configuration checks use the bundled mock data.

---

## MCP tools

| Tool | What it does |
|---|---|
| `parse_migration_log` | Parses a Migration Cockpit log, de-duplicates by message class/number, sanitises text against prompt injection |
| `check_configuration` | Checks whether configuration keys exist (31 whitelisted entities: company code, plant, valuation area, sales org, …). Mock data by default, swap-ready for a real OData V4 service. |
| `query_s4_odata` | GET-only queries against 8 whitelisted S/4HANA APIs (Product, Product Classification, Business Partner, GL Account, Cost Center, Profit Center, Fixed Asset, Bank) |
| `generate_resolution_report` | Builds the report (summary table, one section per error group, next action), with text or .docx export |
| `validate_citations` | Rejects any Note, URL or T-code in the report that did not come from a tool response in the session |

## Architecture

```mermaid
flowchart LR
    U[Consultant] -->|release + object + log| C[AI client<br/>Claude Code / Codex / Joule]
    C --> M[MCP server<br/>this repo]
    M --> P[Log parser and grouping]
    M --> K[check_configuration]
    M --> O[query_s4_odata<br/>GET only]
    O --> S[(S/4HANA OData APIs)]
    C --> D[SAP Docs MCP]
    C --> N[SAP Notes MCP<br/>optional, own S-user]
    M --> R[Report + citation guard]
```

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Guardrails

- **Read-only:** GET calls only; non-GET calls and APIs that aren't whitelisted are blocked in code.
- **No invented artefacts:** a citation validator checks every Note, URL and T-code against what the tools actually returned in the session.
- **Prompt-injection protection:** log text is wrapped and treated as data.
- **Consultant stays in control:** the agent recommends; it never changes data or configuration.

## Tests and evaluation

```bash
pip install -r requirements-standalone.txt pytest pytest-asyncio
python -m pytest tests -o addopts=""
python eval/run_eval.py
```

The offline eval checks parsing and grouping on 6 **synthetic** logs (Product, Business Partner Supplier, GL Account Balance, Cost Center, Fixed Asset, Bank). It does not score LLM answers.

## Repository layout

| Path | Contents |
|---|---|
| `app/core/` | Framework-neutral logic |
| `mcp_server/` | Standalone MCP server |
| `app/skills/` | Object knowledge for 16 migration objects |
| `prompts/` | System prompt, tool definitions (OpenAI format), report template |
| `tests/`, `eval/` | Tests, synthetic fixtures, offline evaluation |
| `app/*.py`, `app/mcp_providers/` | SAP Joule / BTP runtime adapter (A2A agent) |
| `joule-studio/` | Original Joule Studio artefacts: intent, PRD, specification, generated MCP server definitions |
| `docs/` | Architecture, porting guide, Joule deployment guide |

## Known limitations

- `check_configuration` uses mock data until a read-only configuration OData service (for example a custom RAP service) is connected.
- `CE_FIXEDASSET_0001` is an OData V4 API; the generic client uses the V2 path pattern, so test it before relying on it.
- An SAP Notes MCP server is not bundled. Community servers need a personal S-user; never share credentials.
- Recommendations must be reviewed by a consultant before acting on them.

## Disclaimer

This is an independent community project. It is not affiliated with, endorsed by, or supported by SAP SE.
SAP, S/4HANA and Joule are trademarks of SAP SE.

## License

[Apache License 2.0](LICENSE) © 2026 Durga Pradeep M
