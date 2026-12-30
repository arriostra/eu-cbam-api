# Changelog

All notable public changes to the **Arriostra EU CBAM Definitive Regime API + MCP Server** are documented in this file.

## API Stability & Versioning Policy (`/v1/`)
- **Non-breaking guarantees (GA `v1.0.0+`):** Once GA (`v1.0.0+`) is reached, all changes within `/v1/` are strictly additive (new optional query/body parameters, new JSON fields, new CN/TARIC datasets, updated official DG TAXUD prices), and existing field names, types, and RFC 7807 error contracts will not be broken without releasing `/v2/` and giving at least **90 days' advance notice**. During the pre-1.0 **Public Beta (`0.x`)** phase, targeted naming refinements may be introduced and documented explicitly here before freezing `v1.0.0`.
- **Dataset traceability:** Every response includes `meta.dataset_version` (SHA-256 fingerprint of official DG TAXUD tables) and `meta.legal_basis`. Official CBAM certificate price updates are exposed via `GET /health` and MCP resource `cbam://prices/latest`.

---

## [0.2.0] - 2026-12-30 (XML/XSD Pre-Flight Validator, Precursors SEFA, Electricity MWh BYO & ECB FX)

### Added
- **Anti-XXE two-layer XML/XSD pre-flight validator (`POST /v1/validate-declaration` & MCP `cbam_validate_xml_preflight`):** Offline validation against official DG TAXUD schema bundles (`transitional_qreport_v18_30` active; `definitive_annual_v1` returns HTTP `501 schema_not_yet_published` pending DG TAXUD Q1 2027 publication) plus Layer 2 EU CBAM semantic rules (Annex I scope, CN 2027 correlation, EU-27/EEA exemptions incl. `EL -> GR`, units, EORI syntax, actual emissions installation checks). Accepts `application/json` and raw UTF-8 XML (`application/xml`, `text/xml`) up to **2 MiB** by default (configurable up to `10 MiB` on higher plans). Billed at **5 credits/XML**; automatically refunded on `400`, `413`, `415`, and `501`. Zero Data Retention (XML payloads, EORI values, and invalid literal values are never logged or echoed back in diagnostics).
- **Precursor SEFA build-up (`precursors[]`):** Optional IR (EU) 2025/2620 Column A/B precursor SEFA contributions in `POST /v1/calculate`, `POST /v1/calculate/batch`, and MCP `cbam_calculate_liability` for `method="actual_emissions"` on non-electricity goods.
- **Official ECB annual average FX rates for Article 9 (`IR (EU) 2026/2498`):** Optional `carbon_price_paid_local_per_tco2e` + `carbon_price_currency` conversion across 30 official ECB reference currencies (`data/processed/ecb_fx_rates.json`), returning `EcbFxRateStatus` audit metadata and RFC 9457 HTTP `422 unsupported_fx_currency` for unsupported currencies.
- **Electricity (`CN 27160000`, MWh) BYO emission factor:** `quantity_mwh` calculation using a user-supplied `electricity_emission_factor_tco2e_per_mwh` (SEFA = 0, 0% mark-up). Official IR (EU) 2025/2621 Annex III defaults are licensed by the IEA under `CC BY-NC-SA 4.0` (non-commercial) and are not redistributed; omitting the factor returns HTTP `422 electricity_mwh_not_supported`.

### Fixed & Improved
- **OpenAPI 3.1 contract & validation parity:** Added explicit `ValidateDeclarationRequest` schema, RFC 9457 `415 unsupported_media_type` and `501 schema_not_yet_published` responses, `max_xml_bytes` error extension on `413`, strict boolean/integer validation, and `max_errors` query support on raw XML uploads.
- **Truncation & diagnostic safety:** Preserved exact semantic error/warning counts when diagnostics truncate at `max_errors`, fixed `truncated=false` boundary behavior, and redacted raw XML values/internal class names/Clark namespace URIs from XSD error messages.
- **REST/MCP parity & responsiveness:** Enforced per-plan `max_xml_bytes` with automatic credit refund in MCP `cbam_validate_xml_preflight`, checked `Content-Type` (`415`) and API key presence (`401`) before reading multi-MiB bodies, and executed blocking XSD validation off the async event loop.

