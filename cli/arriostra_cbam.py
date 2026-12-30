#!/usr/bin/env python3
"""Zero-dependency CLI for the Arriostra EU CBAM Definitive Regime API (MIT).

Uses only the Python 3 standard library. Data attribution (CC BY 4.0):
© European Union, EUR-Lex / European Commission DG TAXUD.
Informational estimates only; not an accredited verifier report (Art. 18 Reg (EU) 2023/956).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://cbam.arriostra.com"
BETA_KEY_URL = "https://arriostra.com/#beta-key"
LEGAL_FOOTER = (
    "\nData (CC BY 4.0): © European Union, EUR-Lex / European Commission DG TAXUD. "
    "Official Journal prevails. Informational estimates only (not an Art. 18 verifier report)."
)


def _request_json(
    method: str,
    url: str,
    *,
    api_key: str | None = None,
    payload: dict[str, Any] | None = None,
    raw_body: bytes | None = None,
    content_type: str | None = None,
    timeout: float = 15.0,
) -> tuple[int, dict[str, Any]]:
    headers = {"Accept": "application/json", "User-Agent": "arriostra-cbam-cli/0.2.0"}
    if api_key:
        headers["X-API-Key"] = api_key
    data: bytes | None = None
    if raw_body is not None:
        if content_type:
            headers["Content-Type"] = content_type
        data = raw_body
    elif payload is not None:
        headers["Content-Type"] = content_type or "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"status": exc.code, "detail": raw or exc.reason}
        return exc.code, parsed


def _print_problem(status: int, body: dict[str, Any]) -> int:
    code = body.get("error", "http_error")
    detail = body.get("detail") or body.get("message") or "Request failed."
    print(f"ERROR HTTP {status} ({code}): {detail}", file=sys.stderr)
    if body.get("beta_key_url"):
        print(f"Free Beta API key: {body['beta_key_url']}", file=sys.stderr)
    if body.get("waitlist_pro_url"):
        print(f"Higher quotas / Production Waitlist: {body['waitlist_pro_url']}", file=sys.stderr)
    return 1


def _cmd_health(args: argparse.Namespace) -> int:
    base = args.base_url.rstrip("/")
    status, body = _request_json("GET", f"{base}/health", timeout=args.timeout)
    if status >= 400:
        return _print_problem(status, body)
    if args.json:
        print(json.dumps(body, indent=2))
        return 0
    print(f"Status:       {body.get('status')}")
    print(f"API Version:  {body.get('api_version')}")
    print(f"Dataset:      {body.get('dataset_version')}")
    print(f"Latest Price: {body.get('latest_price_period')} ({body.get('latest_price_eur')} EUR/tCO2e)")
    print(f"CN 2027 Date: {body.get('cn_2027_correlation_effective_date')}")
    return 0


def _cmd_scope(args: argparse.Namespace) -> int:
    base = args.base_url.rstrip("/")
    params: dict[str, str] = {}
    if args.origin:
        params["origin_country_iso2"] = args.origin.upper()
    if args.ytd is not None:
        params["ytd_net_mass_t"] = str(args.ytd)
    if args.mass is not None:
        params["net_mass_t"] = str(args.mass)
    if args.year is not None:
        params["import_year"] = str(args.year)

    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{base}/v1/scope/{urllib.parse.quote(args.code)}{query}"
    status, body = _request_json("GET", url, api_key=args.api_key or None, timeout=args.timeout)
    if status >= 400:
        return _print_problem(status, body)
    if args.json:
        print(json.dumps(body, indent=2))
        return 0

    d = body.get("data", {})
    dm = d.get("de_minimis_50t") or {}
    meta = body.get("meta", {})
    print(f"Code:           {d.get('normalized_code')} (in_scope={d.get('in_scope')}, annex_i={d.get('annex_i_covered')})")
    if d.get("sector"):
        print(f"Sector / Unit:  {d.get('sector')} ({d.get('quantity_unit')})")
    if d.get("emissions_boundary"):
        print(f"Boundary:       {d.get('emissions_boundary')}")
    if d.get("exemption_reason"):
        print(f"Exemption:      {d.get('exemption_reason')}")
    if dm:
        print(
            f"TARIC Y Code:   {dm.get('recommended_taric_document_code')} "
            f"(cliff_triggered={dm.get('retroactive_full_year_triggered')})"
        )
        if dm.get("note"):
            print(f"De Minimis:     {dm['note']}")
    print(f"CN 2027 Status: {d.get('cn_2027_migration_status')}")
    if d.get("cn_2027_correlated_codes"):
        print(f"Correlated:     {', '.join(d['cn_2027_correlated_codes'])}")
    if d.get("cn_2027_migration_note"):
        print(f"CN 2027 Note:   {d['cn_2027_migration_note']}")
    print(f"Dataset:        {meta.get('dataset_version')}")
    print(LEGAL_FOOTER)
    return 0


def _cmd_calculate(args: argparse.Namespace) -> int:
    if not args.api_key:
        print(
            "ERROR: API key required for 'calculate'. "
            f"Set ARRIOSTRA_API_KEY or pass --api-key. Free Beta key: {BETA_KEY_URL}",
            file=sys.stderr,
        )
        return 2

    has_mass = args.mass is not None
    has_mwh = args.quantity_mwh is not None
    if has_mass == has_mwh:
        print(
            "ERROR: Provide exactly one of --mass (tonnes) or --quantity-mwh (CN 27160000).",
            file=sys.stderr,
        )
        return 2
    if (args.carbon_price_local is None) != (args.currency is None):
        print(
            "ERROR: --carbon-price-local and --currency must be provided together.",
            file=sys.stderr,
        )
        return 2

    payload: dict[str, Any] = {
        "cn_code": args.code,
        "origin_country_iso2": args.origin.upper(),
        "import_period": args.period,
        "method": args.method,
    }
    if has_mass:
        payload["net_mass_t"] = str(args.mass)
    else:
        payload["quantity_mwh"] = str(args.quantity_mwh)
    if args.emission_factor is not None:
        payload["electricity_emission_factor_tco2e_per_mwh"] = str(args.emission_factor)
    if args.ytd is not None:
        payload["ytd_net_mass_t"] = str(args.ytd)
    if args.actual_see is not None:
        payload["actual_see_tco2e_per_t"] = str(args.actual_see)
    if args.carbon_price is not None:
        payload["carbon_price_paid_eur_per_tco2e"] = str(args.carbon_price)
    if args.carbon_price_local is not None and args.currency is not None:
        payload["carbon_price_paid_local_per_tco2e"] = str(args.carbon_price_local)
        payload["carbon_price_currency"] = args.currency.upper()

    base = args.base_url.rstrip("/")
    status, body = _request_json(
        "POST",
        f"{base}/v1/calculate",
        api_key=args.api_key,
        payload=payload,
        timeout=args.timeout,
    )
    if status >= 400:
        return _print_problem(status, body)
    if args.json:
        print(json.dumps(body, indent=2))
        return 0

    d = body.get("data", {})
    fin = d.get("certificates_and_financials", {})
    sc = d.get("scope_and_customs", {})
    dm = sc.get("de_minimis_50t") or {}
    art9 = d.get("article_9_carbon_price_deduction") or {}
    meta = body.get("meta", {})
    qty_label = f"{args.quantity_mwh} MWh" if has_mwh else f"{args.mass} t"
    print(f"Code / Origin:  {sc.get('normalized_code')} / {sc.get('origin_country_iso2')} ({qty_label}, {fin.get('import_period')})")
    if dm:
        print(f"TARIC Y Code:   {dm.get('recommended_taric_document_code')}")
    if art9.get("ecb_fx_rate_per_eur") is not None:
        print(
            f"ECB FX:         {art9.get('original_currency')} -> EUR @ "
            f"{art9.get('ecb_fx_rate_per_eur')} (ref {art9.get('ecb_fx_reference_year')})"
        )
    print(f"Cert Price:     {fin.get('certificate_price_eur')} EUR/tCO2e")
    print(f"Certificates:   {fin.get('certificates_to_surrender')} (unrounded: {fin.get('certificates_unrounded')})")
    print(f"Estimated Cost: {fin.get('estimated_cost_eur')} EUR")
    print(f"Markup Penalty: {fin.get('isolated_markup_penalty_eur')} EUR")
    if fin.get("exempt_from_surrender"):
        print("Exempt:         True (0 certificates payable)")
    projections = (d.get("multi_year_exposure_simulation") or {}).get("projections") or []
    if projections:
        print("Projections:")
        for p in projections:
            print(
                f"  - {p.get('year')}: {p.get('certificates_to_surrender')} certs | "
                f"{p.get('estimated_cost_eur')} EUR"
            )
    print(f"Dataset:        {meta.get('dataset_version')}")
    print(LEGAL_FOOTER)
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    if not args.api_key:
        print(
            "ERROR: API key required for 'validate'. "
            f"Set ARRIOSTRA_API_KEY or pass --api-key. Free Beta key: {BETA_KEY_URL}",
            file=sys.stderr,
        )
        return 2

    if args.xml_file == "-":
        xml_bytes = sys.stdin.buffer.read()
    else:
        try:
            with open(args.xml_file, "rb") as fh:
                xml_bytes = fh.read()
        except OSError as exc:
            print(f"ERROR: Could not read XML file '{args.xml_file}': {exc}", file=sys.stderr)
            return 2

    if not xml_bytes or not xml_bytes.strip():
        print("ERROR: XML input is empty.", file=sys.stderr)
        return 2

    params: dict[str, str] = {"schema_profile": args.profile}
    if args.no_taxud_patches:
        params["apply_taxud_patches"] = "false"
    if args.no_semantic_checks:
        params["run_semantic_checks"] = "false"
    if args.max_errors is not None:
        params["max_errors"] = str(args.max_errors)

    base = args.base_url.rstrip("/")
    url = f"{base}/v1/validate-declaration?{urllib.parse.urlencode(params)}"
    status, body = _request_json(
        "POST",
        url,
        api_key=args.api_key,
        raw_body=xml_bytes,
        content_type="application/xml",
        timeout=args.timeout,
    )
    if status >= 400:
        return _print_problem(status, body)
    if args.json:
        print(json.dumps(body, indent=2))
        return 0

    d = body.get("data", {})
    meta = body.get("meta", {})
    profile = d.get("schema_profile") or {}
    profile_id = profile.get("profile_id") if isinstance(profile, dict) else profile
    stats = d.get("stats") or {}
    err_count = int(stats.get("xsd_error_count", 0)) + int(stats.get("semantic_error_count", 0))
    warn_count = int(stats.get("semantic_warning_count", 0))
    print(f"Valid:          {d.get('valid')}")
    print(f"Profile:        {profile_id}")
    print(f"XSD Valid:      {d.get('xsd_valid')}")
    print(f"Semantic Valid: {d.get('semantic_valid')}")
    print(f"Errors / Warns: {err_count} / {warn_count}")
    diagnostics = list(d.get("diagnostics") or [])
    for item in diagnostics[:10]:
        sev = item.get("severity", "error")
        code = item.get("code", "issue")
        xpath = item.get("xpath") or item.get("path") or "/"
        msg = item.get("message") or ""
        print(f"  [{sev}] {code} @ {xpath}: {msg}")
    print(f"Dataset:        {meta.get('dataset_version')}")
    print(LEGAL_FOOTER)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arriostra-cbam",
        description="Zero-dependency CLI for the Arriostra EU CBAM Definitive Regime API.",
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("ARRIOSTRA_BASE_URL", DEFAULT_BASE_URL),
        help=f"API base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("ARRIOSTRA_API_KEY", ""),
        help="Optional API key for scope; required for calculate and validate (env: ARRIOSTRA_API_KEY)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="HTTP timeout in seconds (default: 15)",
    )
    parser.add_argument("--json", action="store_true", help="Output raw JSON response")

    sub = parser.add_subparsers(dest="command", required=True)

    p_health = sub.add_parser("health", help="Check API health and latest DG TAXUD price")
    p_health.set_defaults(func=_cmd_health)

    p_scope = sub.add_parser("scope", help="Check Annex I scope, CN 2027, and TARIC Y code")
    p_scope.add_argument("code", help="4-10 digit CN or TARIC code (e.g. 73089059)")
    p_scope.add_argument("--origin", help="ISO-2 origin country code (e.g. TR, EG, CN)")
    p_scope.add_argument("--ytd", help="Prior cumulative YTD net mass in tonnes")
    p_scope.add_argument("--mass", help="Current shipment net mass in tonnes")
    p_scope.add_argument("--year", type=int, help="Calendar year of import (2026-2034)")
    p_scope.set_defaults(func=_cmd_scope)

    p_calc = sub.add_parser("calculate", help="Calculate EU CBAM certificate liability")
    p_calc.add_argument("code", help="8-digit CN or 10-digit TARIC code")
    p_calc.add_argument("--origin", required=True, help="ISO-2 origin country code (e.g. TR)")
    p_calc.add_argument("--mass", default=None, help="Net mass in tonnes (mutually exclusive with --quantity-mwh)")
    p_calc.add_argument("--quantity-mwh", default=None, help="Electricity quantity in MWh (CN 27160000)")
    p_calc.add_argument(
        "--emission-factor",
        default=None,
        help="User-supplied electricity emission factor (tCO2e/MWh) for CN 27160000",
    )
    p_calc.add_argument("--period", required=True, help="Statutory period (e.g. 2026-Q3 or 2027-W01)")
    p_calc.add_argument("--ytd", help="Prior cumulative YTD net mass in tonnes")
    p_calc.add_argument(
        "--method",
        choices=("default_values", "actual_emissions"),
        default="default_values",
        help="Calculation method (default: default_values)",
    )
    p_calc.add_argument("--actual-see", help="Verified actual SEE (actual_emissions only)")
    p_calc.add_argument("--carbon-price", help="Verified Art. 9 carbon price paid EUR/tCO2e")
    p_calc.add_argument(
        "--carbon-price-local",
        default=None,
        help="Verified Art. 9 carbon price paid in local currency (converted via ECB annual FX)",
    )
    p_calc.add_argument(
        "--currency",
        default=None,
        help="ISO 4217 currency code for --carbon-price-local (e.g. GBP, USD, TRY)",
    )
    p_calc.set_defaults(func=_cmd_calculate)

    p_val = sub.add_parser("validate", help="Pre-flight validate an EU CBAM XML declaration")
    p_val.add_argument("xml_file", help="Path to XML declaration file (or '-' to read from stdin)")
    p_val.add_argument(
        "--profile",
        choices=("transitional_qreport_v18_30", "definitive_annual_v1"),
        default="transitional_qreport_v18_30",
        help="Target DG TAXUD XSD schema profile (default: transitional_qreport_v18_30)",
    )
    p_val.add_argument(
        "--no-taxud-patches",
        action="store_true",
        help="Disable official TAXUD XSD compatibility patches",
    )
    p_val.add_argument(
        "--no-semantic-checks",
        action="store_true",
        help="Skip Layer 2 EU CBAM semantic validation rules",
    )
    p_val.add_argument("--max-errors", type=int, default=None, help="Maximum issues to return")
    p_val.set_defaults(func=_cmd_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
