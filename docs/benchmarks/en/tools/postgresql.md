# PostgreSQL MCP (`crystaldba/postgres-mcp`) Token Cost Benchmark & Optimization Guide

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/postgresql.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Connecting Claude Code, Cursor, Codex CLI, or Antigravity to PostgreSQL through [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) turns an AI coding assistant into a real database diagnostics partner rather than a blind SQL generator. Instead of guessing whether a migration will cause a sequential scan, the agent can inspect schema definitions, evaluate index coverage with HypoPG hypothetical indexes, pull `pg_stat_statements` hotspots, and run `EXPLAIN (ANALYZE, BUFFERS)` directly inside the IDE loop.

Unlike bloated SaaS or cloud-control MCP servers, `crystaldba/postgres-mcp` keeps its upfront schema surface surprisingly disciplined (`1,286` raw tokens across `8` tools). The real catch in PostgreSQL workflows is **where** the token bill actually lands: folding `1,286` tokens down to `387` tokens/turn via `hardfence mcp-diet` saves `69.9%` on Layer 1 when co-mounted in a multi-server stack, yet **Layer 2 (`tools/call`) query plans, `pg_stat_statements` SQL texts, and wide catalog dumps** can silently eclipse the entire Layer 1 schema cost in two turns.

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | Diagnostic & index-tuning MCP (`src/postgres_mcp/server.py`) |
| **Measurement Source** | **Public Repo Schema Extraction** | Extracted from [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`) |
| **Exposed Tools** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **Raw `tools/list` Footprint** | **1,286 tok/turn** | `311` description tok + `825` `inputSchema` tok (`161` avg/tool) |
| **Minified Schema Footprint** | **899 tok/turn** | `-30.1%` via `minify_tool_schema()` (mostly trimming `analyze_db_health` & `explain_query` prose) |
| **Folded (`hardfence mcp-diet`)** | **387 tok/turn** | **69.9% reduction** (`mcp_discover` + `mcp_invoke` fixed microkernel) |
| **Bloat Classification** | `Compact` | Lean Layer 1 catalog; primary risk is Layer 2 diagnostic JSON bloat |

For contrast, Anthropic's archived single-tool `@modelcontextprotocol/server-postgres` (`query` only) measures just `42` raw tokens—minimal upfront overhead, but completely lacking index analysis, HypoPG dry-runs, or `pg_stat_statements` inspection.

---

## Layer 1 Breakdown: Why `postgres-mcp` Is Compact Yet Non-Trivial

At `1,286` tokens across `8` tools (`161` tokens/tool), `crystaldba/postgres-mcp` avoids the tool-sprawl and multi-hundred-property OpenAPI explosions seen in servers like [MongoDB MCP](./mongodb.md) (`34,827` tokens) or [Supabase MCP](./supabase.md) (`10,500` tokens). Still, its schema weight is heavily concentrated in two DBA-specific tools:

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | `34` desc / `300` `inputSchema` | `sql`, `analyze` boolean, and nested `hypothetical_indexes` array (table/columns/using) for HypoPG |
| `analyze_db_health` | **238** | 60 | `177` desc / `40` `inputSchema` | 177-token docstring enumerating health check types (`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`) |
| `get_top_queries` | **159** | 133 | `29` desc / `112` `inputSchema` | `sort_by` and `limit` parameters targeting `pg_stat_statements` |
| `analyze_query_indexes` | **152** | 152 | `19` desc / `113` `inputSchema` | `queries` array (depth 4), `max_index_size_mb`, and 2-value `method` enum (`dta`, `llm`) |
| `get_object_details` | **132** | 132 | `14` desc / `99` `inputSchema` | `schema_name`, `object_name`, and `object_type` |
| `analyze_workload_indexes` | **116** | 116 | `22` desc / `74` `inputSchema` | Workload-wide index advisor (`max_index_size_mb`, 2-value `method` enum) |
| `list_objects` | **100** | 100 | `7` desc / `76` `inputSchema` | `schema_name` and `object_type` filter |
| `list_schemas` | **38** | 38 | `9` desc / `11` `inputSchema` | Zero-argument schema enumerator |

Notice two clear engineering patterns:
1. **`explain_query` + `analyze_db_health` account for 45.8% of the server (`589` of `1,286` tokens).** `analyze_db_health` compresses cleanly (`238 → 60` tokens) because `74%` of its weight is a long docstring checklist rather than structural JSON Schema. Conversely, `explain_query` carries `300` tokens of nested `hypothetical_indexes` schema (`depth 4`) so the model can test candidate B-tree/GIN indexes via HypoPG without executing `CREATE INDEX`.
2. **Standalone vs. Multi-Server Economics.** Running `crystaldba/postgres-mcp` completely alone at `1,286` tokens is cheap enough that wrapping it standalone saves only `899` tokens/turn (`1,286 → 387`). However, real-world database workflows rarely mount Postgres by itself: pair `postgres-mcp` with [Redis MCP](./redis.md) (`8,328` tokens), [Supabase MCP](./supabase.md) (`10,500` tokens), or the 5-server workstation stack (`193` tools = `99,331` → `387` tok/turn, `99.6%` reduction), and folding the entire bundle eliminates `1,286` more tokens from every cold start and cache miss.

---

## Layer 2 Breakdown: Where PostgreSQL MCP Sessions Actually Burn Tokens

Once an agent begins debugging a slow query, **Layer 2 (`tools/call` responses)** becomes the dominant cost driver:

1. **Nested `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` Execution Trees:** Calling `explain_query` with `analyze: true` on multi-join analytical SQL returns deeply nested JSON plan nodes (`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, `Filter` strings). A 15-node join plan routinely produces `6KB–25KB` of JSON that gets replayed on every follow-up turn.
2. **Un-truncated `pg_stat_statements` Payloads (`get_top_queries`):** Production ORMs (Prisma, Drizzle, SQLAlchemy, Hibernate) generate multi-kilobyte `SELECT` statements with 80+ column projections and massive `IN ($1, $2, ...)` clauses. Returning the top 10–20 queries via `get_top_queries` without tightening `limit` floods the message transcript with raw SQL strings and I/O counters.
3. **Wide Enterprise Catalogs (`list_objects` / `get_object_details`):** Running `list_objects` on a legacy `public` schema containing 300+ tables/views, or inspecting a 90-column denormalized events table with 18 partial indexes and foreign-key constraints via `get_object_details`, injects dense repetitive JSON dictionaries into context.