---

## [0.1.8] - 2026-12-29 (CORS MCP `Accept` Header & Optional `X-API-Key` Manifest)

### Fixed & Changed
- **CORS preflight on `/mcp`:** `OPTIONS /mcp` `Access-Control-Allow-Headers` now includes `Accept` so browser-based MCP clients and MCP Inspector pass Streamable HTTP preflight checks.
- **Public MCP Registry manifest (`server.json`):** Marked `X-API-Key` as optional (`"isRequired": false`) to match anonymous `cbam_check_scope_and_taric` access (`10 req/day/IP`), while documenting that `cbam_calculate_liability` still requires a free Beta API key.

---

## [0.1.7] - 2026-12-16 (Public Beta Contract Freeze Polish)

### Changed (Public Beta `0.x` pre-1.0 refinement)
- **Version-independent `ProblemErrorCode`:** Renamed `electricity_mwh_not_supported_in_v01` -> `electricity_mwh_not_supported` across `ProblemErrorCode`, REST `422` responses, and MCP tool errors (target version continues to be signaled in `ProblemDetail.planned_version: "v0.2"`).
- **Error & parameter documentation parity:** Clarified in `ProblemDetail` (`error`, `max_batch_lines`) that `invalid_input` covers oversized batches (`> max_batch_lines`) and ambiguous CN8 codes requiring 10-digit TARIC disambiguation on `/v1/calculate*`; aligned `pending_declarant_auth_2026` description on `GET /v1/scope/{code}` and MCP tools with `CalculateLineRequest` (`(Y128 from 2027)`).
- **Readiness probe caching:** Added `Cache-Control: no-store` to `GET /health` at runtime and in `openapi.json` (`200` response headers).

---

## [0.1.6] - 2026-12-15 (Pre-1.0 CBAM Domain Accuracy, RFC 9457 & OpenAPI 3.1 Polish)

### Changed (Public Beta `0.x` pre-1.0 refinement)
- **CBAM domain separation (`pending_declarant_auth_2026` vs `SpecialExemption`):** Extracted `pending_auth_2026` (Art. 17(7a) Reg (EU) 2023/956, TARIC `Y238` in 2026) out of `SpecialExemption` into a dedicated boolean `pending_declarant_auth_2026: bool = False` on `GET /v1/scope/{code}`, `POST /v1/calculate`, `POST /v1/calculate/batch`, and MCP tools (`cbam_check_scope_and_taric`, `cbam_calculate_liability`). Pending declarant authorization enables provisional customs clearance (`Y238`) without exempting from CBAM scope or certificate surrender.
- **Unified exemption field naming:** Renamed `ScopeResponse.origin_exempt_reason` -> `ScopeResponse.exemption_reason` (matching `CertificatesAndFinancials.exemption_reason`).
- **RFC 9457 `ProblemDetail` & closed error enum:** Replaced the generic RFC URL in `ProblemDetail.type` with specific problem URIs (`https://cbam.arriostra.com/problems/<slug>`, e.g. `https://cbam.arriostra.com/problems/invalid-input`), typed `ProblemDetail.error` with closed `ProblemErrorCode` enum (mapping 404/405 to `not_found`/`method_not_allowed`), and attached `Cache-Control: no-store` to all error responses (`400`, `401`, `403`, `413`, `422`, `429`, `503`) and `/mcp` `202`.
- **HTTP caching, headers & MCP strictness:**
  - `GET /v1/scope/{code}` now emits `Vary: Authorization, X-API-Key` (never `Vary: Origin`), documented in `components.headers` alongside conditional-presence notes for `X-Arriostra-Credits-*`, `X-RateLimit-*`, and `Mcp-Name`.
  - `JsonRpcRequest.jsonrpc` (`"2.0"`) is now `required` in schema and validated strictly (`400 invalid_input` if omitted).
  - Documented atomic all-or-nothing validation/billing on `POST /v1/calculate/batch` (0 credits billed if any line fails).
