# SQLite MCP (`jparkerweb/mcp-sqlite`) Token Cost Benchmark & Optimization Guide

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/sqlite.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

SQLite is the default local persistence layer for prototypes, CLI tools, desktop apps, and test fixtures—which makes an SQLite MCP server one of the first database bridges developers mount in Claude Code, Cursor, Codex CLI, or Antigravity. When probing local stdio servers for our benchmark, we also uncovered an important ecosystem runtime detail: Anthropic's legacy Python package (`mcp-server-sqlite==2025.4.25`) crashes on modern Python 3.14 / `mcp` 2.x environments (`AttributeError: 'Server' object has no attribute 'list_resources'`), making the active Node/TypeScript implementation [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite) (`npx -y mcp-sqlite :memory:`) the working local `stdio` baseline.

Measured directly via a live stdio probe, `jparkerweb/mcp-sqlite` exposes **`8` tools** totaling **`962` raw tokens/turn**. While `hardfence mcp-diet` folds those `8` tools down to `387` tokens/turn (`59.8%` reduction), the schema exhibits a subtle MCP 2025 protocol artifact (`execution: {"taskSupport": "forbidden"}`) and a split CRUD-plus-SQL design whose real cost risks emerge in **Layer 2 (`tools/call`) unbounded table reads**.

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `SQLite MCP (mcp-sqlite)` | Active JS/TS `jparkerweb/mcp-sqlite` stdio server |
| **Measurement Source** | **Local Workstation Probe** | Live stdio probe: `npx -y mcp-sqlite :memory:` (`mcp_probe.probe_server`) |
| **Exposed Tools** | **8** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **Raw `tools/list` Footprint** | **962 tok/turn** | `150` description tok + `577` `inputSchema` tok + `72` `execution` metadata tok (`120` avg/tool) |
| **Minified Schema Footprint** | **742 tok/turn** | `-22.9%` via `minify_tool_schema()` (strips `execution` metadata + trims descriptions) |
| **Folded (`hardfence mcp-diet`)** | **387 tok/turn** | **59.8% reduction** (`mcp_discover` + `mcp_invoke` fixed microkernel) |
| **Bloat Classification** | `Metadata noise` | `7.5%` (`72` tok) spent on MCP 2025 `execution` metadata blocks across all 8 tools |

---

## Layer 1 Breakdown: CRUD Split + MCP 2025 `execution` Metadata Noise

Unlike single-tool SQL wrappers such as [MySQL MCP](./mysql.md) (`77` tok, `mysql_query` only), `jparkerweb/mcp-sqlite` separates structured table CRUD (`create_record`, `read_records`, `update_records`, `delete_records`) from raw SQL (`query`) and catalog inspection (`db_info`, `list_tables`, `get_table_schema`):

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | `15` desc / `133` `inputSchema` | `table`, `data` object, and `conditions` filter object (`depth 5`, `3` props) |
| `read_records` | **152** | 124 | `19` desc / `103` `inputSchema` | `table`, `conditions`, `limit`, and `offset` (`depth 5`, `4` props) |
| `delete_records` | **135** | 108 | `16` desc / `89` `inputSchema` | `table` and `conditions` object (`depth 5`, `2` props) |
| `create_record` | **130** | 103 | `15` desc / `86` `inputSchema` | `table` and `data` object (`depth 5`, `2` props) |
| `query` | **116** | 89 | `21` desc / `68` `inputSchema` | Parameterized `sql` string and `values` array (`depth 5`, `2` props) |
| `get_table_schema` | **95** | 67 | `20` desc / `44` `inputSchema` | Single `tableName` parameter |
| `db_info` | **80** | 53 | `25` desc / `27` `inputSchema` | Zero-argument database path/size/table-count probe |
| `list_tables` | **75** | 47 | `19` desc / `27` `inputSchema` | Zero-argument user table enumerator |

Key Layer 1 findings from inspecting the raw `tools/list` JSON:
1. **`execution: {"taskSupport": "forbidden"}` adds `72` tokens (`7.5%`) of pure metadata noise.** Every single one of the `8` tools emits an identical `execution` object (~9 tokens per tool). While `72` tokens looks small in isolation, it explains why minification drops `962 → 742` tokens immediately (`-220` tokens across `execution` + verbose phrases) without changing a single parameter name.
2. **Moderate standalone ROI vs. strong bundle ROI.** Folding `sqlite` alone (`962 → 387`, saving `575` tok/turn) yields a `59.8%` reduction—useful in long 30-turn sessions, though far smaller than folding [MongoDB MCP](./mongodb.md) (`34,827` tok) or [Redis MCP](./redis.md) (`8,328` tok). When `sqlite` sits inside a multi-server workstation stack (like the 5-server baseline of `193` tools = `99,331` → `387` tok/turn, `99.6%` reduction), folding removes all `962` tokens at zero marginal microkernel cost.

---

## Layer 2 Breakdown: Unbounded `read_records` and Local SQLite State Bloat

In day-to-day agent debugging, SQLite token spikes come from **Layer 2 (`tools/call`)** rather than `tools/list`:

1. **`read_records` Without `limit` / `offset`:** Although `read_records` exposes optional `limit` and `offset` properties, neither is required in `inputSchema`. An agent inspecting a local `cache.db`, `analytics.sqlite`, or scraped dataset without `limit` pulls thousands of rows in a single JSON payload.
2. **Wide BLOB/JSON Text Columns via `query`:** Local SQLite databases frequently store serialized JSON payloads, HTML snapshots, or base64 blobs inside `TEXT` columns. A single `SELECT * FROM events LIMIT 25` can inject `30KB–100KB` of escaped JSON strings into conversation history.
3. **Repeated Schema Discovery (`get_table_schema`):** On multi-table local app databases (20–40 tables), agents often call `list_tables` followed by sequential `get_table_schema` calls, accumulating redundant column metadata turns.

