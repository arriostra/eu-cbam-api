# n8n Workflow Templates - Arriostra EU CBAM

Importable [n8n](https://n8n.io/) workflow templates for the **Arriostra EU CBAM Definitive Regime API & Stateless MCP Server** (`https://cbam.arriostra.com`). All workflows use `executionOrder: "v1"`, ship with `active: false`, follow n8n Creator Hub sticky-note conventions (`How it works`, `Setup`, `Customization` + section notes), and contain **zero hardcoded API keys or secrets**.

## Workflows

| File | Auth Required | What It Does |
| :--- | :---: | :--- |
| [`cbam-scope-cn2027-checker.json`](./cbam-scope-cn2027-checker.json) | **None** (`10 req/day/IP`) | Checks CN8/TARIC10 codes against EU CBAM Annex I, flags **CN 2027** splits (`73089059 -> 73089053 / 73089058`), mandatory **`kg N`** fertiliser units (`28141000`, etc.), 50 t *de minimis* cliff triggers (`Y137 -> Y128`), TARIC10 disambiguation, and excluded sectors (electricity/hydrogen). Omits blank optional query parameters and includes a robust RFC 9457 error parser. |
| [`cbam-batch-liability-ledger.json`](./cbam-batch-liability-ledger.json) | **Free Beta Key** (`100 cr/mo`) | Builds and sends an atomic `POST /v1/calculate/batch` request (up to 25 lines in Public Beta; accepts wrapped `lines[]` or individual **Google Sheets** rows directly and forwards `v0.2.0` optional fields such as `actual_emissions`, `precursors[]`, Art. 9 ECB FX, and electricity MWh BYO). Summarizes statutory portfolio-level rounded certificates, EUR cost, isolated mark-up penalty, and per-year 50 t *de minimis* exposure with an `Approaching 50t Cliff?` alert branch and RFC 9457 error parser. |
| [`cbam-ai-mcp-triage-agent.json`](./cbam-ai-mcp-triage-agent.json) | **None** for scope, **Beta Key** for liability / XML | Connects an n8n AI Agent to `https://cbam.arriostra.com/mcp` (`streamable-http`, `com.arriostra/cbam`) with `cbam_check_scope_and_taric`, `cbam_calculate_liability`, and `cbam_validate_xml_preflight` (hardened XML/XSD parsing against bundled official DG TAXUD profiles with no external network lookups; `5 cr/XML`, `0 credits` on XML security/syntax errors, plan limit exceeded, or `schema_not_yet_published`; max `480,000` chars over MCP, use REST `POST /v1/validate-declaration` for `2-10 MiB`). Swap the placeholder chat model credential for OpenAI, Gemini, Anthropic, or Ollama. |

## How to Import

1. Open your n8n instance (`http://localhost:5678` for local testing).
2. Go to **Workflows > Add workflow > Menu (`...`) > Import from File**.
3. Select any `.json` file from this folder.
4. Click **Execute workflow** (or **Open chat** on the MCP Triage Agent).
5. For the **Batch Liability Ledger** (or `cbam_calculate_liability` / `cbam_validate_xml_preflight` in the MCP Agent, or `50 req/day` scope checks):
   - Request a free Public Beta API key at [`https://arriostra.com/#beta-key`](https://arriostra.com/#beta-key).
   - Create an n8n **Header Auth** credential with **Name:** `X-API-Key` and **Value:** `<your_api_key>` (or use **Bearer Auth** with `Authorization: Bearer <your_api_key>`).
   - Select that credential on the HTTP Request / MCP Client Tool node.

## Attribution & Non-Binding Disclaimer

- **Data Attribution ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)):** © European Union, EUR-Lex / European Commission DG TAXUD. Official spreadsheets have been normalised and indexed for deterministic API delivery; the Official Journal of the European Union always prevails. Arriostra is an independent service and is not affiliated with, endorsed by, or sponsored by the European Commission or DG TAXUD.
- **Non-Binding Disclaimer:** Informational arithmetic estimates only. Not an accredited verifier report under Art. 18 Reg (EU) 2023/956, independent carbon-price certification under IR (EU) 2026/2498, customs representation, tax advice, or legal counsel.
- **Zero PII:** Do not send personal data in API, batch, or AI chat prompts.
