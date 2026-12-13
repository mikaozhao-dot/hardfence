# MySQL MCP (`benborla/mcp-server-mysql`) Token Cost Benchmark & Honest Negative-Overhead Analysis

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/mysql.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Most MCP token benchmarks obsess over bloated 50-tool or 100-tool enterprise catalogs. [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) proves the exact opposite engineering lesson: **when an upstream MCP server is already ultra-minimal, wrapping it standalone behind a schema-folding proxy actually increases your token bill.**

Measured directly from its source definition (`index.ts` lines 51–180), `benborla/mcp-server-mysql` exposes **1 tool** (`mysql_query`) consuming just **`77` raw tokens** per turn. Because `hardfence mcp-diet` exposes a fixed `387`-token microkernel (`mcp_discover` + `mcp_invoke`), folding `mysql` in isolation adds **`+310` tokens per turn (`-402.6%` reduction)**. Honest engineering means calling out negative-ROI configurations explicitly—and reserving schema folding for multi-server bundles or richer typed catalogs such as `googleapis/mcp-toolbox` (`mysql.yaml`, 11 tools).

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `MySQL MCP (benborla/mcp-server-mysql)` | Single-tool read-only SQL execution (`index.ts:51-180`) |
| **Measurement Source** | **Public Repo Schema Extraction** | Extracted from [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) (`commit b9c714e182422b9f18437242b80cf003adf1c7ea`) |
| **Exposed Tools** | **1** | `mysql_query` (`sql` string parameter) |
| **Raw `tools/list` Footprint** | **77 tok/turn** | `22` description tok + `38` `inputSchema` tok (`77` avg/tool) |
| **Minified Schema Footprint** | **77 tok/turn** | `0%` change (already minimal) |
| **Folded Standalone (`hardfence mcp-diet`)** | **387 tok/turn** | **-402.6% (`+310` tok overhead if wrapped alone!)** |
| **Bloat Classification** | `Compact` | Negative-overhead boundary case for standalone folding; watch Layer 2 SQL results |

---

## Layer 1 Breakdown: Why Standalone Folding Costs More Than Raw Exposure

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | `22` desc / `38` `inputSchema` | Single required `sql` string property (`depth 3`, `1` prop, `0` enums) |

Every schema-folding proxy carries a non-zero microkernel cost (`387` tokens for `mcp-diet`, and comparable wrapper schemas for `mcp-compressor` or `mcpproxy-go`). That produces a hard mathematical breakeven point:
- **Running `benborla/mcp-server-mysql` alone:** Raw `mysql_query` costs `77` tokens/turn; wrapping it standalone in `mcp-diet` costs `387` tokens/turn—**a net loss of `310` tokens (`-402.6%`)**, plus an extra `mcp_discover` round-trip before the agent even runs its first query. **Never fold a 1-tool `77`-token server on its own.**
- **Bundling `mysql` inside a multi-server `.mcp.json` stack:** Once you mount `mysql` alongside heavier servers—such as [MongoDB MCP](./mongodb.md) (`34,827` tok), [Supabase MCP](./supabase.md) (`10,500` tok), [Redis MCP](./redis.md) (`8,328` tok), or a multi-tool 5-server workstation (`193` tools = `99,331` → `387` tok/turn, `99.6%` reduction)—the `387`-token microkernel is already paid by the heavier neighbors. Adding `mysql_query` into that shared BM25 index then adds **`0` marginal Layer 1 tokens**, saving all `77` tokens on turns that never touch MySQL.
- **Alternative 11-tool typed MySQL server:** By contrast, `googleapis/mcp-toolbox` ships `mysql.yaml` with `11` typed tools (`execute_sql`, `list_tables`, etc.), where Layer 1 schema cost crosses into four figures and folding inside a mixed GCP/database stack yields positive savings.

---

## Layer 2 Breakdown: Where Minimal MySQL MCP Servers Still Burn Context

Because `benborla/mcp-server-mysql` funnels *every* metadata inspection and data read through a single generic `mysql_query` tool (with no dedicated `list_tables`, `describe_table`, or `limit` schema parameter), **100% of real token waste happens in Layer 2 (`tools/call`)**:

1. **Unbounded `SELECT *` Queries:** Without a required `limit` field in `inputSchema`, agents routinely run `SELECT * FROM orders` or `SELECT * FROM users` during exploratory debugging, dumping hundreds of wide JSON row objects into the conversation transcript.
2. **Noisy `INFORMATION_SCHEMA.COLUMNS` Dumps:** Because there is no compact `describe_table` tool (unlike [PostgreSQL MCP](./postgresql.md)'s `get_object_details` or [SQLite MCP](./sqlite.md)'s `get_table_schema`), models frequently query `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...`, returning dozens of metadata columns (`PRIVILEGES`, `CHARACTER_SET_NAME`, `COLLATION_NAME`, `EXTRA`, `GENERATION_EXPRESSION`) for every column in the database.
3. **Repetitive JSON Row Keys:** Returning 50 MySQL rows as JSON array-of-objects repeats every column name 50 times in plain text across every subsequent turn.

### Practical MySQL Mitigation Checklist
- **Project `INFORMATION_SCHEMA` explicitly:** Instruct agents (via `CLAUDE.md` / project rules) to select only `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY` instead of `SELECT *` on `INFORMATION_SCHEMA.COLUMNS`.
- **Enforce `LIMIT` + Column Projection:** Require explicit column lists and `LIMIT 20` (or `COUNT(*)` first) on exploratory `mysql_query` calls.
- **Keep Layer 2 Guardrails Active Even Without Layer 1 Folding:** If `mysql` is inside a multi-server `mcp-diet` bundle, `hardfence`'s `>16KB` truncation rail prevents runaway `SELECT *` dumps from poisoning the session; if you routinely process large multi-row MySQL outputs under 50KB without truncation, stack `Terse` (`__terse_table__`) to deduplicate repeated column keys losslessly.

