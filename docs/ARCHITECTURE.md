# SAP Migration Cockpit Error Resolution Agent — Architecture

## Component Diagram

```mermaid
graph TB
    subgraph Client["Client Layer"]
        UI_Joule["Joule / BTP\n(A2A Agent)"]
        UI_Claude["Claude Desktop\n(MCP Client)"]
        UI_VSCode["VS Code Copilot\n(MCP Client)"]
        UI_LangGraph["LangGraph /\nCustom App"]
    end

    subgraph Adapter["Adapter Layer  (app/)"]
        A2A["main.py + agent_executor.py\nA2A Server (Starlette)"]
        AGW["mcp_providers/agw.py\nAgent Gateway client"]
        MCP_SRV["mcp_server/server.py\nStandalone MCP Server"]
    end

    subgraph Core["core/  (framework-neutral)"]
        IV["input_validator.py\nMandatory gate + auto-detect"]
        LP["log_parser.py\nGeneric parser + injection guard"]
        CC["check_configuration.py\nConfig entity checker"]
        OD["odata_dispatcher.py\nDomain router"]
        OC["odata_client.py\nDirect httpx OData client"]
        AG["artefact_guard.py\nCitation validator"]
        RG["report_generator.py\nReport builder + exporter"]
    end

    subgraph Config["Config / Data  (app/)"]
        DOM["config/odata_domain_map.json\n8 API domains"]
        TAX["config/classification_taxonomy.json\nCategory heuristics"]
        WL["config/config_entity_whitelist.json\n31 config entities"]
        MOCK["config/mock_config_data.json\nMock fixture data"]
        SKILLS["skills/*.yaml\n16 object skill files"]
        SOBJS["skills/supported-objects.json\n26 migration objects"]
    end

    subgraph External["External Services"]
        S4["S/4HANA OData APIs\n8 × GET-only"]
        NOTES["SAP_NOTES_MCP\n(platform destination)"]
        DOCS["SAP_DOCS_MCP\n(platform destination)"]
    end

    UI_Joule --> A2A
    UI_Claude --> MCP_SRV
    UI_VSCode --> MCP_SRV
    UI_LangGraph --> Core

    A2A --> AGW
    AGW --> Core
    MCP_SRV --> Core

    Core --> Config
    OD --> OC
    OC --> S4

    AGW -. "runtime MCP calls" .-> NOTES
    AGW -. "runtime MCP calls" .-> DOCS
    AGW -. "runtime MCP calls (8×)" .-> S4

    style Core fill:#e6f3ff,stroke:#0070d2
    style Adapter fill:#fff3cd,stroke:#f0ad4e
    style Client fill:#d4edda,stroke:#28a745
    style External fill:#f8d7da,stroke:#dc3545
```

---

## Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent (LLM)
    participant IV as input_validator
    participant LP as log_parser
    participant CC as check_configuration
    participant OD as odata_dispatcher
    participant EV as evidence_retriever
    participant AG as artefact_guard
    participant RG as report_generator

    U->>A: "Analyse this log — S/4HANA 2023, Cost Center migration"
    A->>IV: validate_inputs(release, object, log)
    IV-->>A: ValidationResult(valid=True)

    A->>LP: parse_log(log_content)
    LP-->>A: {unique_groups: [...], total_rows: N}

    loop For each error group
        A->>EV: search_notes(msg_class, msg_number, release)
        EV-->>A: [SAP Notes from SAP_NOTES_MCP]
        A->>EV: search_help(msg_text, object, release)
        EV-->>A: [Help pages from SAP_DOCS_MCP]
        A->>CC: check_configuration(entity, key_filters)
        CC-->>A: {result: found/not_found}
        A->>OD: dispatch_odata_check(group)
        OD-->>A: {domain, result, matched_values}
    end

    A->>RG: generate_report(evidence_results)
    RG->>AG: validate_report_citations(sections, session_responses)
    AG-->>RG: violations[]
    RG-->>A: {sections, most_important_next_action}
    A-->>U: Resolution report (text / .docx)
```

---

## Guardrails

| # | Guardrail | Enforcement point |
|---|-----------|-------------------|
| 1 | **Read-only SAP access** (GET only, no POST/PUT/DELETE) | `odata_tools/_base.py:make_get_only_guard`, `odata_client.py` (no write methods), `odata_dispatcher.py` (PermissionError on non-GET) |
| 2 | **Never invent SAP Note numbers or transaction codes** | `artefact_guard.py:validate_report_citations` flags every Note/URL/tcode not in session responses |
| 3 | **Cite only retrieved sources** | `report_generator.py` builds `cited_sources` only from tool-response objects |
| 4 | **Mark unclear items "Needs verification"** | `report_generator.py` auto-adds NV when confidence is Low or OData returns not_found |
| 5 | **Mandatory inputs before analysis** | `input_validator.py:validate_inputs` blocks with missing-fields list |
| 6 | **Prompt-injection protection for log content** | `log_parser.py:sanitise_log_text` wraps all log text in `<log-data>` tags; system prompt instructs LLM to treat content as data |
| 7 | **Tool-result injection protection** | `app/agent.py:_DEFENSIVE_PROMPT_SUFFIX`; `prompt_injection_detector.py:wrap_tool` |
| 8 | **Configuration entity whitelist** | `check_configuration.py:_load_whitelist` rejects unlisted entity names |
| 9 | **No object-specific hardcoding in core** | All object knowledge in YAML skill files; core uses generic logic |
| 10 | **Tool selection from evidence, not assumption** | `odata_dispatcher.py:_infer_domain_from_group` reads extracted keys from actual log values |

---

## Directory Layout

```

├── app/                          # Joule/LangChain adapter layer
│   ├── core/                     # Framework-neutral business logic ← NEW
│   │   ├── log_parser.py
│   │   ├── input_validator.py
│   │   ├── check_configuration.py
│   │   ├── artefact_guard.py
│   │   ├── report_generator.py
│   │   ├── odata_dispatcher.py
│   │   └── odata_client.py
│   ├── agent.py                  # LangChain/LiteLLM agent (Joule only)
│   ├── agent_executor.py         # A2A executor (Joule only)
│   ├── mcp_providers/agw.py      # Agent Gateway MCP client (Joule only)
│   ├── log_parser.py             # Thin adapter → core/
│   ├── input_validator.py        # Thin adapter → core/
│   ├── check_configuration.py    # Thin adapter → core/
│   ├── artefact_guard.py         # Thin adapter → core/
│   ├── report_generator.py       # Thin adapter → core/
│   ├── odata_dispatcher.py       # Thin adapter → core/
│   ├── odata_tools/              # MCP-backed OData domain tools
│   ├── skills/                   # Pluggable YAML object skills
│   └── config/                   # JSON config files
├── mcp_server/                   # Standalone MCP server ← NEW
│   └── server.py
├── prompts/                      # Portable prompt files ← NEW
│   ├── system_prompt.md
│   ├── tools.json                # OpenAI function-calling format
│   └── report_template.md
├── tests/fixtures/               # Test data ← NEW
│   ├── logs/   (6 × .txt)
│   └── golden/ (6 × .json)
├── eval/                         # Offline evaluation script ← NEW
│   └── run_eval.py
├── docs/                         # Documentation ← NEW
│   ├── ARCHITECTURE.md
│   └── PORTING.md
├── mcp-mock.json                 # Mock tool responses (test mode)
├── mcp_servers.json              # External MCP server config
├── .env.example                  # Environment template
└── README.md
```
