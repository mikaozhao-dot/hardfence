# Supabase MCP (`@supabase/mcp-server-supabase`) Token Cost Benchmark & Optimization Guide

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/supabase.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Supabase's official MCP server (`@supabase/mcp-server-supabase@latest`) is far more than a Postgres SQL wrapper. Probing the live local `stdio` server reveals **`37` tools across 7 distinct operational domains**—Organizations/Projects/Cost, Postgres SQL/Migrations, ClickHouse `query_logs`, GraphQL `search_docs`, Edge Functions, Git-like Database Branching, and Analytics Notebooks—consuming **`10,500` raw tokens on Turn 1**.

Inspecting the probed `tools/list` JSON reveals **three compounding sources of Layer 1 schema bloat**: a massive `oneOf` multi-cell notebook builder (`create_notebook` at `1,414` tokens), giant embedded instructional docstrings (`3,397` tokens total, led by `search_docs`'s `562`-token GraphQL tutorial), and **`1,319` tokens (`12.6%`) of MCP `annotations` metadata** spread across all `37` tools. Folding `@supabase/mcp-server-supabase` with `hardfence mcp-diet` drops Turn-1 overhead from **`10,500 → 387` tokens/turn (`96.3%` reduction)**, while `--features` and `--read-only` CLI flags let you prune entire unused domains at the source.

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `Supabase MCP (@supabase/mcp-server-supabase)` | Full 7-domain official Supabase MCP server |
| **Measurement Source** | **Local Workstation Probe** | Live stdio probe: `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **Exposed Tools** | **37** | Orgs/Projects/Cost, Postgres SQL/Migrations, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **Raw `tools/list` Footprint** | **10,500 tok/turn** | `3,397` description tok + `4,967` `inputSchema` tok + **`1,319` `annotations` tok (12.6%)** (`284` avg/tool) |
| **Minified Schema Footprint** | **5,215 tok/turn** | `-50.3%` via `minify_tool_schema()` (strips `annotations` + GraphQL/notebook tutorials) |
| **Folded (`hardfence mcp-diet`)** | **387 tok/turn** | **96.3% reduction** (`mcp_discover` + `mcp_invoke` fixed microkernel) |
| **Bloat Classification** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Combines 1,414-tok `oneOf` notebook ASTs with 562-tok embedded tutorials and 12.6% `annotations` |

---

## Layer 1 Breakdown: 3 Compounding Drivers Across 7 Operational Domains

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1,414** | 1,156 | `200` desc / `1,156` `inputSchema` | **40 properties**, **7 enums (18 values)**, `oneOf` multi-cell SQL / Markdown / Chart blocks (`depth 8` logical / `15` raw JSON) |
| `query_logs` | **808** | 410 | `203` desc / `549` `inputSchema` | ClickHouse unified log-table schema docs + timestamp/SQL parameters |
| `run_notebook` | **712** | 185 | `479` desc / `176` `inputSchema` | **479-token** instructional docstring governing multi-cell execution rules |
| `search_docs` | **685** | 81 | `562` desc / `66` `inputSchema` | **562-token** GraphQL schema tutorial wrapped around a single `graphql_query` string property (`88.2%` drop when minified!) |
| `deploy_edge_function` | **560** | 269 | `141` desc / `353` `inputSchema` | Multi-file `files[]` upload schema, `entrypoint_path`, `import_map_path`, and `verify_jwt` (`depth 6`) |

Three technical takeaways emerge from the local probe:
1. **`search_docs` and `run_notebook` are extreme prose bloat (`1,041` tokens just in two descriptions).** `search_docs` shrinks from `685 → 81` tokens under minification because `562` tokens are an inline GraphQL tutorial.
2. **`create_notebook` is pure schema density (`1,414 → 1,156` tokens).** Even after minification, its 40-property `oneOf` cell array resists stripping—just like [MongoDB MCP](./mongodb.md)'s `oneOf` ASTs.
3. **`annotations` alone tax every turn by `1,319` tokens (`12.6%`).** Across `37` tools, `readOnlyHint`, `destructiveHint`, `idempotentHint`, and `openWorldHint` blocks consume more tokens than the entire [PostgreSQL MCP](./postgresql.md) server (`1,286` tok)! Co-mounting Supabase alongside the 5-server workstation baseline (`193` tools = `99,331` → `387` tok/turn, `99.6%` reduction) makes Layer 1 folding essential.

---

## Layer 2 Breakdown: ClickHouse Logs, TypeScript `.d.ts` Generation & Notebook Blobs

Even after folding the `37`-tool catalog down to `387` tokens, **Layer 2 (`tools/call` responses)** in Supabase can rapidly inflate context:

1. **`query_logs` (ClickHouse Edge / Auth / Postgres Logs):** Running `query_logs` without tight `iso_timestamp_start` / `iso_timestamp_end` bounds and a small SQL `LIMIT` dumps huge JSON arrays of HTTP headers, user agents, and Auth JWT metadata.
2. **`generate_typescript_types`:** Returning the full database `.d.ts` type file on a 60-table production Supabase project injects tens of kilobytes of generated TypeScript interfaces straight into the chat transcript—and replays it on every subsequent turn.
3. **`list_tables` (`verbose` + broad `schemas`) & `run_notebook`:** Unfiltered `list_tables` dumps full column/constraint definitions across `public`, `auth`, and `storage`, while `run_notebook` can return up to 50 cell outputs inside one JSON blob.

### Practical Supabase Mitigation Checklist
- **Scope domains natively with `--features` and `--read-only`:** If you only query Postgres and inspect docs, pass `--features database,docs --read-only` so branching, Edge Functions, and Notebooks never register at all.
- **Always bound `query_logs`:** Pass narrow `iso_timestamp_start` / `iso_timestamp_end` windows and `LIMIT 20` inside the ClickHouse SQL.
- **Filter `list_tables` by `schemas: ["public"]`:** Avoid dumping `auth` and `storage` internal schemas unless debugging RLS/auth triggers.
- **Protect Layer 2 with `16KB` truncation or `Terse`:** `hardfence mcp-diet` truncates `>16KB` outputs with pagination hints (saving sessions from full `.d.ts` or ClickHouse floods), while `Terse` compresses repetitive `query_logs` / `execute_sql` row arrays losslessly.

---

## 6 MCP Token-Reduction Solutions Compared for Supabase Stacks

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero extra process for Claude-only Supabase workflows |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront (`--shrinkfit` >20k chars) | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Works for both local `stdio` and Supabase's remote HTTP MCP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | BM25 search across 37 tools + TPA quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Isolates `"Supabase Ops"` from frontend/design workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; 40%–80%+ on tabular JSON | Python (`terse-mcp`) transparent stdio proxy | Lossless `__terse_table__` compression on `query_logs` & SQL rows |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **96.3%** on Supabase (`10,500 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | `<0.2ms` BM25 folding + `16KB` dump cap + `token-autopsy` |

### Honest Architectural Tradeoffs
- **Anthropic `defer_loading` / Tool Search** defers non-core Supabase tools inside Claude Code / Messages API with zero local middleware, though it cannot be shared with Cursor, Codex CLI, or Antigravity and does not bound `query_logs` / `generate_typescript_types` Layer 2 payloads.
- **Atlassian `mcp-compressor`** compresses `search_docs` and `run_notebook` prose cleanly and supports remote Streamable HTTP/OAuth (handy if connecting to Supabase's hosted HTTP MCP rather than local `stdio`), at the cost of compiled Rust/PyO3 dependencies and no offline session billing forensics.
- **`mcpproxy-go`** combines BM25 lazy discovery with Tool Poisoning Attack (TPA) quarantine across local and HTTP servers, though managing a persistent Go daemon is heavier for solo full-stack devs.
- **MetaMCP** keeps Supabase cleanly isolated into a `"Backend-DB"` Docker/Node.js workspace so UI/copy tasks pay `0` Supabase tokens, though all `37` tools load upfront inside that workspace unless paired with per-turn folding.
- **Terse** (`terse-mcp`) targets Layer 2 (`query_logs` and `execute_sql` row arrays) via lossless `__terse_table__` encoding, leaving the `10,500`-token `tools/list` schema untouched unless stacked behind a Layer 1 folder.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** folds all `37` Supabase tools down to `387` tokens/turn (`96.3%` reduction) with zero external dependencies and AST-verified zero network calls. **Honest tradeoffs:** `hardfence` is `stdio`-only today (no Web GUI, no remote Streamable HTTP or OAuth proxy for hosted Supabase MCP endpoints), requires Python `3.11+`, and enforces a hard `>16KB` truncation rail rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Measure your active Supabase + companion MCP schemas offline (0 network calls)
uvx hardfence mcp-audit

# 2. Check whether ClickHouse query_logs or schema prefixes dominate your session bills
uvx hardfence autopsy --days 7
```

- **Prune + Fold Together:** Pass `--features database,docs` (or your required subset) on `@supabase/mcp-server-supabase`, and fold via `hardfence mcp-diet` (`387` tok/turn) or `mcp-compressor` so remaining schemas + `annotations` drop by up to `96.3%`.
- **Guard `query_logs` & `generate_typescript_types`:** Always constrain `iso_timestamp_start`/`end` + `LIMIT` in logs, and rely on `mcp-diet`'s `16KB` cap (or `Terse`) for wide result sets.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `@supabase/mcp-server-supabase` take 10,500 tokens—8× more than `postgres-mcp`?
While [PostgreSQL MCP](./postgresql.md) (`1,286` tok) exposes `8` focused DBA tools, Supabase exposes **`37` tools across 7 operational domains**, including a `1,414`-token `create_notebook` AST, `3,397` tokens of instructional docstrings (like `search_docs`'s `562`-token GraphQL tutorial), and `1,319` tokens (`12.6%`) of MCP `annotations`.

### 2. Can I reduce Supabase MCP tokens without installing any proxy?
Partially. Passing Supabase's native `--features` flag (e.g., `--features database,docs`) and `--read-only` strips unused domains such as Notebooks, Branching, and Edge Functions. Even then, pairing the remaining tools with `hardfence mcp-diet` (`387` tok/turn) or `defer_loading` eliminates the `annotations` and `search_docs` overhead completely.

### 3. Does `mcp-diet` work with Supabase's hosted remote MCP endpoint?
`hardfence mcp-diet` currently supports `stdio` transport only (e.g., `npx -y @supabase/mcp-server-supabase`). If you connect to a remote Streamable HTTP/OAuth endpoint instead of local `stdio`, use **Atlassian `mcp-compressor`** or **`mcpproxy-go`**.

### 4. What is the biggest Layer 2 token trap in Supabase MCP?
Unbounded `query_logs` ClickHouse queries without `iso_timestamp_start`/`end` and `LIMIT`, plus `generate_typescript_types` dumping entire multi-table `.d.ts` files directly into conversation history.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP Token Benchmark](./postgresql.md)
- [Redis MCP Token Benchmark](./redis.md)
- [MongoDB MCP Token Benchmark](./mongodb.md)
