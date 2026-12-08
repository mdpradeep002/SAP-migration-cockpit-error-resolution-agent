---
name: cost-center
description: Object-specific knowledge for Cost Center migration. Covers typical dependencies, configuration checks, and common message patterns.
allowed-tools: []
---

# Cost Center — Migration Knowledge

## Typical Dependent Master Data Checks
- **Cost center existence**: call `cost_center` OData tool with `ControllingArea` + `CostCenter` keys

## Configuration Entities to Check via check_configuration
- `controlling_area` — extracted from log field "ControllingArea"
- `company_code` — extracted from log field "CompanyCode"
- `cost_center_group` — extracted from log field "CostCenterGroup"
- `profit_center` — check via `profit_center` OData tool if profit center assignment is in error
- `currency` — extracted from log field "Currency"

## OData Domains Relevant to This Object
- cost_center
- profit_center

## Message Patterns
Do not rely on memorised message numbers. Identify causes from the message text, live checks, and retrieved SAP Notes / Help pages only.

## Notes
- Cost centers must be migrated before Activity Types and Work Centers.
- The controlling area must be assigned to the company code before migration.