---

## 6 MCP Token-Reduction Solutions Compared for MySQL Workflows

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% on large catalogs (not needed standalone for 77 tok) | Built-in (`defer_loading: true`), 0 extra processes | Keep `mysql_query` core-loaded; defer heavier companion servers |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% on large catalogs (`--shrinkfit` >20k chars) | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Great for multi-server or HTTP/OAuth bundles |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction on multi-server stacks | Compiled Go daemon + Web UI | TPA quarantine when mixing MySQL with community MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Isolates MySQL profiles from unrelated heavy toolsets |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; 40%–80%+ on row arrays | Python (`terse-mcp`) transparent stdio proxy | **Highest standalone ROI for `mysql_query`**, compressing wide row arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **-402.6% standalone** (`77 → 387`); **99.6%** in 5-server bundle (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | Honest audit (`mcp-audit`) flags micro-servers + `16KB` dump cap |

### Honest Architectural Tradeoffs
- **Why `Terse` Wins Standalone Here:** Because `benborla/mcp-server-mysql` has virtually zero Layer 1 bloat (`77` tokens), **Terse** (`terse-mcp`) is the only tool in the matrix that delivers positive standalone savings on a pure MySQL session—deduplicating repeated column keys across `mysql_query` row arrays into `__terse_table__` without adding a 387-token Layer 1 facade.
- **Anthropic `defer_loading` / Tool Search** works best by leaving `mysql_query` *un-deferred* while deferring heavier companion servers, though it remains locked to Claude Code and Anthropic's API.
- **Atlassian `mcp-compressor` & `mcpproxy-go`** share the same single-server breakeven physics as `mcp-diet`: only bundle `mysql` behind them when other heavy `stdio` or remote HTTP/OAuth servers are active.
- **MetaMCP** lets you build a minimal `"SQL-Only"` workspace in Docker/Node.js so coding agents do not carry unrelated servers, though it adds Docker/DB infrastructure overhead.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** provides the offline `mcp-audit` check that immediately warns you when a server is smaller than `387` tokens. **Honest tradeoffs:** `mcp-diet` is `stdio`-only (no Web UI or remote HTTP/OAuth proxy), requires Python `3.11+`, adds `+310` tokens if wrapped around `mysql` alone, and enforces a hard `>16KB` truncation ceiling rather than Terse-style lossless table encoding.

---

## 60-Second Self-Audit & Configuration Playbook

Verify whether your MySQL server is standalone or hiding inside a multi-server bottleneck:

```bash
# 1. Inspect every MCP server in your config offline (0 network calls)
uvx hardfence mcp-audit

# 2. Check whether SELECT * Layer 2 responses are inflating your MySQL sessions
uvx hardfence autopsy --days 7
```

- **If `benborla/mcp-server-mysql` is your only MCP (`77` tokens):** Leave it unwrapped for Layer 1, and optionally place **Terse** (`terse-mcp`) in front if you pull large repetitive row arrays.
- **If `mysql` is co-mounted with heavy servers** (e.g., [Redis MCP](./redis.md), [MongoDB MCP](./mongodb.md), or [BigQuery MCP](./bigquery.md)): include it in a single `hardfence mcp-diet` bundle so you pay `387` tokens total instead of `Σ(all servers) + 77`, while gaining the `16KB` truncation guard against accidental `SELECT *` floods.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `hardfence mcp-diet` report `-402.6%` token reduction on `benborla/mcp-server-mysql`?
Because `benborla/mcp-server-mysql` exposes a single `mysql_query` tool costing only `77` raw tokens, whereas `mcp-diet`'s `mcp_discover` + `mcp_invoke` microkernel has a fixed footprint of `387` tokens. Wrapping a `77`-token server standalone therefore adds `310` tokens (`-402.6%`). You only gain net savings when `mysql` shares that `387`-token microkernel with heavier MCP servers.

### 2. Are all MySQL MCP servers only ~77 tokens?
No. `benborla/mcp-server-mysql` is an intentionally minimal single-tool wrapper. Other implementations—such as `googleapis/mcp-toolbox`'s `mysql.yaml`—define `11` typed tools (`execute_sql`, `list_tables`, etc.), which behave much closer to [PostgreSQL MCP](./postgresql.md) (`1,286` tok) or [BigQuery MCP](./bigquery.md) (`1,964` tok).

### 3. Which token-reduction tool actually helps a standalone `benborla/mcp-server-mysql` setup?
**Terse** (`inth3shadows/terse`), because `100%` of the bloat in a 1-tool SQL server occurs in Layer 2 (`tools/call` row arrays and `INFORMATION_SCHEMA` outputs), not in Layer 1 (`tools/list`).

### 4. How do I stop an agent from dumping an entire MySQL table via `mysql_query`?
Enforce `LIMIT` and explicit column projection in your agent instructions, avoid `SELECT *` on `INFORMATION_SCHEMA.COLUMNS`, and use a `>16KB` truncation rail (`hardfence mcp-diet` inside a multi-server bundle) or `mcp-compressor --shrinkfit` as a hard circuit breaker.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP Token Benchmark](./postgresql.md)
- [SQLite MCP Token Benchmark](./sqlite.md)
- [BigQuery MCP Token Benchmark](./bigquery.md)
