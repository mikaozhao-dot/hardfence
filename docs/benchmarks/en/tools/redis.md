# Redis MCP (`redis/mcp-redis`) Token Cost Benchmark & Optimization Guide

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/redis.md) | [Benchmarks Index](../index.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Redis looks deceptively simple until you connect an agent to the official [`redis/mcp-redis`](https://github.com/redis/mcp-redis) server. Rather than exposing a generic `redis_command` pass-through, `redis/mcp-redis` registers **54 separate data-structure and vector-search tools**—consuming **`8,328` raw tokens on Turn 1** before a single key is inspected.

Extracting the exact tool definitions from `src/tools/*.py` reveals a textbook **docstring-driven bloat signature**: **`57.2%` of the entire server (`4,767` of `8,328` tokens) is verbose English prose inside `description` blocks**, compared to only `2,566` tokens in `inputSchema`. Folding `redis/mcp-redis` behind `hardfence mcp-diet` collapses Turn-1 schema overhead from **`8,328 → 387` tokens/turn (`95.4%` reduction)** while adding a `>16KB` safety rail against runaway `hgetall`, `scan_all_keys`, and vector embedding dumps.

---

## Benchmark Snapshot & Data Provenance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Target Server** | `Redis MCP (redis/mcp-redis)` | Official Redis Python MCP covering 8 data/search families (`src/tools/*.py`) |
| **Measurement Source** | **Public Repo Schema Extraction** | Extracted from [`redis/mcp-redis`](https://github.com/redis/mcp-redis) (`commit 31b33bf82fef14bdd7121c08f75832d0b8d003d6`) |
| **Exposed Tools** | **54** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Vector & Hybrid Search, Server Info |
| **Raw `tools/list` Footprint** | **8,328 tok/turn** | `4,767` description tok (`57.2%`) + `2,566` `inputSchema` tok (`154` avg/tool) |
| **Minified Schema Footprint** | **4,262 tok/turn** | `-48.8%` via `minify_tool_schema()` (huge drop from stripping Python `Args:` / `Returns:` prose) |
| **Folded (`hardfence mcp-diet`)** | **387 tok/turn** | **95.4% reduction** (`mcp_discover` + `mcp_invoke` fixed microkernel) |
| **Bloat Classification** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Also exceeds Cursor's 40-tool ceiling (`54 > 40`) when mounted directly |

---

## Layer 1 Breakdown: 54 Per-Structure Tools & 57.2% Docstring Prose

Because `redis/mcp-redis` maps every Redis primitive to its own typed FastMCP tool—Hashes (`hset`, `hget`, `hdel`, `hgetall`, `hexists`), JSON (`json_set`, `json_get`, `json_del`), Lists (`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`), Sets (`sadd`, `srem`, `smembers`), Sorted Sets (`zadd`, `zrange`, `zrem`), Streams (`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`), Pub/Sub (`publish`, `subscribe`, `psubscribe`), and Redis 8 Vector/Hybrid Search—both tool count (`54`) and Python docstring verbosity compound rapidly:

| Tool Name | Raw Tokens | Minified Tokens | Description / Schema Split | Structural Driver |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | `440` desc / `62` `inputSchema` | 440-token warning docstring (`Args:`, `Returns:`, pagination examples) over just 3 simple parameters (`pattern`, `count`, `cursor`) |
| `hybrid_search` | **518** | 173 | `360` desc / `132` `inputSchema` | 360-token prose guide + 6 parameters (`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |
| `create_vector_index_hash` | **351** | 130 | `236` desc / `91` `inputSchema` | 236-token docstring + 5 index configuration parameters (`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`) |
| `search_redis_documents` | **341** | 73 | `288` desc / `28` `inputSchema` | 288-token prose explaining RediSearch query syntax around a single `question` string property |
| `vector_search_hash` | **288** | 165 | `152` desc / `115` `inputSchema` | Vector KNN query (`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |

Three technical takeaways stand out:
1. **Cursor 40-Tool Ceiling Breach:** At `54` tools, mounting `redis/mcp-redis` raw already surpasses Cursor's 40-tool ceiling before you add PostgreSQL, GitHub, or browser tools.
2. **Minification Cuts Nearly Half (`8,328 → 4,262`), Folding Cuts 95.4% (`8,328 → 387`):** Because `scan_keys` spends `440` tokens on prose around a `62`-token schema (`530 → 103` minified), docstring stripping helps significantly—yet `4,262` tokens across `54` tools still pollutes attention and breaches tool-count limits unless folded behind lazy discovery.
3. **High-Dimensional Vector Overlap:** Tools like `hybrid_search` and `vector_search_hash` share nearly identical parameter clusters, creating unnecessary attention contention when all `54` tools sit in the system prefix simultaneously.

---

## Layer 2 Breakdown: Keyspace Scans, `hgetall`, and Float Vector Dumps

Even after compressing Layer 1, **Layer 2 (`tools/call` responses)** in Redis can wipe out context windows in one bad call:

1. **`scan_all_keys` & Unbounded `scan_keys`:** Calling `scan_all_keys` with a broad `pattern` (`*`) or omitting narrow prefixes on a cache with 50,000 session keys floods the transcript with thousands of key strings.
2. **`hgetall`, `lrange`, `xrange`, and `json_get`:** Reading a hot Redis Stream (`xrange`), full cache Hash (`hgetall`), or nested RedisJSON document (`json_get`) without field filtering returns megabytes of session blobs or event payloads.
3. **Raw Float Embedding Arrays in Vector Search:** Calling `vector_search_hash` or `hybrid_search` without explicitly restricting `return_fields` often returns the stored `vector_field` itself—dumping 1,536-dimensional floating-point arrays (`[0.012483, -0.049120, ...]`) per matched document directly into LLM context!

### Practical Redis Mitigation Checklist
- **Always pass `return_fields` on `vector_search_hash` / `hybrid_search`:** Explicitly exclude the embedding vector column and request only IDs and short text metadata.
- **Prefer cursor-based `scan_keys` over `scan_all_keys`:** Use narrow `pattern` prefixes (e.g., `session:user:*`) and small `count` values (`20–50`).
- **Use `hget` / bounded `lrange` / `xrange` windows:** Avoid `hgetall` on wide feature-store hashes; bound `lrange` (`start=0, stop=20`) and `xrange` counts.
- **Keep a Layer 2 circuit breaker active:** `hardfence mcp-diet`'s `>16KB` truncation rail stops accidental keyspace or embedding dumps from ruining a session; for large repetitive hash/stream arrays under 50KB, stack `Terse` for lossless deduplication.

---

## 6 MCP Token-Reduction Solutions Compared for Redis Stacks

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local proxy in Claude-only stacks |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront (`--shrinkfit` >20k chars) | Rust core; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Strips `redis/mcp-redis` verbose Python docstrings cleanly |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | BM25 search over 54 tools + TPA quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + backing DB + Web GUI | Separates Redis/cache debugging from coding workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 59.1% on GitHub JSON; 40%–80%+ on structured lists | Python (`terse-mcp`) transparent stdio proxy | Compresses large `xrange` / `json_get` / `client_list` JSON |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **95.4%** on `mcp-redis` (`8,328 → 387`); **99.6%** on 193-tool 5-server stack (`99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps, 0 network calls | `<0.2ms` BM25 folding + `16KB` dump cap + `token-autopsy` |

### Honest Architectural Tradeoffs
- **Anthropic `defer_loading` / Tool Search** removes ~85% of the `8,328`-token Redis catalog inside Claude Code / Messages API with zero local processes, but is locked to Anthropic and does not protect against `scan_all_keys` or embedding vector dumps.
- **Atlassian `mcp-compressor`** shines on docstring-heavy servers like `redis/mcp-redis` (turning `4,767` tokens of Python prose into compact facades across `stdio` or remote Streamable HTTP/OAuth), though it requires compiled Rust/PyO3/napi-rs packages and lacks offline session billing autopsy.
- **`mcpproxy-go`** eliminates Cursor's 40-tool limit on Redis's 54 tools while adding Tool Poisoning Attack (TPA) quarantine, at the cost of managing a background Go daemon and Web UI.
- **MetaMCP** lets teams isolate Redis into a dedicated `"Infra-Debug"` workspace in Docker/Node.js, though inside that workspace all `54` tools still load in full unless paired with per-turn folding.
- **Terse** (`terse-mcp`) targets Layer 2 (`xrange`, `hgetall`, `client_list` JSON payloads), leaving all `8,328` Layer 1 schema tokens intact unless stacked behind a Layer 1 folder.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** folds all `54` Redis tools (alongside any co-mounted DB/dev MCPs) down to `387` tokens/turn (`95.4%` reduction) with zero external dependencies and AST-audited zero network calls. **Honest tradeoffs:** `hardfence` is `stdio`-only today (no Web GUI, no remote Streamable HTTP/OAuth proxy), requires Python `3.11+`, and enforces a hard `>16KB` response truncation rail rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Verify exact Layer 1 token weight of your Redis + companion MCPs offline
uvx hardfence mcp-audit

# 2. Check last 7 days of sessions for cache misses or large Layer 2 Redis dumps
uvx hardfence autopsy --days 7
```

- **Always fold `redis/mcp-redis` on Layer 1:** Cutting `54` tools (`8,328` tok) down to `387` tok (`95.4%`) keeps you safely under Cursor's 40-tool cap and eliminates docstring bloat.
- **Enforce `return_fields` and cursor limits on Layer 2:** Combine `mcp-diet`'s `16KB` rail with narrow `scan_keys` patterns and explicit `return_fields` in vector searches.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `redis/mcp-redis` use 8,328 tokens when Redis commands are short?
Because `redis/mcp-redis` creates **54 separate tools** across Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, and Vector Search, and embeds **`4,767` tokens (57.2%) of verbose prose docstrings** (`scan_keys` alone carries a 440-token description around a 62-token schema).

### 2. Does `redis/mcp-redis` hit Cursor's 40-tool limit?
Yes. With `54` tools, `redis/mcp-redis` exceeds Cursor's 40-tool ceiling on its own. Wrapping it behind `hardfence mcp-diet` (or `mcp-compressor` / `mcpproxy-go`) reduces the client-visible tool count to `2` meta-tools (`387` tokens/turn).

### 3. Why can `vector_search_hash` and `hybrid_search` blow up Layer 2 context so fast?
If you omit `return_fields`, Redis returns the raw stored `vector_field`—hundreds or thousands of floating-point numbers per matched record—in addition to text fields. Always pass `return_fields` excluding vector arrays.

### 4. Is schema minification enough for Redis MCP, or do I still need folding?
Minification cuts `redis/mcp-redis` nearly in half (`8,328 → 4,262` tokens, `-48.8%`) by stripping docstrings, which helps—but still leaves all `54` tools active. Folding (`8,328 → 387`, `95.4%`) both saves another `3,875` tokens/turn and keeps your client under tool-count caps.

---

## Related Benchmarks
- [50 MCP Tools Measured Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP Token Benchmark](./postgresql.md)
- [MongoDB MCP Token Benchmark](./mongodb.md)
- [Supabase MCP Token Benchmark](./supabase.md)
