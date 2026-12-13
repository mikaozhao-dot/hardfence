# n8n MCP Token Benchmark (`czlonkowski/n8n-mcp`): Workflow Graph Schemas, 46 Enums & Cutting 13,530 Tokens by 97.1%

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/n8n.md) | [Benchmark Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Automating workflow creation, node discovery, template search, and execution debugging via `czlonkowski/n8n-mcp` turns an AI coding assistant into a capable n8n orchestrator—but modeling directed node graphs inside JSON Schema comes with a steep structural tax. In a **Public Repo Schema Extraction** of `n8n-mcp@2.106.0`, **29 tools** consume **13,530 tokens per turn** (`467` tokens per tool on average) before a single workflow is inspected.

Because **75.2%** (`10,179` tokens) of that schema sits inside nested `inputSchema` trees and `46` enums rather than disposable prose, schema minification alone only lowers the bill by **33.6%** (`13,530` → `8,989` tokens). Folding `czlonkowski/n8n-mcp` behind `hardfence mcp-diet` compresses the standing Turn-1 footprint to **387 tokens/turn** (**-97.1%**).

---

## Measurement Provenance & Quantitative Summary

| Metric | Extracted Value | Evidence & Methodology Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Public Repo Schema Extraction** | Static extraction from published repository & npm build artifacts |
| **Target Repository** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp` (`commit 12fa823e7c5053fb3d739394ac2cb81400688846`, `n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`) |
| **Exposed Tools** | `29` | Combined node-catalog discovery, template search, datatable & workflow manager tools |
| **Raw Upfront Schema Tokens** | `13,530` tok/turn | `2,800` top-level `description` + `10,179` `inputSchema` (75.2%) across `236` properties |
| **Average Tokens / Tool** | `467` tok | Driven by workflow graph ASTs and `46` enums (`213` total enum values) |
| **Minified Schema Tokens** | `8,989` tok/turn | Only `-33.6%` via `minify_tool_schema()` because structural enums & graphs dominate |
| **Folded Tokens (`mcp-diet`)** | **`387`** tok/turn | **97.1% reduction** via `mcp_discover` + `mcp_invoke` micro-kernel |
| **Primary Bloat Drivers** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Depth-7 `nodes[]`/`connections{}` schemas + 13-action datatable enum |

---

## Why `czlonkowski/n8n-mcp` Consumes 13,530 Tokens Upfront (Layer 1 Analysis)

Inspecting `dist/mcp/tools.js` and `tools-n8n-manager.js` shows why n8n automation schemas resist naive text trimming:

1. **Workflow graph & datatable schemas (`Deep schemas`, `10,179` `inputSchema` tokens):**
   - `n8n_create_workflow` (`845` raw / `646` minified tokens) reaches **JSON depth `7`** with **33 properties** defining `nodes[]`, `connections{}`, and workflow execution `settings` enums.
   - `n8n_manage_datatable` (`987` raw / `708` minified tokens) also reaches **depth `7`**, packing `21` properties, typed column enums, and a **13-action `action` enum** (`createTable`, `listTables`, `getTable`, `updateTable`, `deleteTable`, `getRows`, `insertRows`, `updateRows`, `upsertRows`, `deleteRows`, and more).
   - `n8n_test_workflow` (`995` raw / `561` minified tokens) adds `16` properties and `4` enums (`14` values) for webhook, chat, and form trigger simulations.
2. **46 enums totaling 213 enum values (`Redundant enums`):** Even read-only search tools are enum-heavy—`search_templates` (`792` tokens) embeds `4` enums totaling **27 values** (`searchMode`, `fields`, `task`, `complexity`), while `n8n_workflow_versions` (`846` tokens) embeds a `981`-character 6-mode description (`list`, `get`, `rollback`, `delete`, `prune`, `diff`).
3. **Why minification stops at -33.6%:** Stripping narrative descriptions trims `13,530 → 8,989` tokens, leaving nearly `9,000` tokens of unavoidable graph structure and enum values. Only lazy folding (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, or `defer_loading`) drops Turn-1 overhead below `400` tokens.

### Top 5 Heaviest Tools in `czlonkowski/n8n-mcp`

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Bloat Driver |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` properties + `4` trigger/mode enums (`14` values) |
| `n8n_manage_datatable` | `987` | `708` | Depth `7`, `21` properties, **13-action enum** + typed column definitions |
| `n8n_workflow_versions` | `846` | `452` | `981`-char 6-mode (`list`/`get`/`rollback`/`delete`/`prune`/`diff`) description |
| `n8n_create_workflow` | `845` | `646` | Depth-`7` workflow graph (`nodes[]`, `connections{}`, `settings` enums across `33` props) |
| `search_templates` | `792` | `592` | `4` enums totaling `27` values (`searchMode`, `fields`, `task`, `complexity`) |

---

## Layer 2 Cost Risk: 20–80KB Node Graph Dumps & Execution Traces

For n8n agents, **Layer 2 (`tools/call` response payloads)** is often an even bigger token multiplier than Layer 1:

- **Unfiltered full workflow & template graphs (`n8n_get_workflow`, `get_template`):** Neither `n8n_get_workflow` nor `get_template` provides `limit` or `fields` projection parameters in its schema. Fetching a single 30-node production workflow or community template returns the **entire node JSON graph**—every node's `parameters`, credential references, sticky-note markdown, canvas coordinates, and `typeVersions`—routinely generating **20KB–80KB of JSON** in one call, which is then replayed across every subsequent editing turn.
- **Unbounded execution & node metadata payloads (`n8n_executions`, `get_node`, `n8n_manage_datatable`):** Calling `n8n_executions` without strict item caps can return full per-node input/output JSON from failed runs; `get_node` dumps huge property catalogs unless `detail` and `maxPropertyResults` are constrained; `n8n_manage_datatable(action="getRows")` can dump large datatable row arrays.

### Practical Layer 2 Mitigations for n8n MCP

1. **Prefer incremental diff updates (`n8n_update_partial_workflow`):** Read a workflow sparingly and apply targeted patch operations with `n8n_update_partial_workflow` instead of repeatedly fetching and rewriting full workflow JSON graphs.
2. **Enforce strict limits on diagnostics & tables:** Pass `limit`, `itemsLimit`, and `errorItemsLimit` on `n8n_executions`; restrict `detail` and `maxPropertyResults` on `get_node`; pass narrow `fields` + `limit` on `search_templates`; and use `returnType="id"` or `"count"` with `limit`/`cursor` on `n8n_manage_datatable`.
3. **Protect transcripts with `16KB` truncation or **Terse**:** Wrapping `czlonkowski/n8n-mcp` behind `hardfence mcp-diet` drops Turn 1 to `387` tokens (`-97.1%`) and triggers a deterministic `>16KB` safety truncation if an unexpected `n8n_get_workflow` dump arrives; if you frequently inspect multi-row datatables or execution arrays intact, stack **Terse** for lossless structural compression.

---

## 6 MCP Token-Reduction Tools Compared for n8n Workflows

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero extra local middleware for pure Claude Code workflow building |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront reduction | Rust core; Python / TS / Rust CLI + HTTP | Strong option if connecting to remote HTTP n8n MCP endpoints (`--shrinkfit` >20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local daemon + Web UI | BM25 lazy discovery + TPA quarantine when combining n8n with community MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + Web GUI | Isolates `"Automation Ops"` from coding workspaces via GUI (still `13.5k` inside workspace) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40%–80%+ on verbose JSON (59.1% GitHub API) | Python `terse-mcp` transparent proxy | Deduplicates repetitive `n8n_executions` & `n8n_manage_datatable` JSON arrays losslessly |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **97.1%** on n8n (`13,530 → 387`); **99.6%** on 5-server baseline (`193` tools, `99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps | Collapses `13,530` tok (`29` tools) to `387` tok + `>16KB` cap & offline `token-autopsy` |

### Honest Architectural Tradeoffs for `hardfence` on n8n

- **Local `stdio` only (no Web GUI or remote HTTP proxy):** `hardfence mcp-diet` requires Python `3.11+` and targets local `stdio` servers (`npx -y n8n-mcp`); if your n8n MCP server runs remotely behind Streamable HTTP / SSE auth, use **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, or **MetaMCP**.
- **`>16KB` truncation can slice large workflow JSON:** If your workflow legitimately needs a 40KB `n8n_get_workflow` node graph in context, `hardfence`'s `16KB` hard truncation rail will clip it with a hint—in that scenario, combine a Layer 1 folder with **Terse** or fetch targeted sub-workflows / `n8n_update_partial_workflow`.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Measure n8n-mcp alongside your CRM, CMS, and database servers (offline)
uvx hardfence mcp-audit

# 2. Check 7-day transcripts for 20-80KB n8n_get_workflow graph replays
uvx hardfence autopsy --days 7
```

- **Cross-system automation stack:** Mounting `czlonkowski/n8n-mcp` (`13,530` tok) together with [Home Assistant MCP](./home-assistant.md) (`88,301` tok), [HubSpot MCP](./hubspot.md) (`11,753` tok), and [Stripe MCP](./stripe.md) (`6,357` tok) totals **`119,941` raw tokens** across `159` tools—folding the whole stack behind `mcp-diet` cuts Turn-1 schemas to **387 tokens/turn**.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `czlonkowski/n8n-mcp` consume 13,530 tokens across only 29 tools?
Because **75.2%** (`10,179` tokens) lives inside deeply nested `inputSchema` workflow/datatable graphs (`nodes[]`, `connections{}` up to depth `7`) and **`46` enums totaling `213` values** across tools like `n8n_test_workflow`, `n8n_manage_datatable`, and `n8n_create_workflow`.

### 2. Why doesn't stripping tool descriptions solve `n8n-mcp`'s schema cost?
Even after removing narrative prose, `minify_tool_schema()` still leaves **`8,989` tokens** (-33.6%) of structural JSON graph schemas and enum lists. Folding behind `mcp-diet` (`387` tokens, **-97.1%**) removes those unused schemas from Turn 1 altogether.

### 3. Why does `n8n_get_workflow` cause giant token spikes mid-session?
`n8n_get_workflow` and `get_template` have no `fields` or `limit` parameters in their schemas—fetching a multi-branch workflow dumps the entire `20KB–80KB` node graph JSON into context, which is then re-sent on every subsequent turn. Prefer `n8n_update_partial_workflow` for edits.

### 4. Which tool combination works best if I edit large n8n workflows and inspect execution logs?
Fold Layer 1 with `hardfence mcp-diet`, **Atlassian `mcp-compressor`**, or Anthropic `defer_loading` to eliminate the `13,530`-token cold-start tax, and pass strict `limit` / `itemsLimit` / `detail` bounds (or layer **Terse** on top) when querying execution runs or datatables.

---

## Related Benchmarks & Navigation

- [Benchmark Index (English)](../index.md)
- [50 MCP Tools Master Token Benchmark Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Tools: [Home Assistant MCP](./home-assistant.md) | [HubSpot MCP](./hubspot.md) | [Stripe MCP](./stripe.md) | [Shopify Dev MCP](./shopify.md)
