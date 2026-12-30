# Arriostra: EU CBAM Definitive Regime API & MCP Server

Version: `v0.2.0` (Public Beta at `https://cbam.arriostra.com`). Request a free Beta API key (`100 credits/month`) at [`https://arriostra.com/#beta-key`](https://arriostra.com/#beta-key).

**Check Annex I scope, DUA TARIC Y document codes, and definitive CBAM certificate liability in one deterministic API call.** OpenAPI 3.1 contract, integration examples, and documentation for the **EU Carbon Border Adjustment Mechanism (CBAM) Definitive Regime API + Stateless MCP Server (`2026-07-28`)**.

- **Hosted in the EU:** zero data retention, 100% stateless in-memory arithmetic.
- **Exact `Decimal` engine:** backed by official **European Commission DG TAXUD** datasets (`10,910` official numeric default value rows across `121` countries plus `OTHER`, `1,804` SEFA benchmark rows, deterministic SHA-256 `dataset_version` in every response).
- **Zero PII required:** pass only CN8/TARIC10 codes, ISO-2 origin country, net mass, and import period.

---

## What It Covers (v0.2.0: Definitive Period + XSD Pre-Flight)

1. **`GET /v1/scope/{code}`** *(MCP: `cbam_check_scope_and_taric`)*
   - 571 Annex I CN8 codes (576 with **IR (EU) 2026/1740** TARIC10 splits such as `2507008080`, `2523100010/90`, `2523900010/90`), including `27160000` (electrical energy, `quantity_unit: "MWh"`, excluded from the 50 t threshold).
   - Emissions boundary (`direct_only` vs. `direct_and_indirect`, including `26011200` agglomerated iron ores).
   - 50-tonne cumulative *de minimis* cliff logic (**Reg (EU) 2025/2083**, excluding electricity and hydrogen) and exact EU customs SAD/DUA **TARIC Y** document codes (`Y128`, `Y137`, `Y237`, `Y134`, `Y135`, `Y136`, and `Y238` via `pending_declarant_auth_2026: true`, which enables provisional clearance without exempting from CBAM surrender).
   - **Official CN 2027 correlation (`IR (EU) 2026/2163`, effective 1 Jan 2027):** recognises new CN 2027 codes `73089053` and `73089058` (split from CN 2026 `73089059`), flags deprecated `73089059`, and identifies all **12 nitrogen fertiliser codes** gaining mandatory supplementary customs unit `kg N`, alongside EEA 2027 unified threshold and 2028 downstream alerts.
2. **`POST /v1/calculate` & `POST /v1/calculate/batch`** *(MCP: `cbam_calculate_liability`)*
   - Single line (`POST /v1/calculate`) or atomic all-or-nothing batch (`POST /v1/calculate/batch`, billed at **1 credit per calculated line**, 0 credits billed if any line fails, up to 25 lines/batch in Public Beta, up to 500 on higher plans) in `default_values` or `actual_emissions` mode, covering 100% of the **572** non-electricity actionable Annex I codes plus new CN 2027 split codes (`73089053`/`73089058`).
   - Statutory mark-ups under **IR (EU) 2026/1740** (+10% in 2026, +20% in 2027, +30% in 2028+; +1% fertilisers) with automatic *Other countries and territories* fallback.
   - Free-allocation adjustment (**SEFA**) under **IR (EU) 2025/2620** and **Decision (EU) 2026/1862** (`CSCF = 1.00`), using official period `(1)` (2026-2027) and period `(2)` (2028-2030) benchmarks, plus optional **`precursors[]`** Column A/B SEFA build-up for `actual_emissions`.
   - Article 9 carbon price deduction (**IR (EU) 2026/2498**) in `actual_emissions` mode via `carbon_price_paid_eur_per_tco2e` (`EUR/tCO2e`) or local-currency **`carbon_price_paid_local_per_tco2e` + `carbon_price_currency`** converted with official **ECB annual average FX rates** (30 currencies), exposing `effective_secpp_eur_per_t_good` (`EUR/t good`) and FX audit metadata.
   - **De minimis `Y137` and exemptions:** returns `0` certificates / `"0.00"` EUR payable (`exempt_from_surrender: true`) and includes an explicit `if_threshold_exceeded_hypothetical` block for shipments under the 50 t cliff.
   - **Electricity (`27160000`, MWh):** supported with `quantity_mwh` and a user-supplied `electricity_emission_factor_tco2e_per_mwh` (SEFA = 0, 0% mark-up). Official IR (EU) 2025/2621 Annex III defaults are IEA `CC BY-NC-SA 4.0` (non-commercial) and are not redistributed; omitting the factor returns explicit RFC 9457 `422 electricity_mwh_not_supported`.
   - Official DG TAXUD quarterly CBAM certificate prices (2026 Q1-Q3) plus optional `override_certificate_price_eur`, dynamic `compliance_calendar`, isolated mark-up penalty in EUR, and **2027-2028 financial and 50% quarter-end holding exposure**.
3. **`POST /v1/validate-declaration`** *(MCP: `cbam_validate_xml_preflight`)*
   - Hardened two-layer XML/XSD pre-flight validator with Layer 2 EU CBAM semantic checks (Annex I scope, CN 2027 correlation, EU-27/EEA exemptions incl. `EL -> GR`, units, EORI syntax, actual emissions installation checks).
   - Accepts `application/json` (`ValidateDeclarationRequest`) or raw UTF-8 XML (`application/xml`, `text/xml`) within a **2 MiB** default per-route limit (up to `10 MiB` on higher plans).
   - `transitional_qreport_v18_30` is active; `definitive_annual_v1` returns HTTP `501 schema_not_yet_published` pending DG TAXUD Q1 2027 publication. Billed at **5 credits/XML**; refunded automatically on `400`, `413`, `415`, and `501`. Zero Data Retention.
4. **`POST /mcp`** *(Stateless Streamable HTTP, Spec `2026-07-28`)*
   - Public discovery (`server/discover`, `initialize`, `ping`, `tools/list`, `resources/list` with `cacheScope: "public"` and 24h `ttlMs`).
   - Resources: `cbam://prices/latest` and `cbam://changelog`.
   - **Multi-Round-Trip Request (`MRTR`, `resultType: "input_required"`)** when an AI agent passes an ambiguous non-exempt CN8 code requiring TARIC10 disambiguation (returned at `cost=0`, avoiding double-billing).

---

## Real Output Sample (`100 t` Turkish Steel `72071114`, `2026-Q3`)

```bash
export ARRIOSTRA_BASE_URL="https://cbam.arriostra.com"  # Or http://localhost:8000 for local dev
export ARRIOSTRA_API_KEY="your_free_beta_key"

curl -sS -X POST "${ARRIOSTRA_BASE_URL}/v1/calculate" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${ARRIOSTRA_API_KEY}" \
  -d '{
    "cn_code": "72071114",
    "origin_country_iso2": "TR",
    "net_mass_t": "100",
    "import_period": "2026-Q3"
  }' | jq '.data.certificates_and_financials'
```

Key fields excerpt (the full response also includes `price_status`, `price_published_date`, `rounding_rule`, `estimated_cost_unrounded_eur`, `cost_per_tonne_eur`, `if_threshold_exceeded_hypothetical`, and `compliance_calendar`):

```json
{
  "import_period": "2026-Q3",
  "certificate_price_eur": "82.32",
  "exempt_from_surrender": false,
  "de_minimis_exempt": false,
  "certificates_unrounded": "121.11",
  "certificates_to_surrender": 121,
  "estimated_cost_eur": "9960.72",
  "isolated_markup_penalty_eur": "1901.59"
}
```

See [`openapi.json`](./openapi.json) for the complete OpenAPI 3.1 schema and [`examples/`](./examples) for shell, Python, TypeScript/Node 20+ ([`scope_and_calculate.ts`](./examples/scope_and_calculate.ts)), n8n workflows, and MCP JSON-RPC 2.0 snippets.

---

## Zero-Dependency Python CLI

A stdlib-only Python 3 CLI is included at [`cli/arriostra_cbam.py`](./cli/arriostra_cbam.py) (MIT, zero external packages):

```bash
# Check API health & latest DG TAXUD certificate price
python3 cli/arriostra_cbam.py health

# Check Annex I scope, CN 2027 splits, kg N units & TARIC Y (no API key required)
python3 cli/arriostra_cbam.py scope 73089059 --year 2027
python3 cli/arriostra_cbam.py scope 28141000 --year 2027

# Calculate definitive liability (free Beta API key via ARRIOSTRA_API_KEY)
export ARRIOSTRA_API_KEY="your_free_beta_key"
python3 cli/arriostra_cbam.py calculate 72071114 --origin TR --mass 100 --period 2026-Q3

# Electricity (CN 27160000, MWh BYO emission factor) & local-currency Art. 9 (ECB FX)
python3 cli/arriostra_cbam.py calculate 27160000 --origin GB --quantity-mwh 50 \
  --emission-factor 0.40 --period 2026-Q3 --method actual_emissions \
  --carbon-price-local 10 --currency GBP

# Pre-flight XML/XSD + semantic validation (raw UTF-8 XML, 5 credits/XML)
python3 cli/arriostra_cbam.py validate declaration.xml --profile transitional_qreport_v18_30
```

---

## MCP Server Configuration

[![Arriostra EU CBAM MCP connector](https://glama.ai/mcp/connectors/com.arriostra/cbam/badges/score.svg)](https://glama.ai/mcp/connectors/com.arriostra/cbam)

Browse tool definitions, check the connector quality score, and test the live server online via [Glama MCP connector](https://glama.ai/mcp/connectors/com.arriostra/cbam).

Connect MCP clients (Claude, Cursor, VS Code, etc.) to the stateless Streamable HTTP endpoint at `https://cbam.arriostra.com/mcp`:

```json
{
  "mcpServers": {
    "arriostra-cbam": {
      "type": "streamable-http",
      "url": "https://cbam.arriostra.com/mcp",
      "headers": {
        "X-API-Key": "your_free_beta_key"
      }
    }
  }
}
```

> **Quick test without an API key:** Omit the `"headers"` block to test discovery and `cbam_check_scope_and_taric` immediately (sending a placeholder `X-API-Key` value returns `401 invalid_api_key`). Add `X-API-Key` (or `Authorization: Bearer <key>`) when you want to call `cbam_calculate_liability`, `cbam_validate_xml_preflight`, or unlock higher scope quotas.

Discovery (`initialize`, `server/discover`, `ping`, `tools/list`, `resources/list`, `resources/read`, `200 req/day per IP`) and `cbam_check_scope_and_taric` (`10 req/day per IP`) work without an API key; `cbam_calculate_liability`, `cbam_validate_xml_preflight`, and higher scope quotas (`50 req/day`) require a free Public Beta API key from [`https://arriostra.com/#beta-key`](https://arriostra.com/#beta-key) (pass via `X-API-Key` or `Authorization: Bearer <key>`).

## Tools

- `cbam_check_scope_and_taric`: Check if a 4-10 digit CN/TARIC code is in EU CBAM Annex I scope, determine the emissions boundary (`direct_only` vs. `direct_and_indirect`), evaluate the 50-tonne cumulative *de minimis* cliff threshold (**Reg (EU) 2025/2083**), and return the exact EU customs SAD/DUA **TARIC Y** document code (`Y128`, `Y137`, `Y237`, `Y134`, `Y135`, `Y136`, `Y238`).
  - **Key parameters:** `code` (required), `origin_country_iso2`, `ytd_net_mass_t`, `net_mass_t`, `import_year` (`2026`-`2034`), `special_exemption`, `pending_declarant_auth_2026`.
  - **Cost:** `0 credits` (up to **10 req/day per IP** unauthenticated, or shares the **50 req/day** authenticated scope limit with a Beta API key).
- `cbam_calculate_liability`: Calculate single-line EU CBAM definitive-regime embedded emissions, **IR (EU) 2026/1740** statutory mark-ups, **IR (EU) 2025/2620** SEFA free-allocation adjustment (including optional `precursors[]`), Art. 9 carbon price deduction (EUR or ECB FX converted local currency), electricity `27160000` MWh BYO emission factor, certificates to surrender, EUR cost, isolated mark-up penalty, and 2027-2028 financial exposure.
  - **Key parameters:** `cn_code`, `origin_country_iso2`, `net_mass_t` (or `quantity_mwh` + `electricity_emission_factor_tco2e_per_mwh` for `27160000`), `import_period` (required, e.g. `2026-Q3`), plus optional `ytd_net_mass_t`, `method` (`default_values` | `actual_emissions`), `actual_see_tco2e_per_t`, `production_route`, `precursors`, `carbon_price_paid_eur_per_tco2e`, `carbon_price_paid_local_per_tco2e`, `carbon_price_currency`, `override_certificate_price_eur`, `special_exemption`, `pending_declarant_auth_2026`.
  - **Cost:** `1 credit/call` (`0 credits` when returning MRTR `resultType: "input_required"` for TARIC10 disambiguation). For multi-line batches, use REST `POST /v1/calculate/batch`.
- `cbam_validate_xml_preflight`: Pre-flight validate an EU CBAM XML declaration against bundled official DG TAXUD XSD profiles with hardened XML parsing (no external network lookups) and Layer 2 CBAM semantic rules. Zero Data Retention.
  - **Key parameters:** `xml` (required; max `480,000` chars within the global `512 KiB` MCP JSON-RPC HTTP body limit; use REST `POST /v1/validate-declaration` for `2-10 MiB` declarations), `schema_profile` (`transitional_qreport_v18_30` active; `definitive_annual_v1` pending Q1 2027), `apply_taxud_patches`, `run_semantic_checks`, `max_errors`.
  - **Cost:** `5 credits/call` (`0 credits` on XML security/syntax errors, plan limit exceeded, or `schema_not_yet_published`).

### Resources

- `cbam://prices/latest`: Latest official DG TAXUD quarterly/weekly CBAM certificate prices and publication schedule.
- `cbam://changelog`: Current dataset manifest, legal basis versions, and API metadata.

---

## Public Beta Limits & Access Model

| Endpoint | Authentication | Free Beta Quota |
| :--- | :--- | :--- |
| `GET /v1/scope/{code}` | Open (unauthenticated by IP) or Bearer / `X-API-Key` | **10 req/day per IP** unauthenticated; with a Beta API key: `cost=0`, **50 req/day** persistent scope limit (counts toward overall `20 req/min` and `100 req/day`) |
| `POST /v1/calculate` & `POST /v1/calculate/batch` | `Authorization: Bearer <key>` or `X-API-Key` | **100 credits/month** (refilled on day 1 UTC), **1 credit = 1 CBAM calculation line**, single (`/v1/calculate`) or batch (`/v1/calculate/batch`) up to **25 lines**, **20 req/min** and **100 req/day** overall; `400`/`422` errors never consume credits |
| `POST /v1/validate-declaration` | `Authorization: Bearer <key>` or `X-API-Key` | **5 credits/XML** (default **2 MiB** per-route limit; up to `10 MiB` on higher plans); `400`/`413`/`415`/`501` refunded automatically |
| `POST /mcp` (discovery/list/resources) | Public (open CORS, `allow_credentials=False`, `Origin` validated) | Open for MCP directories and browser clients (**200 req/day per IP**) |
| `POST /mcp` (`tools/call`) | `cbam_check_scope_and_taric`: open (**10 req/day per IP**) or Bearer / `X-API-Key` (**50/day**). `cbam_calculate_liability` & `cbam_validate_xml_preflight`: `Authorization: Bearer <key>` or `X-API-Key` | Shared monthly pool (`100 credits/month`): `cbam_check_scope_and_taric` (`cost=0`); MRTR `input_required` = `cost=0`; `cbam_calculate_liability` = `cost=1`; `cbam_validate_xml_preflight` = `cost=5` (errors refunded) |

Every authenticated response includes `X-Arriostra-Credits-Cost`, `X-Arriostra-Credits-Remaining`, and standard `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` headers (plus `Retry-After` on `429` and `WWW-Authenticate: Bearer` on `401`).

### Planned Production Tiers (Post-Beta)

Need higher quotas, larger batches, or higher XML payload limits (up to `10 MiB`)? Join the [Production Waitlist](https://arriostra.com/waitlist). **All planned prices exclude VAT** and are indicative, subject to change before commercial launch:

| Tier | Planned Price (excl. VAT) | Monthly Credits | Max Batch | Max XML | Rate Limit | Auth Scope / Day | API Keys &amp; Support (Best-Effort) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| [**Starter**](https://arriostra.com/waitlist?tier=starter) | 39 €/mo | 2,500 | 100 lines | 2 MiB | 60 req/min | 2,500 | 1 key, email (`2 business-day target`) |
| [**Pro**](https://arriostra.com/waitlist?tier=pro) *(Recommended)* | 99 €/mo | 12,500 | 250 lines | 5 MiB | 150 req/min | 10,000 | Up to 3 keys, email (`2 business-day target`) |
| [**Scale**](https://arriostra.com/waitlist?tier=scale) | 249 €/mo | 75,000 | 500 lines | 10 MiB | 300 req/min | 50,000 | Up to 10 keys, priority email triage (`within 2 business days`) |

- **Metering:** `1 credit = 1 CBAM calculation line`; `5 credits = 1 XSD XML validation`; Scope &amp; TARIC Y checks = `0 credits`.
- **Included &amp; Capacity Boosts:** Full REST and MCP access, weekly DG TAXUD certificate price updates (`2027+`), annual billing (`2 months free`), and optional tier-scoped same-cycle capacity boosts (`+1,000 cr / 22 €`, `+5,000 cr / 55 €`, `+30,000 cr / 139 €`, all excl. VAT, current cycle only, no rollover).
- **Support &amp; Custom Volume:** Best-effort asynchronous email support (`support@arriostra.com`, non-binding target of **two (2) business days**, CET/CEST Monday-Friday; no contractual uptime SLA). Need `75,000+` credits/month? Request [Custom / Enterprise via the Production Waitlist](https://arriostra.com/waitlist?tier=custom).

## Error Codes (RFC 9457 / RFC 7807 `application/problem+json`)

| HTTP Status | Error Code | Description |
| :---: | :--- | :--- |
| `400` | `invalid_input` / `xml_security_violation` / `xml_syntax_error` | Malformed CN/TARIC code, batch exceeding `max_batch_lines`, TARIC10 disambiguation needed, schema validation failure, XML security policy rejection (DTD/ENTITY or structural limits), or malformed XML syntax. |
| `401` | `missing_api_key` / `invalid_api_key` / `api_key_expired` | Missing, invalid, revoked, or expired API key. |
| `403` | `insufficient_permissions` / `forbidden_origin` | Valid API key missing module access, or invalid / non-HTTP(S) `Origin` header on `/mcp`. |
| `404` | `not_found` | Unknown route path. |
| `405` | `method_not_allowed` | Unsupported HTTP method for route. |
| `413` | `payload_too_large` | Request body exceeds the `512 KiB` global limit (`2 MiB` default / up to `10 MiB` on `/v1/validate-declaration`, including chunked transfer encoding; credits refunded when rejected post-auth). |
| `415` | `unsupported_media_type` | Unsupported `Content-Type` on `/v1/validate-declaration` (use `application/json`, `application/xml`, or `text/xml`). |
| `422` | `electricity_mwh_not_supported` / `unsupported_fx_currency` | CN `27160000` (electrical energy, MWh) missing `quantity_mwh` or user-supplied `electricity_emission_factor_tco2e_per_mwh` (IEA Annex III defaults are not redistributed), or unsupported ISO 4217 currency for ECB FX Art. 9 conversion. |
| `429` | `rate_limit_exceeded` / `quota_exceeded` | Daily IP limit, rate limit (`Retry-After` + `X-RateLimit-*` + `retry_after_seconds`), or monthly Free Beta quota reached (response includes `waitlist_pro_url`, plus `beta_key_url` on unauthenticated IP caps). |
| `500` | `internal_server_error` | Unexpected internal error (sanitised RFC 9457 response). |
| `501` | `schema_not_yet_published` | Requested official DG TAXUD XSD profile is not yet published (e.g. `definitive_annual_v1`, expected Q1 2027); credits automatically refunded. |
| `503` | `upstream_unavailable` | Temporary upstream verification failure; safe to retry with backoff. |

---

## OpenAPI 3.1 SDK Generation Note

[`openapi.json`](./openapi.json) targets **OpenAPI 3.1.0 / JSON Schema 2020-12** and uses `$ref` with sibling keywords (such as `description` and `default`, e.g. on `special_exemption`). This is standard in OpenAPI 3.1 and supported by modern generators (`openapi-typescript`, Speakeasy, Stainless, Pydantic), though legacy OpenAPI 3.0 generators with partial 3.1 support may ignore sibling `default` values alongside `$ref`.

---

## Legal Attribution, Disclaimer & Zero Payload Retention

- **Data Attribution ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)):** © European Union, EUR-Lex / European Commission DG TAXUD. Official spreadsheets have been normalised and indexed for deterministic API delivery; the Official Journal of the European Union always prevails. Arriostra is an independent service and is not affiliated with, endorsed by, or sponsored by the European Commission or DG TAXUD.
- **Non-Binding Disclaimer:** This API provides informational arithmetic estimates only. Arriostra does **not** act as an accredited CBAM verifier (Art. 18 Reg (EU) 2023/956), independent carbon-price certifier (IR (EU) 2026/2498), customs representative, tax advisor, or legal counsel.
- **Zero Payload Retention:** 100% stateless in-memory processing; request payloads are never persisted to disk or application logs (unauthenticated `GET /v1/scope/{code}` lookups may be transiently cached at the network edge for up to 24 hours; authenticated requests and all `POST` requests are never cached).
- **Terms & Privacy (B2B Only):** Intended exclusively for business and professional use under the [Public Beta Terms of Service](https://arriostra.com/terms.html) and [Privacy Policy](https://arriostra.com/privacy.html). Do not transmit personal data (PII) in API/MCP payloads; apply human review to AI-mediated outputs before relying on them for regulatory or customs filings.

## License

The OpenAPI specification, documentation, client examples, and templates in this repository are licensed under the [MIT License](./LICENSE).
