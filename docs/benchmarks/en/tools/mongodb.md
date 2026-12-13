# MongoDB MCP (`mongodb-js/mongodb-mcp-server`) Token Cost Benchmark & Optimization Guide

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/mongodb.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Among all 7 database MCP servers benchmarked in Category 3, the official [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`mongodb-mcp-server@3.5.0`) is in a weight class of its own. Its full catalog registers **49 tools** consuming **`34,827` raw tokens per turn**—averaging **`711` tokens per tool**, more than **4×** the per-tool footprint of [PostgreSQL MCP](./postgresql.md) (`161` tok/tool) or [Redis MCP](./redis.md) (`154` tok/tool), and nearly **20×** the entire [BigQuery MCP](./bigquery.md) server (`1,964` tok).

Inspecting the raw JSON Schema serialized by `@modelcontextprotocol/server` explains why simple docstring trimming barely makes a dent: **`91.0%` of the entire server (`31,700` of `34,827` tokens) lives inside `inputSchema`**, not `description`. Even after running `minify_tool_schema()`, MongoDB still weighs **`16,233` tokens/turn**—larger than most entire multi-server stacks. Only full Layer 1 lazy discovery via `hardfence mcp-diet` collapses the catalog down to **`387` tokens/turn (`98.9%` reduction)**.

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | `npm mongodb-mcp-server@3.5.0` full `AllTools` catalog via `McpServer.listTools()` |
| **Measurement Source** | **Public Repo Schema Extraction** | Extracted from [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`commit e4e0374936e6a3f087a88993513828a758cb71f4`) |
| **Exposed Tools** | **49** *(27 core without Atlas creds)* | Full MongoDB + Atlas + Atlas Local + Assistant (`49` > Cursor's `40`-tool ceiling) |
| **Raw `tools/list` Footprint** | **34,827 tok/turn** | `2,228` description tok + **`31,700` `inputSchema` tok (91.0%)** (`711` avg/tool) |
| **Minified Schema Footprint** | **16,233 tok/turn** | `-53.4%` via `minify_tool_schema()`, yet still `>16k` tokens due to `oneOf`/`anyOf` ASTs |
| **Folded (`hardfence mcp-diet`)** | **387 tok/turn** | **98.9% reduction** (`mcp_discover` + `mcp_invoke` fixed microkernel) |
| **Bloat Classification** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Single tool `atlas-streams-build` alone is `5,495` tokens |

Note on runtime configuration: without Atlas API credentials, `mongodb-mcp-server` registers `27` core MongoDB tools by default; enabling full Atlas + Atlas Local + Assistant toolsets brings the catalog to `49` tools (`34,827` tokens) and breaches Cursor's 40-tool ceiling.

---

## Layer 1 Breakdown: 89-Property Streams Mega-Tools & Deep Query ASTs

In `mongodb-mcp-server`, just six tools account for over **64% (`22,313` of `34,827` tokens)** of the entire catalog:

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5,495** | 2,180 | `197` desc / `5,279` `inputSchema` | **89 nested properties**, **15 enums (62 values)**, 5 `anyOf` multi-cloud connection schemas (Kafka, Cluster, S3, Https, AWSKinesisDataStreams, Databricks OAuth) |
| `export` | **3,590** | 954 | `19` desc / `3,556` `inputSchema` | `oneOf` `exportTarget` embeds the full `find` + `aggregate` pipeline + `$vectorSearch` AST (JSON nesting depth `21`, logical depth `11`) |
| `explain` | **3,578** | 1,017 | `56` desc / `3,507` `inputSchema` | `oneOf` `method` embeds full `find` + `aggregate` + `count` + `$vectorSearch` AST (`35` props, JSON nesting depth `21`) |
| `atlas-streams-manage` | **3,440** | 1,820 | `107` desc / `3,314` `inputSchema` | **79 properties**, **11 enums (45 values)**, 5 `anyOf` blocks for lifecycle, autoscaling, checkpoints, and DLQ |
| `create-index` | **3,311** | 941 | `9` desc / `3,285` `inputSchema` | **27 properties**, `4` enums (`11` values), `oneOf` branches for classic vs. Atlas Search / Vector Search index definitions (`depth 14`) |
| `aggregate` | **2,899** | 595 | `13` desc / `2,869` `inputSchema` | `22` properties, full `$vectorSearch` + `$search` stage unions (`depth 14`) |

Inspecting these numbers exposes three critical facts for production engineering:
1. **Prompt Caching Is Brittle at `34,827` Tokens:** If you mount MongoDB alongside even a modest dev stack (say [PostgreSQL MCP](./postgresql.md), [Redis MCP](./redis.md), and GitHub), any 5-minute TTL expiry, subagent spawn, or MCP reconnect triggers a massive cache miss—and on a `49`-tool catalog, attention dilution makes parameter hallucinations far more likely inside `aggregate` and `create-index`.
2. **Minification Alone Cannot Save MongoDB:** Even with every redundant description stripped (`16,233` minified tokens), MongoDB's `oneOf`/`anyOf` Zod-to-JSON-Schema unions remain nearly half as big as the entire 5-server video workstation baseline (`193` tools = `99,331` → `387` tok/turn, `99.6%` reduction). Lazy per-turn folding is mandatory.
3. **Tool Pruning Helps Even Before Folding:** If you never use Atlas Streams or Atlas cluster provisioning, disabling those toolsets trims the surface from `49` down to `27` core tools before folding the remaining `find`/`aggregate`/`explain` ASTs down to `387` tokens.

---

## Layer 2 Breakdown: Unprojected BSON Documents & `explain` Trees

MongoDB's schemaless flexibility creates dangerous **Layer 2 (`tools/call`)** traps even when `responseBytesLimit` exists in several schemas:

1. **Unprojected `find` and `aggregate` Documents:** Production MongoDB documents frequently carry embedded arrays, audit logs, Stripe webhooks, or vector embeddings. Calling `find` without an explicit `projection` and tight `limit` returns multi-kilobyte EJSON documents on every matching record.
2. **Polymorphic `collection-schema` Sampling:** Running `collection-schema` with a large `sampleSize` over heterogeneous collections produces sprawling nested type trees across dozens of optional subfields.
3. **`explain` with Verbose Execution Stats:** Asking `explain` for `allPlansExecution` verbosity returns complete winning-plan + rejected-plan candidate trees, index bounds, and execution stage stats.
4. **Accidental `export` Payloads:** Streaming large query exports back through model context instead of bounded files or `responseBytesLimit` caps quickly blows past `16KB–50KB`.

### Practical MongoDB Mitigation Checklist
- **Always pass `projection`, `limit`, and `responseBytesLimit`:** Restrict `find` and `aggregate` (`$project`, `$limit`) to the exact fields needed.
- **Keep `sampleSize` small on `collection-schema`:** Sample `10–25` documents first before inspecting edge records.
- **Default `explain` to `queryPlanner` or `executionStats`:** Reserve `allPlansExecution` only for active index-selection regressions.
- **Use Layer 2 safeguards:** Keep `hardfence mcp-diet`'s `>16KB` truncation rail active as a hard ceiling, or stack `Terse` when iterating across repetitive BSON document arrays.

---

## 6 MCP Token-Reduction Solutions Compared for MongoDB Stacks

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local proxy in Claude-only environments |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront (`--shrinkfit` >20k chars) | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Handles deep Zod `inputSchema` hiding + remote HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | Bypasses 40/128-tool caps + TPA quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Keeps 34k-tok MongoDB out of non-DB workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; 40%–80%+ on JSON arrays | Python (`terse-mcp`) transparent stdio proxy | Deduplicates repetitive BSON/EJSON arrays losslessly |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **98.9%** on MongoDB (`34,827 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | `<0.2ms` BM25 folding + `16KB` truncation + `token-autopsy` |

### Honest Architectural Tradeoffs
- **Anthropic `defer_loading` / Tool Search** defers MongoDB's `49` schemas cleanly inside Claude Code and the Anthropic API without extra local processes, but fails to carry over to Cursor, Codex CLI, or Antigravity and leaves unprojected `find`/`aggregate` outputs uncompressed.
- **Atlassian `mcp-compressor`** collapses `mongodb-mcp-server`'s `31,700`-token `inputSchema` wall behind `get_tool_schema` + `invoke_tool` across both `stdio` and Streamable HTTP/OAuth, though it brings compiled Rust/PyO3/napi-rs dependencies and lacks offline session billing autopsy.
- **`mcpproxy-go`** indexes all `49` tools via BM25 while bypassing Cursor's 40-tool ceiling and applying TPA security quarantine, at the cost of managing a persistent Go daemon and Web UI.
- **MetaMCP** lets you isolate MongoDB inside a dedicated `"NoSQL-Ops"` Docker/Node.js workspace so daily coding sessions pay `0` MongoDB tokens—yet inside that `"NoSQL-Ops"` workspace, all `34,827` tokens still load upfront unless combined with per-turn folding.
- **Terse** (`terse-mcp`) shines on Layer 2 when `find` or `aggregate` returns homogeneous arrays of MongoDB documents (`__terse_table__`), but cannot reduce the `34,827`-token Turn-1 schema tax on its own.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** cuts `mongodb-mcp-server` from `34,827` to `387` tokens/turn (`98.9%` reduction) with zero external dependencies and AST-verified zero network calls. **Honest tradeoffs:** `hardfence` is `stdio`-only today (no Web UI, no remote Streamable HTTP or OAuth proxy), requires Python `3.11+`, and enforces a hard `>16KB` truncation ceiling rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Measure whether MongoDB is running in 27-tool core or 49-tool full Atlas mode
uvx hardfence mcp-audit

# 2. Check historical sessions for prompt-cache misses & Layer 2 BSON payload spikes
uvx hardfence autopsy --days 7
```

- **Mandatory Layer 1 Folding:** Never leave `34,827` tokens (`49` tools) raw in `.mcp.json`; fold via `hardfence mcp-diet` (`387` tok/turn), `mcp-compressor`, `mcpproxy-go`, or Claude `defer_loading`.
- **Disable Unused Atlas Toolsets + Enforce Projections:** Strip Atlas Streams if unused, and mandate `projection` + `limit` + `responseBytesLimit` on every `find`/`aggregate` call.

---

## Frequently Asked Questions (FAQ)

### 1. Why is `mongodb-mcp-server` 34,827 tokens—so much larger than PostgreSQL or Redis?
Unlike [PostgreSQL MCP](./postgresql.md) (`1,286` tok) or [Redis MCP](./redis.md) (`8,328` tok, mostly docstrings), `mongodb-mcp-server` packs **`31,700` tokens (91.0%) inside deeply nested `inputSchema` ASTs**: `atlas-streams-build` alone uses `5,495` tokens across `89` properties and `15` enums, while `export` (`3,590` tok) and `explain` (`3,578` tok) embed full `find`/`aggregate`/`$vectorSearch` unions inside `oneOf` branches.

### 2. Will schema minification alone fix MongoDB MCP token bloat?
No. Even after `minify_tool_schema()` strips whitespace and descriptions, MongoDB still consumes **`16,233` tokens/turn** (`49` tools)—still exceeding Cursor's 40-tool ceiling and consuming ~42× more tokens than `hardfence mcp-diet`'s `387`-token folded microkernel.

### 3. Does `mongodb-mcp-server` always expose 49 tools?
`49` tools (`34,827` tokens) is the full `AllTools` catalog including Atlas, Atlas Local, and Assistant modules. If you omit Atlas API credentials, `27` core MongoDB tools register by default—which still contains heavy `export`, `explain`, `create-index`, and `aggregate` schemas that benefit heavily from folding.

### 4. How do I stop `find` and `aggregate` from overflowing my context window?
Always specify `projection` (or `$project`), `limit`, and `responseBytesLimit` in queries, keep `hardfence mcp-diet`'s `16KB` truncation rail enabled, and stack `Terse` if your workflow needs lossless compression across large homogeneous document arrays.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP Token Benchmark](./postgresql.md)
- [Redis MCP Token Benchmark](./redis.md)
- [Supabase MCP Token Benchmark](./supabase.md)
