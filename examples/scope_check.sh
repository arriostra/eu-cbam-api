#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${ARRIOSTRA_BASE_URL:-https://cbam.arriostra.com}"

curl -sS "${BASE_URL}/v1/scope/72071114?origin_country_iso2=TR&ytd_net_mass_t=60" | jq .
