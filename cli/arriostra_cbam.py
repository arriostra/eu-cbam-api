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
    timeout: float = 15.0,
) -> tuple[int, dict[str, Any]]:
    headers = {"Accept": "application/json", "User-Agent": "arriostra-cbam-cli/0.1.8"}
    if api_key:
        headers["X-API-Key"] = api_key
    data: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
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

    payload: dict[str, Any] = {
        "cn_code": args.code,
        "origin_country_iso2": args.origin.upper(),
        "net_mass_t": str(args.mass),
        "import_period": args.period,
        "method": args.method,
    }
    if args.ytd is not None:
        payload["ytd_net_mass_t"] = str(args.ytd)
    if args.actual_see is not None:
        payload["actual_see_tco2e_per_t"] = str(args.actual_see)
    if args.carbon_price is not None:
        payload["carbon_price_paid_eur_per_tco2e"] = str(args.carbon_price)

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
    meta = body.get("meta", {})
    print(f"Code / Origin:  {sc.get('normalized_code')} / {sc.get('origin_country_iso2')} ({args.mass} t, {fin.get('import_period')})")
    if dm:
        print(f"TARIC Y Code:   {dm.get('recommended_taric_document_code')}")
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
        help="Optional API key for scope; required for calculate (env: ARRIOSTRA_API_KEY)",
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
    p_calc.add_argument("--mass", required=True, help="Net mass in tonnes")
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
    p_calc.set_defaults(func=_cmd_calculate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
