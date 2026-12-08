---
name: business-partner-customer
description: Object-specific knowledge for Business Partner – Customer migration. Covers typical dependencies, configuration checks, and common message patterns.
allowed-tools: []
---

# Business Partner – Customer — Migration Knowledge

## Typical Dependent Master Data Checks
- **BP general data**: call `business_partner` OData tool with `BusinessPartner` key
- **Company code data**: call `business_partner` OData tool with `BusinessPartner` + `CompanyCode`
- **Sales area data**: call `business_partner` OData tool with `BusinessPartner` + `SalesOrg` + `DistributionChannel` + `Division`

## Configuration Entities to Check via check_configuration
- `company_code` — extracted from log field "CompanyCode"
- `sales_organization` — extracted from log field "SalesOrganization"
- `distribution_channel` — extracted from log field "DistributionChannel"
- `division` — extracted from log field "Division"
- `account_group` — extracted from log field "AccountGroup"
- `payment_terms` — extracted from log field "PaymentTerms"
- `incoterms` — extracted from log field "Incoterms"

## OData Domains Relevant to This Object
- business_partner
- bank

## Message Patterns
Do not rely on memorised message numbers. Identify causes from the message text, live checks, and retrieved SAP Notes / Help pages only.

## Notes
- Customer BP migration requires Customer-Vendor Integration (CVI) to be active.
- Account group determines the number range and field selection for customer data.