- **SDK & DX ergonomics:** Extracted inline enums into `QuantityUnit` (`tonnes`, `MWh`) and `BenchmarkColumn` (`A`, `B`); made `MultiYearExposureSimulation.break_even_actual_emissions_same_benchmark_tco2e_per_t` nullable (`null` on origin-/statutorily exempt lines); documented `projections == []` for `import_year == 2034` and `GET /health` HTTP 200 behavior; added executable OpenAPI 3.1 `examples` on `/v1/calculate`, `/v1/calculate/batch`, and `/mcp`.

---

## [0.1.5] - 2026-12-15 (Pre-1.0 Enum Stability, Scope Disambiguation & OpenAPI Polish)

### Changed (Public Beta `0.x` pre-1.0 refinement)
- **Stable SDK-friendly enums:**
  - `RoundingRule`: replaced draft-tagged `"nearest_whole_certificate_per_draft_Ares_2026_10806938"` with stable `"nearest_whole_certificate"`, moving the legal citation (`Draft Commission IR Ares(2026)10806938 (CBAM certificate rounding)`) to `meta.legal_basis`.
  - `BenchmarkPeriodIndicator`: converted values to `snake_case` (`"period_1_2026_2027"`, `"period_2_2028_2030"`, `"period_2_provisional_2031_plus"`).
- **Disambiguated `ScopeResponse` semantics:** Added `annex_i_covered: bool` alongside `in_scope` (`annex_i_covered and origin_exempt_reason is None`), and clarified nullability descriptions (`annex_i_covered=false`) so integrators cleanly distinguish out-of-Annex-I codes from Annex I goods exempt by origin/special exemption.
- **Multi-year `BatchSummary` rounding:** Made `total_certificates_from_unrounded_sum` nullable (`int | None`), returning `null` alongside `total_estimated_cost_from_unrounded_sum_eur` when non-exempt batch lines span multiple calendar years (CBAM statutory rounding is per annual declaration).
- **System, error & MCP schema hardening:**
  - Renamed `RootResponse.version` -> `api_version` (matching `ResponseMeta` and `HealthResponse`), added `format: "uri"` on URL fields, and typed `HealthResponse.status` with `HealthStatus` (`"ok"`, `"degraded"`).
  - Normalized `ProblemDetail.errors[]` to typed `ValidationErrorItem` (`field`, `message`, `code`, `loc`).
  - Split `JsonRpcResponse` into a strict OpenAPI `oneOf` (`JsonRpcSuccessResponse` | `JsonRpcErrorResponse`) with `required` fields (`jsonrpc`, `id`, `result`/`error`).
  - Added `pattern: "^[0-9 .\\-]+$"` to `/v1/scope/{code}` and MCP `code`/`cn_code` inputs, tightened positive-decimal regexes on string branches of `net_mass_t` and `override_certificate_price_eur` to reject `"0"`, documented `Retry-After`, `Cache-Control`, `X-RateLimit-*`, `X-Arriostra-Credits-*`, and `MCP-*` headers in `components.headers`, and fixed OpenAPI description typos/missing descriptions.

---

## [0.1.4] - 2026-12-15 (Pre-1.0 OpenAPI 3.1, RFC 9457 & SDK Contract Cleanup)