### Practical PostgreSQL Mitigation Checklist
- **Cap `get_top_queries`:** Keep `limit` between `3` and `5` rather than `20+`, and sort by `total_time` or `mean_time` intentionally.
- **Test HypoPG indexes before running `analyze: true`:** Run `explain_query` with `analyze: false` first on expensive queries so you inspect planner estimates safely before paying execution time and verbose `Buffers` telemetry.
- **Scope `list_objects` by `schema_name` and `object_type`:** Never dump `public` unfiltered when debugging a single partition or materialized view.
- **Guard oversized outputs at the transport layer:** Rely on `hardfence mcp-diet`'s `>16KB` response truncation rail (with pagination hints) or stack `Terse` when iterating across repeated JSON explain trees.

---

## 6 MCP Token-Reduction Solutions Compared for PostgreSQL Stacks

When PostgreSQL runs alongside heavier dev, cloud, or SaaS MCP servers, six real solutions address Layer 1 and Layer 2 costs with distinct tradeoffs:

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local proxy setup inside Claude runtime |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront schema reduction | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Tunable compression + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Isolates DB workspaces from unrelated toolsets |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; 40%–80%+ on tabular lists | Python (`terse-mcp`) transparent stdio proxy | Lossless `__terse_table__` compression on wide SQL/catalog rows |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **69.9%** on `postgres-mcp` (`1,286 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | `<0.2ms` BM25 folding + `token-autopsy` cache forensics |

### Honest Architectural Tradeoffs
- **Anthropic `defer_loading` / Tool Search** keeps prompt-cache boundaries native inside Claude Code and the Messages API with zero subprocesses, making it effortless for Claude-only shops. It does not transfer to Cursor, Codex CLI, or Antigravity, and does not shrink `EXPLAIN` or `pg_stat_statements` Layer 2 payloads.
- **Atlassian `mcp-compressor`** supports both `stdio` and remote Streamable HTTP/OAuth MCP gateways (`crates/mcp-compressor-core`), plus opt-in `--shrinkfit` response shrinking over 20,000 chars. It relies on compiled Rust/PyO3/napi-rs bindings and includes no offline session log billing autopsy.
- **`mcpproxy-go`** combines BM25 tool discovery with Tool Poisoning Attack (TPA) quarantine and optional SARIF scanning—valuable if you mix `postgres-mcp` with unvetted community MCPs, though running a Go daemon adds weight for single-user local Postgres setups.
- **MetaMCP** excels at visual Workspace isolation (e.g., keeping production DB servers separated from frontend/design tools via a Web GUI), but requires Docker + Node.js + a backing database and does not automatically fold schemas inside an active workspace on each turn.
- **Terse** (`terse-mcp`) operates strictly on Layer 2 via lossless `__terse_dict__` / `__terse_table__` serialization—highly effective when `get_top_queries` or `list_objects` returns repetitive row objects, while leaving Layer 1 `tools/list` schemas untouched unless stacked under a Layer 1 folder.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** folds `postgres-mcp` and any co-mounted `stdio` servers to a fixed `387`-token microkernel (`mcp_discover` + `mcp_invoke`) with zero external dependencies and AST-verified zero network calls. **Honest tradeoffs:** `hardfence` is `stdio`-only today (no Web UI and no remote Streamable HTTP or OAuth proxy), requires Python `3.11+`, and enforces a hard `>16KB` truncation rail with pagination hints rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Configuration Playbook

Before tuning proxies, verify how much of your PostgreSQL session cost comes from upfront `tools/list` schemas versus `tools/call` query plans:

```bash
# 1. Measure active stdio MCP schemas offline (0 network calls)
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of session spend (schema prefix vs. Layer 2 payloads)
uvx hardfence autopsy --days 7
```

- **If `postgres-mcp` is your only mounted server** (`1,286` tokens): standalone folding saves `899` tokens/turn—optional unless you run hundreds of short subagent spawns. Focus instead on `limit` in `get_top_queries` and `>16KB` / Terse protections for Layer 2.
- **If `postgres-mcp` is mounted alongside heavy servers** (such as [MongoDB MCP](./mongodb.md), [Redis MCP](./redis.md), [Supabase MCP](./supabase.md), or browser/dev stacks): wrap your full `.mcp.json` stack with `hardfence mcp-diet` (or `mcp-compressor` / `defer_loading`) so PostgreSQL's `8` diagnostic tools amortize inside the `387`-token microkernel.

---

## Frequently Asked Questions (FAQ)

### 1. Is `crystaldba/postgres-mcp` worth folding with `mcp-diet` if it only costs 1,286 tokens?
Standalone, folding `1,286 → 387` tokens saves `69.9%` (`899` tokens/turn), which is modest compared to multi-ten-thousand-token servers. In practice, engineers rarely run PostgreSQL alone—bundling `postgres-mcp` inside a multi-server `.mcp.json` via `hardfence mcp-diet` lets it share the single `387`-token microkernel alongside Redis, MongoDB, Supabase, or dev tools at effectively zero marginal Layer 1 cost.

### 2. Why is `explain_query` (351 tokens) larger than the other PostgreSQL tools?
`explain_query` devotes `300` of its `351` tokens to `inputSchema`, specifically defining the `hypothetical_indexes` array (`table`, `columns`, `using` index type) required by PostgreSQL's HypoPG extension so agents can simulate index impact before creating real indexes.

### 3. How does `crystaldba/postgres-mcp` compare to Anthropic's old `@modelcontextprotocol/server-postgres`?
The archived `@modelcontextprotocol/server-postgres` exposed a single `query` tool (`42` raw tokens), forcing the model to hand-write `pg_catalog` and `EXPLAIN` queries manually. `crystaldba/postgres-mcp` trades `1,286` tokens for `8` structured DBA tools (`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`), which improves diagnostic reliability while remaining compact enough to fold cleanly.

### 4. What actually causes token blowups in PostgreSQL MCP sessions?
Layer 2 `tools/call` results: un-truncated `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` execution trees, wide `pg_stat_statements` ORM SQL strings from `get_top_queries`, and `list_objects` / `get_object_details` dumps on schemas with hundreds of tables or columns.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [MySQL MCP Token Benchmark](./mysql.md)
- [SQLite MCP Token Benchmark](./sqlite.md)
- [Supabase MCP Token Benchmark](./supabase.md)
