---
name: Bug Report / Dataset Discrepancy
about: Report an API bug, CN8/TARIC edge case, or DG TAXUD table discrepancy
title: "[Bug] "
labels: bug
---

### Endpoint or MCP Tool
(e.g. `GET /v1/scope/25231000`, `POST /v1/calculate`, `POST /mcp`)

### Request Payload (No PII / No real EORIs)
```json
{
  "cn_code": "72071114",
  "origin_country_iso2": "TR",
  "net_mass_t": "100",
  "import_period": "2026-Q3"
}
```

### Expected vs. Actual Behavior
- **Dataset version (`meta.dataset_version`):**
- **Expected (with EU Regulation / DG TAXUD reference if applicable):**
- **Actual:**