### Changed (Public Beta `0.x` pre-1.0 refinement)
- **RFC 9457 / 7807 compliant `ProblemDetail`:** `detail` is now always a human-readable `string` (never a nested object), with `error` and structured extensions (`errors`, `line_index`, `max_batch_lines`, `planned_version`, `retry_after_seconds`, `guidance`, `waitlist_pro_url`) at the root of the JSON body.
- **Non-polymorphic calculation endpoints:** Split `POST /v1/calculate` (single line, `operationId: calculateLiability`) and `POST /v1/calculate/batch` (batch, `operationId: calculateLiabilityBatch`).
- **Unified naming & mandatory `import_period`:** Standardized `origin_country_iso2` and `net_mass_t` across `/v1/scope/{code}`, `/v1/calculate`, `DeMinimisAssessment`, and MCP; removed hardcoded `default: "2026-Q3"` on `import_period` and enforced statutory quarterly/weekly regex; aligned `cn_code` `minLength: 8`.
- **Extensible `MultiYearExposureSimulation.projections`:** Replaced flat `y2027_*` / `y2028_*` keys with `projections: list[YearExposureProjection]` covering `[import_year + 1, import_year + 2]` (bounded `<= 2034`).
- **Closed enums, typed schemas & `required` consistency:** Added `PriceStatus` (+ `price_period_used`), `Article9EligibleRoute`, `RoundingRule`, `BenchmarkPeriodIndicator`, `Cn2027MigrationStatus`, `Taric10Option`, `HealthResponse`, `RootResponse`, and `JsonRpcResponse`; marked all serialized response fields `required`; added `date`/`date-time` formats, fixed-point Decimal formatting, explicit `operationId`s, `contact`, `externalDocs`, and full OpenAPI 3.1 field descriptions.
- **Batch YTD & 512 KiB limit:** Added `BatchCalculateRequest.prior_ytd_net_mass_t_by_year`, documented `total_estimated_cost_from_unrounded_sum_eur` nullability, raised body limit to `512 KiB`, and allowed `.` in MCP `JsonRpcRequest.method`.

---

## [0.1.3] - 2026-12-15 (Multi-Year Simulation Clarity & OpenAPI Descriptions)

### Changed (Public Beta `0.x` pre-1.0 refinement)
- **Quarter-end 50% holding field rename:** Renamed `multi_year_exposure_simulation.y2027_quarterly_50pct_cash_holding_eur` to `y2027_quarter_end_50pct_holding_eur` (prior to external tester onboarding) so it clearly reflects the cumulative quarter-end certificate holding requirement under Art. 22(2) Reg (EU) 2023/956 rather than a repeating quarterly fee.
- **Explicit multi-year simulation `assumptions`:** Expanded `multi_year_exposure_simulation.assumptions` to state the 2027/2028 CBAM free-allocation phase-out factors (`0.950` / `0.900`, `CSCF: 1.000`), statutory default mark-ups (`+20%` / `+30%`, or `+1%` for fertilisers) or constant verified SEE (+ Art. 9 deduction), and the Art. 22(2) quarter-end holding semantics.
- **OpenAPI 3.1 schema descriptions:** Added explicit field descriptions for every field of `MultiYearExposureSimulation`.

---

## [0.1.2] - 2026-12-15 (Regulatory Accuracy, Edge-Case & Security Hardening)

