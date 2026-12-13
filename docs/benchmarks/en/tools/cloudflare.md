[简体中文](../../zh-CN/tools/cloudflare.md) | [All 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token Consumption Benchmark: 172 Tools, Schema-Driven Bloat & Code Mode Evolution

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links. `hardfence` is strictly `stdio`-only today (no Web GUI, remote Streamable HTTP, or OAuth proxy), requires Python `>=3.11`, and enforces a hard `16KB` (`16,384` bytes) response truncation cap rather than lossless JSON serialization. All schema footprints can be audited offline via `uvx hardfence mcp-audit`.

> **Data Source Boundary — Public Repo Schema Extraction (`public_repo_extracted`):** Because live Cloudflare MCP workers require account tokens and remote OAuth sessions, all metrics in this benchmark were extracted directly from the upstream [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) repository at commit `a21972e219289337731a066befb5c66886b9ce7b` (`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`) and calculated with `hardfence`'s deterministic token estimator: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Executive Summary & Benchmark Snapshot

Aggregated across all domain workers in [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare), the full Cloudflare suite exposes **172 tools** spanning Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL, and URL Scanner.

That **172-tool catalog burns `55,112` raw tokens per turn** (an average of **`320` tokens per tool**)—exceeding both **Cursor's 40-tool cap (4.3×)** and **OpenAI/VS Code's 128-tool limit (1.34×)**. Crucially, Cloudflare's bloat is **not** primarily caused by chatty docstrings: `get_http_data` has only a **29-character** description yet consumes **`1,496` raw tokens** because of deep nested array schemas, **584 enum items** across the catalog (up to `47` entries in a single enum), and duplicated Zod-generated schema metadata.

| Metric | Value | Notes |
|---|---:|---|
| **Measurement Tier** | `Public Repo Schema Extraction` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **Exposed Tools (`tools/list`)** | `172` | Aggregated across all domain worker apps + shared tools |
| **Raw Upfront Schema Tax** | `55,112` tok/turn | Breaks 40-tool (Cursor) and 128-tool (OpenAI / VS Code) caps |
| **Average Tokens / Tool** | `320` tok | Driven by nested arrays, 584 enum items & duplicated root descriptions |
| **Minified Schema Tokens** | `30,560` tok | `-44.5%`, yet still leaves 172 tools & >30k tok/turn |
| **Folded Proxy Tokens (`hardfence mcp-diet`)** | `387` tok/turn | `mcp_discover` + `mcp_invoke` fixed microkernel (**`-99.3%`**) |
| **Detected Bloat Tags** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Even 29-char descriptions hit ~1,500 tokens |

For workstation context, our 5-server local reference testbed (`davinci-resolve` `37`/`39,780`, `libtv` `70`/`38,413`, `chrome-devtools` `33`/`9,165`, `editroom` `44`/`8,502`, `gbrain` `9`/`3,471`) totaled **`193` tools = `99,331` tokens/turn** before folding to **`387` tokens/turn (`-99.6%`)**. The full `cloudflare/mcp-server-cloudflare` suite alone costs more than half of that 5-server stack—and notably, Cloudflare itself acknowledged this scaling wall by introducing a newer [`cloudflare/mcp`](https://github.com/cloudflare/mcp) server that collapses API access into a **2-tool Code Mode facade**.

---

## Architecture, Code Mode Context & `top_heavy_tools` Breakdown

The top five heaviest tools in `cloudflare/mcp-server-cloudflare` show why short descriptions no longer guarantee lightweight schemas:

| Tool Name | Raw Tokens | Minified Tokens | Minification Delta | Description Length | Primary Bloat Mechanism |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1,997` | `745` | `-62.7%` | `1,597` chars | ClickHouse-style JSON query examples + deep `query` schema |
| `get_bots_data` | `1,506` | `694` | `-53.9%` | `148` chars | 13 nested filter arrays (`bot*`, `asn`, `dimension`) + large enums |
| `get_http_data` | `1,496` | `558` | `-62.7%` | **`29` chars** | Deep array/object parameter tree + enum lists across 9 properties |
| `get_netflows_data` | `1,477` | `503` | `-65.9%` | `151` chars | 11 nested Radar parameters (`product`, `normalization`, `dimension`, etc.) |
| `observability_keys` | `1,385` | `486` | `-64.9%` | `344` chars | Nested `keysQuery` object + filter/keyset enum definitions |

Inspecting the extracted TypeScript/Zod schemas reveals four concrete bloat drivers:

1. **Structural Schema Bloat Without Verbose Prose**: `get_http_data` proves that concise tool summaries don't save tokens when parameter trees are deep. With just a `29`-character description, its 9 array-and-enum properties (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`) inflate the definition to `1,496` raw tokens (`558` minified). Across the catalog, enums contribute **`584` enum items** (with a maximum single enum length of **`47`**), and Radar endpoints repeatedly copy identical positional parameter descriptions across 17–34 tools.
2. **46 Duplicated Root `inputSchema.description` Strings**: In **46 out of 172 tools** (such as `auditlogs_by_account_id`, `search`, and `ai_search`), the root `inputSchema.description` verbatim duplicates the description of the final property (for example, `"Pagination cursor for fetching the next set of results."` or `"Query to search for. Can be a URL, a title, or a snippet."`), paying twice for identical text inside the same JSON object.
3. **Hard Tool-Count Caps & Minification Limits**: Running `minify_tool_schema()` cuts `55,112 → 30,560` tokens (`-44.5%`), yet still leaves **172 tools** in `tools/list` and **>30,500 tokens/turn** on every Turn 1. Neither Cursor (`40` tools) nor OpenAI/VS Code (`128` tools) can even register the full unsplit suite without a discovery proxy, per-worker splitting, or Cloudflare's newer 2-tool Code Mode server.
4. **Why `cloudflare/mcp` Moved to 2-Tool Code Mode**: Cloudflare's newer `cloudflare/mcp` architecture converges on the exact same insight as Layer 1 proxy folding: expose a tiny fixed tool surface (`search` + `execute` in Code Mode, analogous to `mcp_discover` + `mcp_invoke` at `387` tokens/turn) instead of dumping 172 endpoint schemas into every prompt prefix.

---

## Two-Layer Cost Mechanics: Radar Enums vs. HAR & HTML Payloads

### Layer 1: Multi-Worker Sprawl & Cache-Miss Multipliers
Teams typically pair Cloudflare workers with [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md), or [Docker MCP](../tools/docker.md). Even if you mount only a subset of `cloudflare/mcp-server-cloudflare` apps (Workers + Browser Rendering + Radar + Audit Logs), you rapidly cross 40+ tools and 15k–30k tokens. Any 5-minute pause while waiting on a Workers build, DNS propagation check, or Browser Rendering crawl expires the prompt cache—re-charging the full upfront schema block on the next turn.

### Layer 2: `tools/call` Payload Snowball (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
Once an agent calls Cloudflare's observability or browser tools, Layer 2 explodes context far faster than Layer 1:
- **Browser Rendering & URL Scanner**: `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, and `get_url_scan_har` can dump entire DOM trees, base64 assets, or full HTTP Archive (HAR) traces—easily exceeding tens or hundreds of kilobytes in one call.
- **Audit Logs & Worker Logs**: `auditlogs_by_account_id` accepts `limit` up to **`1000`** records per call, while `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs`, and `get_post` return large JSON log arrays, bundled worker scripts, or full HTML payloads that replay every turn until compaction.

---

## 6-Solution Comparison Matrix for Cloudflare MCP Workflows

| Solution | Primary Target | License / Runtime | Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs for Cloudflare Teams |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Proprietary; Anthropic API / Claude Code (`0` proxy processes) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Locked to Claude API / Claude Code; doesn't fix Cursor 40 or OpenAI 128 limits; no Layer 2 compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Apache-2.0; Rust core + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; tunable compression + opt-in `--shrinkfit` (>20k chars) | **70%–97%** upfront reduction | Requires native Rust/PyO3/napi-rs binary; no offline session billing autopsy or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | MIT; compiled Go binary + embedded Web UI | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA quarantine + SARIF | High BM25 reduction (bypasses 40/128 caps cleanly) | Daemon + quarantine workflow adds operational weight; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolated Namespaces/Workspaces + per-tool toggles & metadata overrides | Depends on manual worker split granularity | Needs Docker/DB; **no per-turn BM25 folding** inside a Cloudflare workspace; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | MIT; Python (`terse-mcp==0.52.2`) transparent proxy | `stdio` | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **0%** Layer 1 reduction (all 172 tools & 55,112 tok stay upfront); must stack behind a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT; pure Python `>=3.11` stdlib (`0` external deps, `0` network imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` truncation + `token-autopsy` | **`99.3%`** on Cloudflare (`55,112 → 387`); **`99.6%`** on 5-server baseline (`99,331 → 387`) | **`stdio`-only** (cannot wrap Cloudflare's remote OAuth/Streamable HTTP endpoints directly); Python `>=3.11`; hard `16KB` truncation |

### Crucial Transport Note: Remote Cloudflare OAuth vs. Local `stdio`
Many Cloudflare MCP apps run as **remote Streamable HTTP / SSE workers with OAuth** (`mcp-remote` or direct remote URLs). That distinction directly dictates which optimizer works:
- **`hardfence` (`stdio`-only) caveat**: Because `hardfence` supports local `stdio` servers only (`"command"` entries in `.mcp.json`), it works cleanly if you launch local `stdio` servers or bridge via `mcp-remote` subprocesses, **but it cannot natively terminate remote Streamable HTTP or handle OAuth flows**.
- **Where `mcp-compressor` & `mcpproxy-go` win**: Both support **`streamable-http` and `sse`** natively (`mcp-compressor` also handles OAuth directly), making them the right fit for hosted Cloudflare MCP endpoints—while `mcp-compressor`'s `--shrinkfit` (>20k chars) or `Terse` helps tame oversized HAR/log outputs.

---

## 60-Second CLI Self-Audit & Decision Matrix

Check your local `.mcp.json` or Cursor/Claude config offline in 60 seconds:

```bash
# 1. Measure Turn-1 schema tokens across every configured stdio MCP server
uvx hardfence mcp-audit

# 2. Check historical sessions for prompt-cache collapses vs. giant response dumps
uvx hardfence autopsy --days 7

# 3. Fold local stdio catalogs behind a fixed 387-token microkernel (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Decision Matrix for Cloudflare Teams
1. **Connecting directly to Cloudflare's newer `cloudflare/mcp` Code Mode server**: You already get a 2-tool facade; focus on scoping queries and keeping Layer 2 outputs bounded.
2. **Connecting to remote Streamable HTTP / OAuth Cloudflare workers (`cloudflare/mcp-server-cloudflare`)**: Use **Atlassian `mcp-compressor`** (HTTP + OAuth + `--shrinkfit`) or **`mcpproxy-go`** (HTTP/SSE + TPA quarantine + 40/128 cap bypass).
3. **Running local `stdio` Cloudflare + Docker + AWS stacks across Cursor / Claude / Codex**: Use **`hardfence mcp-diet`** (`55,112 → 387` tok/turn, `-99.3%`) plus `token-autopsy` to catch cache collapses and oversized `get_url_*` / `auditlogs` payloads.
4. **Pulling large tabular observability/audit JSONs (`query_worker_observability`, `auditlogs_by_account_id`)**: Stack **Terse** underneath your Layer 1 folder for lossless 40%–80%+ response compression.
5. **Using Claude Code exclusively**: Enable **Anthropic Tool Search (`defer_loading: true`)** with zero extra processes.

---

## Frequently Asked Questions (FAQ)

### 1. How can `get_http_data` cost 1,496 tokens when its description is only 29 characters?
Because token cost in `cloudflare/mcp-server-cloudflare` comes from **schema structure, not prose**. `get_http_data` defines 9 deeply nested array/enum parameters (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`), contributing to the catalog's `584` enum items (up to `47` values per enum) and costing `1,496` raw tokens (`558` minified).

### 2. Why did `minify_tool_schema()` only cut 44.5% (`55,112 → 30,560`) on Cloudflare?
Minification strips verbose descriptions (like `query_worker_observability`'s `1,597`-char guide) and cleans up the `46` duplicated root `inputSchema.description` fields, but it preserves nested parameter structures, enum values, and all **172 tool entries**—leaving >30k tokens/turn and still breaking Cursor's `40`-tool and OpenAI's `128`-function caps.

### 3. Can `hardfence` proxy Cloudflare's remote OAuth MCP workers?
Not directly over HTTP/OAuth—`hardfence mcp-diet` is strictly **`stdio`-only** today. If you connect to Cloudflare's hosted workers over Streamable HTTP/SSE with OAuth (without wrapping them in a local `stdio` bridge like `mcp-remote`), choose **`mcp-compressor`** or **`mcpproxy-go`**.

### 4. Which Cloudflare MCP tools blow up Layer 2 context fastest?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id` (up to `limit: 1000`), `query_worker_observability`, `workers_get_worker_code`, and `workers_builds_get_build_logs`. Keep `limit` tight, prefer Markdown over raw HTML/HAR when possible, and enforce `--shrinkfit`, `Terse`, or `mcp-diet`'s `16KB` response cap.

---

## Related Benchmarks
- [50 MCP Tools Master Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP (`awslabs/mcp`) Token Benchmark](../tools/aws.md)
- [Azure MCP (`Azure/azure-mcp`) Token Benchmark](../tools/azure.md)
- [Docker MCP (`ckreiling/mcp-server-docker`) Token Benchmark](../tools/docker.md)
