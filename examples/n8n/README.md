# n8n Workflow Templates - Arriostra EU CBAM

Importable [n8n](https://n8n.io/) workflow templates for the **Arriostra EU CBAM Definitive Regime API & Stateless MCP Server** (`https://cbam.arriostra.com`). All workflows use `executionOrder: "v1"`, ship with `active: false`, and contain **zero hardcoded API keys or secrets**.

## Workflows

| File | Auth Required | What It Does |
| :--- | :---: | :--- |
| [`cbam-scope-cn2027-checker.json`](./cbam-scope-cn2027-checker.json) | **None** (`10 req/day/IP`) | Checks CN8/TARIC10 codes against EU CBAM Annex I, flags **CN 2027** splits (`73089059 -> 73089053 / 73089058`), flags mandatory **`kg N`** fertiliser units (`28141000`, etc.), and detects 50 t *de minimis* cliff triggers (`Y137` -> `Y128`). Ready to connect to Telegram/Slack/Email. |
| [`cbam-batch-liability-ledger.json`](./cbam-batch-liability-ledger.json) | **Free Beta Key** (`100 cr/mo`) | Builds and sends an atomic `POST /v1/calculate/batch` request (up to 25 lines in Public Beta), summarizes certificates to surrender, EUR cost, isolated mark-up penalty, and routes through an `Approaching 50t Cliff?` alert branch ready for Slack/Email/Telegram. Includes RFC 9457 error handling branch. |
| [`cbam-ai-mcp-triage-agent.json`](./cbam-ai-mcp-triage-agent.json) | **None** for scope, **Beta Key** for liability / XML | Connects an n8n AI Agent to `https://cbam.arriostra.com/mcp` (`streamable-http`, `com.arriostra/cbam`) with `cbam_check_scope_and_taric`, `cbam_calculate_liability`, and `cbam_validate_xml_preflight`. Swap the placeholder chat model credential for OpenAI, Gemini, Anthropic, or Ollama. |

## How to Import

1. Open your n8n instance (`http://localhost:5678` for local testing).
2. Go to **Workflows > Add workflow > Menu (`...`) > Import from File**.
3. Select any `.json` file from this folder.
4. For the **Batch Liability Ledger** (or `cbam_calculate_liability` / `cbam_validate_xml_preflight` in the MCP Agent):
   - Request a free Public Beta API key at [`https://arriostra.com/#beta-key`](https://arriostra.com/#beta-key).
   - Create an n8n **Header Auth** credential with **Name:** `X-API-Key` and **Value:** `<your_api_key>`.
   - Select that credential on the HTTP Request / MCP Client Tool node.

## Attribution & Non-Binding Disclaimer

- **Data Attribution ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)):** © European Union, EUR-Lex / European Commission DG TAXUD. Official spreadsheets have been normalised and indexed for deterministic API delivery; the Official Journal of the European Union always prevails. Arriostra is an independent service and is not affiliated with, endorsed by, or sponsored by the European Commission or DG TAXUD.
- **Non-Binding Disclaimer:** Informational arithmetic estimates only. Not an accredited verifier report under Art. 18 Reg (EU) 2023/956, independent carbon-price certification under IR (EU) 2026/2498, customs representation, tax advice, or legal counsel.
- **Zero PII:** Do not send personal data in API, batch, or AI chat prompts.