### Practical SQLite Mitigation Checklist
- **Always supply `limit` and `offset` on `read_records`** (e.g., `limit: 20`), or use `query` with explicit column projection (`SELECT id, status, created_at` instead of `SELECT *`).
- **Avoid dumping `TEXT` payload blobs:** Inspect lengths first with `SELECT id, length(payload) FROM events LIMIT 10` before reading raw columns.
- **Cap oversized responses automatically:** Keep `hardfence mcp-diet`'s `>16KB` truncation rail active (with pagination hints) or place `Terse` in front when iterating across wide homogeneous row arrays.

---

## 6 MCP Token-Reduction Solutions Compared for SQLite Stacks

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront on large catalogs | Built-in (`defer_loading: true`), 0 extra processes | Zero middleware for pure-Claude workflows |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront (`--shrinkfit` >20k chars) | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Multi-client compression + HTTP/OAuth support |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | TPA quarantine + SARIF security scanning |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Isolates local DB tools from heavy SaaS/video workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; 40%–80%+ on row arrays | Python (`terse-mcp`) transparent stdio proxy | Lossless `__terse_table__` deduplication on `read_records` / `query` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **59.8%** on `mcp-sqlite` (`962 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | Zero-dep BM25 folding + `16KB` truncation rail + `token-autopsy` |

### Honest Architectural Tradeoffs
- **Anthropic `defer_loading` / Tool Search** avoids any local wrapper process inside Claude Code and the Anthropic API, though it cannot be reused in Cursor, Codex CLI, or Antigravity and leaves Layer 2 SQLite dumps uncompressed.
- **Atlassian `mcp-compressor`** strips schema noise and offers opt-in `--shrinkfit` (>20k chars) across `stdio` and Streamable HTTP/OAuth, at the cost of compiled Rust/PyO3/napi-rs dependencies and no session billing forensics.
- **`mcpproxy-go`** adds Tool Poisoning Attack (TPA) quarantine and an embedded Web UI, which is helpful when running third-party community servers but heavier than necessary if `mcp-sqlite` is your primary local server.
- **MetaMCP** isolates local DB servers into dedicated Web GUI workspaces, though Docker + Node.js + a backing database is overkill for a lightweight local SQLite file unless you already run MetaMCP centrally.
- **Terse** (`terse-mcp`) targets Layer 2 exclusively—ideal when `read_records` or `query` returns large arrays of uniform objects, though it never shrinks the `962`-token Layer 1 schema on its own.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** folds `mcp-sqlite` alongside your other `stdio` tools to `387` tokens/turn with zero dependencies and zero network calls. **Honest tradeoffs:** `hardfence` supports `stdio`-only today (no Web GUI, no remote Streamable HTTP or OAuth proxy), requires Python `3.11+`, and enforces a hard `>16KB` truncation ceiling with pagination hints rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Measure your local SQLite + companion MCP schemas offline (0 network calls)
uvx hardfence mcp-audit

# 2. Identify whether query/read_records payloads or schema prefixes dominate your bills
uvx hardfence autopsy --days 7
```

- **Standalone SQLite (`962` tok):** Folding saves `575` tokens/turn (`59.8%`); focus equally on passing `limit` + `offset` to `read_records` and keeping `TEXT` blob columns out of `SELECT *`.
- **Multi-server workspace:** Bundle `mcp-sqlite` inside `hardfence mcp-diet` (or `mcp-compressor` / `defer_loading`) so all `8` SQLite tools fold into the shared `387`-token microkernel and inherit the `>16KB` truncation safety rail.

---

## Frequently Asked Questions (FAQ)

### 1. Why did you probe `jparkerweb/mcp-sqlite` instead of the official Python `mcp-server-sqlite`?
During local stdio probing, the PyPI package `mcp-server-sqlite==2025.4.25` crashed immediately under Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`). The active JS/TS `jparkerweb/mcp-sqlite` (`npx -y mcp-sqlite :memory:`) initializes cleanly over `stdio` and reflects real-world usage.

### 2. What is the `Metadata noise` tag in SQLite MCP's benchmark?
All `8` tools in `jparkerweb/mcp-sqlite` include an MCP 2025 `execution: {"taskSupport": "forbidden"}` block that consumes `72` tokens (`7.5%` of the entire `962`-token server) without adding any schema information needed by the model to call SQLite.

### 3. Does `mcp-diet` save enough on `mcp-sqlite` to be worth using?
On `mcp-sqlite` alone (`962 → 387` tokens, `59.8%` reduction), it saves `575` tokens/turn plus adds the `>16KB` truncation safety rail against unbounded `read_records` calls. Its ROI climbs dramatically when `sqlite` shares the `387`-token microkernel with heavier database, browser, or SaaS servers.

### 4. Should I use `read_records` or `query` to minimize Layer 2 tokens?
Use `read_records` with explicit `limit` and `offset` for simple filtered lookups, and switch to `query` whenever you need column projection (to exclude wide `TEXT` or JSON columns) or `COUNT(*)` / `length()` pre-checks.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP Token Benchmark](./postgresql.md)
- [MySQL MCP Token Benchmark](./mysql.md)
- [MongoDB MCP Token Benchmark](./mongodb.md)
