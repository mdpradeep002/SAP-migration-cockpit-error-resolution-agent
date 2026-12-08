---
name: product-material-master
description: Object-specific knowledge for Product / Material Master migration. Covers typical dependencies, configuration checks, and common message patterns. Used as hints only — final resolution steps must come from retrieved SAP Notes and Help pages.
allowed-tools: []
---

# Product / Material Master — Migration Knowledge

## Typical Dependent Master Data Checks
- **Product existence**: call `product` OData tool with `Product` key extracted from log
- **Plant data**: call `product` OData tool with `Product` + `Plant` keys
- **Classification**: call `product_classification` OData tool if message relates to class assignment

## Configuration Entities to Check via check_configuration
- `plant` — extracted from log field "Plant"
- `storage_location` — extracted from log fields "Plant" + "StorageLocation"
- `valuation_area` — extracted from log field "ValuationArea"
- `valuation_class` — extracted from log field "ValuationClass"
- `mrp_controller` — extracted from log fields "Plant" + "MRPController"
- `unit_of_measure` — extracted from log field "BaseUnit" or "UnitOfMeasure"
- `product_type` — extracted from log field "ProductType" or "MaterialType"
- `product_group` — extracted from log field "ProductGroup" or "MaterialGroup"
- `sales_organization` — extracted from log field "SalesOrganization"
- `distribution_channel` — extracted from log field "DistributionChannel"
- `division` — extracted from log field "Division"
- `purchasing_organization` — extracted from log field "PurchasingOrganization"

## OData Domains Relevant to This Object
- product
- product_classification

## Message Patterns
Do not rely on memorised message numbers. Identify causes from the message text, live checks, and retrieved SAP Notes / Help pages only.

## Notes
- Product / Material Master is typically migrated before inventory balances and BOM.
- Valuation class must exist in the chart of accounts assigned to the company code.
- If migrating with multiple plants, all plant-specific configuration must exist for each plant.
