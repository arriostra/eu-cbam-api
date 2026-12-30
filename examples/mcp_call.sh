#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${ARRIOSTRA_BASE_URL:-https://cbam.arriostra.com}"
API_KEY="${ARRIOSTRA_API_KEY:-}"

echo "==> 1. MCP tools/list (public discovery)"
curl -sS -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | jq '.result.tools[].name'

echo "==> 2. MCP tools/call cbam_calculate_liability"
if [[ -z "${API_KEY}" && "${BASE_URL}" != http://localhost* && "${BASE_URL}" != http://127.0.0.1* ]]; then
  echo "Set ARRIOSTRA_API_KEY before calling tools/call on ${BASE_URL}/mcp." >&2
  echo "Request a free Beta API key at https://arriostra.com/#beta-key" >&2
  exit 1
fi
AUTH_HEADER=()
if [[ -n "${API_KEY}" ]]; then
  AUTH_HEADER=(-H "Authorization: Bearer ${API_KEY}")
fi

curl -sS -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  "${AUTH_HEADER[@]}" \
  -d '{
    "jsonrpc": "2.0",
    "id": "calc-1",
    "method": "tools/call",
    "params": {
      "name": "cbam_calculate_liability",
      "arguments": {
        "cn_code": "72071114",
        "origin_country_iso2": "TR",
        "net_mass_t": "100",
        "import_period": "2026-Q3"
      }
    }
  }' | jq '.result.structuredContent.data.certificates_and_financials'
