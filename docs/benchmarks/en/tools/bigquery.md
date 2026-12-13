# BigQuery MCP (`googleapis/mcp-toolbox`) Token Cost Benchmark & Optimization Guide

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/bigquery.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Google Cloud's [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`bigquery.yaml` prebuilt configuration) takes a disciplined approach to Layer 1 schema design. Across **`9` analytical and catalog tools**, its raw `tools/list` footprint is only **`1,964` tokens per turn**—with top-level `description` blocks totaling just **`144` tokens across the entire server**. Folding BigQuery behind `hardfence mcp-diet` drops Turn-1 overhead by **`80.3%`** (`1,964 → 387` tokens/turn).

Yet anyone who has pointed an AI agent at a production Google BigQuery warehouse knows that `1,964` Layer 1 tokens are rarely the real bill shock. **Layer 2 (`tools/call` responses) dominates BigQuery MCP token burn**: a single `get_table_info` call on a wide event table with nested `RECORD`/`STRUCT` fields, or an un-bounded `list_table_ids` / `execute_sql` dump, routinely injects **10×–50×** more tokens than the entire Layer 1 catalog.

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `BigQuery MCP (googleapis/mcp-toolbox)` | Prebuilt BigQuery toolset (`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`) |
| **Measurement Source** | **Public Repo Schema Extraction** | Extracted from [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`commit a06773c5df4df550eec0bc52e43f3d336a70c5b5`) |
| **Exposed Tools** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **Raw `tools/list` Footprint** | **1,964 tok/turn** | `144` description tok + `1,660` `inputSchema` tok (`218` avg/tool) |
| **Minified Schema Footprint** | **1,529 tok/turn** | `-22.1%` via `minify_tool_schema()` (descriptions are already minimal) |
| **Folded (`hardfence mcp-diet`)** | **387 tok/turn** | **80.3% reduction** (`mcp_discover` + `mcp_invoke` fixed microkernel) |
| **Bloat Classification** | `Compact` | Lean Layer 1 schemas; **Layer 2 (`RECORD`/`STRUCT` metadata & SQL rows) dominates** |

---

## Layer 1 Breakdown: Compact BI & ML Schemas (`1,964` Tokens)

