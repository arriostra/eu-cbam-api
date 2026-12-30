/**
 * Zero-dependency Node 20+ / TypeScript example for the Arriostra EU CBAM API.
 *
 * 1. Open CN 2027 scope check (no API key required):
 *      node examples/scope_and_calculate.ts
 * 2. Optional authenticated liability calculation (1 credit):
 *      ARRIOSTRA_API_KEY="arr_beta_..." node examples/scope_and_calculate.ts
 *
 * Data attribution (CC BY 4.0): European Union, EUR-Lex / European Commission DG TAXUD.
 * Informational estimates only (not an Art. 18 Reg (EU) 2023/956 verifier report).
 */

const BASE_URL = "https://cbam.arriostra.com";

async function checkScopeCn2027(code: string, importYear: number): Promise<void> {
  const url = `${BASE_URL}/v1/scope/${encodeURIComponent(code)}?import_year=${importYear}`;
  const res = await fetch(url, { headers: { Accept: "application/json" } });
  const body = (await res.json()) as Record<string, unknown>;
  if (!res.ok) {
    throw new Error(`Scope check failed (${res.status}): ${JSON.stringify(body)}`);
  }
  const data = body.data as Record<string, unknown>;
  console.log("Scope check:", {
    cn8_code: data.cn8_code,
    in_scope: data.in_scope,
    sector: data.sector,
    cn_2027_migration_status: data.cn_2027_migration_status,
    cn_2027_correlated_codes: data.cn_2027_correlated_codes,
  });
}

async function calculateLiability(apiKey: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/v1/calculate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      "X-API-Key": apiKey,
    },
    body: JSON.stringify({
      cn_code: "72071114",
      origin_country_iso2: "TR",
      net_mass_t: "100",
      import_period: "2026-Q3",
      method: "default_values",
    }),
  });
  const body = (await res.json()) as Record<string, unknown>;
  if (!res.ok) {
    throw new Error(`Calculate failed (${res.status}): ${JSON.stringify(body)}`);
  }
  const fin = (body.data as Record<string, unknown>).certificates_and_financials as Record<
    string,
    unknown
  >;
  console.log("Liability calculation:", {
    certificates_to_surrender: fin.certificates_to_surrender,
    estimated_cost_eur: fin.estimated_cost_eur,
    isolated_markup_penalty_eur: fin.isolated_markup_penalty_eur,
    credits_remaining: res.headers.get("X-Arriostra-Credits-Remaining"),
  });
}

async function main(): Promise<void> {
  await checkScopeCn2027("73089059", 2027);
  const apiKey = process.env.ARRIOSTRA_API_KEY?.trim();
  if (apiKey) {
    await calculateLiability(apiKey);
  } else {
    console.log("Tip: set ARRIOSTRA_API_KEY to also run POST /v1/calculate.");
  }
}

main().catch((err: unknown) => {
  console.error(err);
  process.exit(1);
});
