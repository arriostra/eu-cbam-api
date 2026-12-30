#!/usr/bin/env python3
"""Minimal zero-dependency Python 3 client for Arriostra EU CBAM API."""

from __future__ import annotations

import json
import os
import sys
import urllib.request

BASE_URL = os.environ.get("ARRIOSTRA_BASE_URL", "https://cbam.arriostra.com").rstrip("/")
if not BASE_URL.startswith(("https://", "http://")):
    raise ValueError("ARRIOSTRA_BASE_URL must start with https:// or http://")
API_KEY = os.environ.get("ARRIOSTRA_API_KEY", "").strip()


def calculate_cbam(
    cn_code: str,
    origin: str,
    net_mass_t: str,
    period: str = "2026-Q3",
    *,
    method: str = "default_values",
    actual_see_tco2e_per_t: str | None = None,
    carbon_price_paid_eur_per_tco2e: str | None = None,
) -> dict:
    body: dict[str, str] = {
        "cn_code": cn_code,
        "origin_country_iso2": origin,
        "net_mass_t": net_mass_t,
        "import_period": period,
        "method": method,
    }
    if actual_see_tco2e_per_t is not None:
        body["actual_see_tco2e_per_t"] = actual_see_tco2e_per_t
    if carbon_price_paid_eur_per_tco2e is not None:
        body["carbon_price_paid_eur_per_tco2e"] = carbon_price_paid_eur_per_tco2e

    payload = json.dumps(body).encode("utf-8")

    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"

    req = urllib.request.Request(
        f"{BASE_URL}/v1/calculate",
        data=payload,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


if __name__ == "__main__":
    if not API_KEY and not BASE_URL.startswith(("http://localhost", "http://127.0.0.1")):
        print(
            "Set ARRIOSTRA_API_KEY before calling https://cbam.arriostra.com/v1/calculate.\n"
            "Request a free Beta API key at https://arriostra.com/#beta-key",
            file=sys.stderr,
        )
        raise SystemExit(1)
    result = calculate_cbam("72071114", "TR", "100", "2026-Q3")
    print(json.dumps(result["data"]["certificates_and_financials"], indent=2))