Unlike [Redis MCP](./redis.md) (`57.2%` prose) or [MongoDB MCP](./mongodb.md) (`34,827` tok ASTs), `googleapis/mcp-toolbox` keeps descriptions concise (`144` tok total across 9 tools) and puts `84.5%` (`1,660` tok) into typed analytical `inputSchema` parameters:

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | `27` desc / `498` `inputSchema` | 6 multi-dimensional BigQuery ML contribution-analysis properties (`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | `20` desc / `267` `inputSchema` | 8 Dataplex/catalog scoping props (`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize`, etc.) |
| `ask_data_insights` | **217** | 151 | `36` desc / `163` `inputSchema` | Conversational analytics prompt + `table_references` array |
| `forecast` | **202** | 202 | `12` desc / `174` `inputSchema` | BigQuery ML time-series forecasting props (`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | `8` desc / `158` `inputSchema` | `project`, `dataset`, `limit`, and `prefix` filter |

The remaining four tools—`list_dataset_ids` (`155` tok), `get_table_info` (`127` tok), `execute_sql` (`118` tok), and `get_dataset_info` (`112` tok)—are remarkably lightweight. Note one subtle insight: **folding `bigquery` via `hardfence mcp-diet` cuts `80.3%` (`1,964 → 387` tokens/turn)**, which pays off immediately whenever BigQuery shares `.mcp.json` with cloud, browser, or database servers (for comparison, the 5-server workstation stack drops `193` tools from `99,331 → 387` tok/turn, `-99.6%`).

---

## Layer 2 Breakdown: Why BigQuery MCP Token Spend Explodes at Runtime

In BigQuery warehouses, **Layer 2 (`tools/call` responses)** is the real budget killer:

1. **Nested `RECORD` / `STRUCT` Table Schemas (`get_table_info`):** Enterprise BigQuery tables (GA4 event exports, billing exports, telemetry logs) frequently define **100–400+ columns with nested `RECORD` (`REPEATED` / `STRUCT`) subfields**. Calling `get_table_info` returns the complete JSON schema tree—column names, nested fields, descriptions, modes, and partitioning metadata—easily consuming `15KB–80KB` per table!
2. **Multi-Thousand-Table Datasets (`list_table_ids` / `search_catalog`):** Calling `list_table_ids` without strict `limit` and `prefix` (especially on sharded `events_YYYYMMDD` tables!) or `search_catalog` without a small `pageSize` floods context with thousands of table identifiers.
3. **Wide Analytical Result Sets (`execute_sql`):** Running `execute_sql` without `dry_run: true` first—or returning wide analytical aggregations without `LIMIT`—injects both token bloat and BigQuery bytes-scanned billing risk.

### Practical BigQuery Mitigation Checklist
- **Use `execute_sql(..., dry_run=true)` first:** BigQuery MCP explicitly exposes a `dry_run` boolean on `execute_sql`! Validate SQL syntax and estimated bytes processed before executing.
- **Query `INFORMATION_SCHEMA.COLUMNS` with `SELECT column_name, data_type` instead of blind `get_table_info` on mega-tables:** Filter by prefix or top-level column names when you only need a few nested fields.
- **Always pass `prefix` + `limit` on `list_table_ids` and `pageSize` on `search_catalog`:** Prevent `events_2026*` date-sharded tables from flooding Turn 2.
- **Guard Layer 2 payloads:** Rely on `hardfence mcp-diet`'s `>16KB` truncation rail as a safety circuit breaker, and stack `Terse` (`__terse_table__`) if your workflow pulls multi-row analytical tables under 50KB that benefit from lossless key deduplication.

---

## 6 MCP Token-Reduction Solutions Compared for BigQuery Stacks

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront on large catalogs | Built-in (`defer_loading: true`), 0 extra processes | Zero extra process for Claude-only analytics |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront (`--shrinkfit` >20k chars) | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Strong fit if running `mcp-toolbox` over Streamable HTTP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | Supports remote HTTP/SSE + TPA quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Isolates `"BI / Warehouse"` tools into a dedicated workspace |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; **40%–80%+ on tabular rows** | Python (`terse-mcp`) transparent stdio proxy | **Highest Layer 2 ROI on `execute_sql` & `get_table_info` JSON** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **80.3%** on BigQuery (`1,964 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | Zero-dep BM25 folding + `16KB` dump cap + `token-autopsy` |

### Honest Architectural Tradeoffs
- **Anthropic `defer_loading` / Tool Search** defers BigQuery's ML/BI tools inside Claude Code without a proxy, though it is Anthropic-only and cannot compress wide `execute_sql` or `get_table_info` responses.
- **Atlassian `mcp-compressor`** is particularly attractive if you deploy `googleapis/mcp-toolbox` as a remote Streamable HTTP / OAuth service (`--shrinkfit` also trims >20,000-char responses), whereas it adds compiled Rust/PyO3 dependencies and lacks offline session billing forensics.
- **`mcpproxy-go`** works across both `stdio` and remote HTTP/SSE `mcp-toolbox` deployments with BM25 discovery and TPA quarantine, at the cost of running a persistent Go daemon.
- **MetaMCP** cleanly isolates BigQuery from software-engineering workspaces via Docker + Web GUI, though inside the active workspace it does not fold schemas or compress Layer 2 SQL outputs.
- **Terse** (`terse-mcp`) attacks BigQuery's actual pain point (**Layer 2**)—deduplicating repetitive `execute_sql` analytical rows and nested `get_table_info` schema arrays into `__terse_table__` losslessly—while leaving Layer 1 untouched unless stacked under a Layer 1 folder.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** folds `bigquery` alongside local `stdio` servers to `387` tokens/turn (`80.3%` reduction) and enforces a hard `>16KB` truncation ceiling. **Honest tradeoffs:** `hardfence` is `stdio`-only today (no Web GUI, no remote Streamable HTTP/OAuth proxy for hosted `mcp-toolbox` instances), requires Python `3.11+`, and truncates `>16KB` outputs with pagination hints rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Measure Layer 1 BigQuery + companion MCP footprint offline (0 network calls)
uvx hardfence mcp-audit

# 2. Check whether Layer 2 execute_sql / get_table_info dumps drive your session burn
uvx hardfence autopsy --days 7
```

- **If running `mcp-toolbox` via local `stdio`:** Bundle BigQuery inside `hardfence mcp-diet` (`1,964 → 387` tok/turn, `80.3%` reduction) to get Layer 1 folding + the `>16KB` response safety rail, and optionally layer **Terse** for lossless tabular `execute_sql` compression.
- **If connecting to a remote Streamable HTTP `mcp-toolbox` endpoint:** Consider **Atlassian `mcp-compressor`** or **`mcpproxy-go`** since `hardfence` currently supports `stdio`-only transport.

---

## Frequently Asked Questions (FAQ)

### 1. Why is BigQuery MCP tagged `Compact` at 1,964 tokens when data-warehouse bills are notoriously high?
Because `googleapis/mcp-toolbox`'s `bigquery.yaml` keeps `description` strings to just `144` tokens across `9` tools (`1,964` raw tokens total). The massive token burn in BigQuery happens at **Layer 2 (`tools/call`)** when `get_table_info` dumps nested `RECORD`/`STRUCT` columns or `execute_sql` returns wide analytical tables.

### 2. What is the single best SQL practice to save tokens on BigQuery MCP?
Pass `dry_run: true` on `execute_sql` before running exploratory queries, avoid `SELECT *` on wide `RECORD` tables, and query `INFORMATION_SCHEMA.COLUMNS` with narrow `WHERE table_name = ...` filters instead of pulling 400-column `get_table_info` trees unnecessarily.

### 3. Does `mcp-diet` work if I run `googleapis/mcp-toolbox` over remote Streamable HTTP?
No—`hardfence mcp-diet` currently supports `stdio` transport only. If your `mcp-toolbox` instance runs remotely over Streamable HTTP or OAuth, use **Atlassian `mcp-compressor`** or **`mcpproxy-go`**, or run `mcp-toolbox --stdio` locally behind `mcp-diet`.

### 4. Should I pair a Layer 1 folder with `Terse` for BigQuery analytics?
Yes, if you frequently return 20–100+ uniform result rows from `execute_sql`. Stacking `Terse` (`__terse_table__`) on Layer 2 with a Layer 1 folder (`mcp-diet` / `mcp-compressor`) tackles both the `1,964`-token schema and repetitive analytical row keys.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP Token Benchmark](./postgresql.md)
- [MySQL MCP Token Benchmark](./mysql.md)
- [MongoDB MCP Token Benchmark](./mongodb.md)