### Fixed & Improved
- **Cumulative 50-tonne *de minimis* in batch calculations (`POST /v1/calculate`):** Batch requests aggregate eligible CBAM mass consistently per `import_year` (`aggregate_de_minimis_by_year: true` by default), reject conflicting non-null `ytd_net_mass_t` values within the same year, exclude EU-27 origin-exempt lines, and count `RETURNED_EU_GOODS` (`Y237`) toward the threshold. Added `de_minimis_eligible_mass_t` and `total_estimated_cost_from_unrounded_sum_eur` to `BatchSummary`.
- **TARIC10 & Annex II/III accuracy:** Non-calcined kaolinic clay sub-codes (`2507008010`, `2507008090`) return `in_scope: false`; `26011200` (agglomerated iron ores) updated to `direct_and_indirect`; added Ceuta (`XC`) and Melilla (`XL`) Annex III exemptions (`Y134`) and consistent customs alias `EL -> GR`; restricted `continental_shelf_eez` (`Y136`) to electricity and hydrogen; exempt electricity shipments return `0` certificates instead of `422`.
- **SEFA, mark-up floor & routes:** Fixed `isolated_markup_penalty_eur` to account for the SEFA zero floor; normalised `production_route` inputs (`"e"` -> `"(E)"`), accepted valid Column B routes on route-agnostic Column A codes, blocked `(1)`/`(2)` period-tag spoofing, rejected unknown routes (`400`), auto-inferred TARIC10 clinker routes in `actual_emissions`, exposed `matched_benchmark_route`, and added explicit `warnings` for multi-route Column A defaults, own-step precursor omission (`precursor_sefa_not_included`), omitted prior YTD (`assumed_zero_prior_ytd`), and post-2030 provisional proxies.
- **Period, Art. 9 & contract validation:** Enforced quarterly 2026 (`2026-Q1..Q4`) and ISO weekly 2027-2034 (`YYYY-W01..W52/53`) periods, rejected `carbon_price_paid_eur_per_tco2e > 0` and `actual_see_tco2e_per_t` with `method="default_values"`, bounded `net_mass_t` (`>= 0.000001 t`) and Decimal scale (`<= 12` decimal places), enforced a `256 KiB` request body limit (`413`, including chunked transfer encoding), tightened MCP schema/error sanitisation, added `X-Arriostra-Credits-*` headers on authenticated `/v1/scope/{code}` and refunded errors, separated `beta_key_url` and `waitlist_pro_url`, and aligned OpenAPI 3.1 error schemas to RFC 7807 `ProblemDetail`.

---

## [0.1.1] - 2026-12-13 (CN 2027 Correlation & Metering Transparency)

### Added
- **Official CN 2027 Correlation (`IR (EU) 2026/2163`, effective 1 Jan 2027):** Recognises new CN 2027 split codes `73089053` and `73089058` (from CN 2026 `73089059`), flags deprecated `73089059`, and identifies all **12 nitrogen fertiliser CN8 codes** gaining mandatory supplementary customs unit `kg N`.
- **Decoupled Official Price Feed & Audit Metadata:** Exposed `latest_price_period`, `latest_price_eur`, and `cn_2027_correlation_effective_date` on `GET /health`, plus `latest_price_period`, `prices_updated_at_utc`, and `generated_at_utc` in `meta` on every REST and MCP response.
- **Metering & Rate-Limit Headers:** Emits `X-Arriostra-Credits-Cost`, `X-Arriostra-Credits-Remaining`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After` (on `429`), with automatic zero-cost refunds on `400`/`422`/MRTR responses and explicit `401 api_key_expired` handling.
- **Public Beta Quotas:** `100 credits/month` (`1 credit = 1 calculated line`, up to `25 lines/batch`), `20 req/min` and `100 req/day` overall, `50/day` free authenticated scope lookups (`0 credits`), and `10 req/IP/day` unauthenticated scope checks.

---

## [0.1.0] - 2026-12-13 (Initial MVP Definitive Regime)

### Added
- `GET /v1/scope/{code}` covering all 571 Annex I CN8 codes (576 with `IR (EU) 2026/1740` TARIC10 splits), 50-tonne cumulative *de minimis* cliff logic (`Reg (EU) 2025/2083`), and exact EU customs TARIC `Y` document codes.
- `POST /v1/calculate` deterministic `Decimal` engine implementing `IR (EU) 2026/1740` default values and mark-ups, `IR (EU) 2025/2620` SEFA benchmarks, `Decision (EU) 2026/1862` (`CSCF = 1.00`), `IR (EU) 2026/2498` Art. 9 deductions, and 2027-2028 financial and 50% quarterly holding exposure.
- `POST /mcp` stateless Streamable HTTP MCP server (`2026-07-28`) with version negotiation, `Origin` validation, HTTP `202` notifications, and MRTR `input_required` for ambiguous TARIC10 codes.
- RFC 7807 `application/problem+json` error normalisation and `/llms.txt`.
