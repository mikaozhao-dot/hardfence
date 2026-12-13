# Salesforce MCP (`@tsmztech/mcp-server-salesforce`) Token Benchmark: 7,351 Tokens/Turn Audit & Enterprise SObject Payload Risks

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/salesforce.md) | [Benchmarks Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Connecting an AI agent to Salesforce via `@tsmztech/mcp-server-salesforce` lets revenue-ops engineers and Apex developers inspect custom objects, run SOQL/SOSL queries, manage custom fields and permissions, deploy Apex triggers, and tail debug logs directly from Claude Code, Cursor, Codex CLI, or Antigravity.

At **15 tools and 7,351 raw tokens per turn** (averaging **490 tokens/tool**), Salesforce MCP sits in the mid-tier of Layer 1 schema weight. However, its schema combines inline JSON/SOQL tutorials with dense admin DDL enums, and in real enterprise Salesforce orgs its **Layer 2 (`tools/call`)** payloads—specifically 300–800+ field `describe` dumps, un-limited SOSL searches, and raw Apex debug logs—can exhaust a context window almost instantly.

---

## Audit Provenance & Key Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source** | **Local Workstation Probe** | Live local `stdio` `tools/list` probe (`mcp_probe.probe_server`) |
| **Upstream Target** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **Exposed Tools** | **15** | SObject metadata, SOQL/SOSL, DML, Apex classes/triggers, debug logs |
| **Raw Schema Cost (Turn 1)** | **7,351 tok/turn** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Average Tokens / Tool** | **490 tok/tool** | Almost evenly split between top descriptions (`48.9%`) and `inputSchema` |
| **Minified Schema Cost** | **3,685 tok/turn** | `-49.9%` after trimming inline JSON examples and docstrings |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tok/turn** | **94.7% reduction** (`mcp_discover` + `mcp_invoke` micro-kernel) |
| **Bloat Classification** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Top descriptions = `3,593` tok; `15` enums (`72` values); max depth `7` |

---

## Layer 1 Anatomy: Inline SOQL/SOSL Manuals & 17-Value DDL Field Enums

Probing `@tsmztech/mcp-server-salesforce` reveals a two-part Layer 1 tax across its 15 tools (91 total properties, `annotations` present on 7 of 15 tools):

1. **Inline JSON examples & SOQL/SOSL tutorials (`3,593` tok = 48.9% of total):** Five tools embed multi-paragraph usage manuals and JSON payload examples straight inside their top-level `description`: `salesforce_aggregate_query` (1,989 chars), `salesforce_manage_debug_logs` (1,471 chars with JSON examples), `salesforce_execute_anonymous` (1,263 chars), `salesforce_query_records` (1,121 chars), and `salesforce_search_all` (1,076 chars with SOSL JSON examples).
2. **Admin DDL enums & depth-7 SOSL trees (`3,199` tok in `inputSchema`):** `salesforce_manage_field` (**799 raw / 673 minified tokens**) packs 20 properties including a **17-value Salesforce field `type` enum** (`Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail`, etc.) plus a `deleteConstraint` enum—so minification barely shrinks it (`-15.8%`). Meanwhile, `salesforce_search_all` reaches **JSON depth 7** (`objects.items.properties.fields.items.type`) with a 7-value `withClauses.type` enum.

### Top 5 Heaviest Tools in `@tsmztech/mcp-server-salesforce`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | 1,989-char SOQL `GROUP BY` / aggregate tutorial & inline examples |
| 2 | `salesforce_search_all` | **836** | 406 | 1,076-char SOSL JSON example + depth-7 `objects`/`withClauses` schema |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 properties + **17-value** Salesforce DDL field `type` enum + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | 1,471-char description with JSON examples for user/level/log retrieval |
| 5 | `salesforce_query_records` | **536** | 214 | 1,121-char SOQL query guide and `fields`/`whereClause`/`orderBy` rules |

Schema minification trims `7,351 → 3,685` tokens (`-49.9%`) by stripping the inline tutorials, while lazy folding via `hardfence mcp-diet` drops the full 15-tool catalog to **387 tokens/turn (`-94.7%`)**.

---

## Layer 2 Risks: 800-Field SObject Explodes, Un-Limited SOSL & Megabyte Apex Logs

In production CRM orgs, Salesforce MCP's **Layer 2 (`tools/call`)** output easily dwarfs its 7,351-token schema:

1. **Enterprise `describe` explosions (`salesforce_describe_object`, `salesforce_search_objects`):** Mature Salesforce `Account`, `Opportunity`, or `Contact` SObjects routinely carry **300–800+ custom fields**. Calling `salesforce_describe_object` dumps the entire field metadata dictionary—including every picklist value array, formula flag, and relationship name—in a single multi-tens-of-kilobytes JSON response.
2. **Missing `limit` on `salesforce_search_all` & giant Apex debug logs (`salesforce_manage_debug_logs`):** Inspection of the probed schema confirms **`salesforce_search_all` has no top-level `limit` parameter**, and calling `salesforce_manage_debug_logs` with `includeBody=true` returns raw multi-megabyte Apex execution traces directly into model context.
3. **Unprojected SOQL record arrays (`salesforce_query_records`):** Querying broad `fields` arrays across hundreds of CRM records injects repetitive nested JSON attributes that replay on every subsequent turn.

### Practical Salesforce Hygiene Rules

- **Aggregate before listing:** Run `salesforce_aggregate_query` (`COUNT()`, `SUM()`, grouped summaries) first, then call `salesforce_query_records` with a strict `fields` projection and small `limit`.
- **Keep `includeBody=false` initially:** List debug log IDs with `salesforce_manage_debug_logs` using `includeBody=false`, then fetch only the exact target `logId` behind a `16KB` truncation guard.
- **Guard `salesforce_describe_object`:** Expect huge outputs on `Account`/`Opportunity` and rely on `16KB` response capping (or `Terse` structural serialization for repetitive SOQL record lists).

---

## 6 MCP Token-Reduction Solutions Compared

On a multi-server engineering stack (where 5 resident servers totaling **193 tools = 99,331 tok/turn** fold to **387 tok/turn**, `-99.6%`) or a dedicated CRM + dev stack, six real tools offer distinct tradeoffs:

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra proxies | Native zero-proxy lazy loading inside Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in cap | Claude Code, Cursor, Codex, Antigravity | 70%–97% upfront schema reduction | Rust core + Python / TS / Rust CLI | Supports `stdio`, Streamable HTTP, OAuth, and `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | BM25 discovery + Tool Poisoning Attack (TPA) quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker + DB + Web GUI | Visual separation between CRM Admin and Coding workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any `stdio` MCP client | 40%–80%+ (59.1% on GitHub API JSON) | Python `terse-mcp` transparent proxy | Lossless `__terse_table__` deduplication on SOQL record arrays & field lists |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB` Cap + Audit | Any `stdio` MCP client | **94.7%** on Salesforce (7,351 → **387** tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | `<0.2ms` BM25 folding, `16KB` Apex-log/describe cap, offline session forensics |

### Solution Breakdown & Honest Tradeoffs

1. **Anthropic Tool Search (`defer_loading`):** Defers heavy DDL/Apex tools (`salesforce_manage_field`, `salesforce_write_apex`) until requested inside Claude Code (~85% upfront savings). *Tradeoff:* Bound strictly to Claude/Anthropic API and leaves 800-field `describe` dumps uncompressed.
2. **Atlassian Labs `mcp-compressor`:** Strips Salesforce's inline SOQL/SOSL tutorials cleanly and offers `--shrinkfit` (>20,000 chars) recoverable shrinking when `salesforce_describe_object` overflows. *Tradeoff:* Relies on compiled native binaries and lacks offline session billing forensics.
3. **`mcpproxy-go`:** Strong choice for enterprise RevOps teams mixing Salesforce with community MCPs thanks to **TPA quarantine** and SARIF security checks. *Tradeoff:* Daemon lifecycle overhead and no lossless Layer 2 JSON compression on SOQL query rows.
4. **MetaMCP:** Separates `"Salesforce Ops"` from `"Frontend/Backend Dev"` via Web GUI namespaces so you never carry 7,351 CRM tokens while writing unrelated code. *Tradeoff:* Requires Docker/Node.js + database and does **not** fold schemas inside an active workspace.
5. **Terse:** Directly attacks Salesforce's **Layer 2** repetition—compressing hundreds of identical field objects in `salesforce_describe_object` or record objects in `salesforce_query_records` via `__terse_table__` without losing a single field name. *Tradeoff:* Does not reduce the 7,351-token Turn-1 schema tax on its own.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Collapses Salesforce's 15 tools from **7,351 → 387 tokens/turn (-94.7%)**, stops multi-megabyte `includeBody=true` Apex debug logs or 800-field `describe` dumps at `16KB` (`16,384` bytes), and flags historical cache collapses via `token-autopsy`. *Honest tradeoffs:* `stdio`-only today (no Web GUI and no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and enforces a hard `>16KB` truncation ceiling rather than Terse-style lossless encoding.

---

## 60-Second Self-Audit & Salesforce Mitigation Playbook

```bash
# 1. Measure Salesforce + co-mounted MCP schema cost offline (0 network calls)
uvx hardfence mcp-audit

# 2. Check the last 7 days for SObject describe / Apex debug log response snowballs
uvx hardfence autopsy --days 7
```

- **Keep admin DDL schemas off Turn 1:** Wrap `@tsmztech/mcp-server-salesforce` behind **`hardfence mcp-diet`** (or **`mcp-compressor`** / **`defer_loading`**) so `salesforce_manage_field` (`799` tok) and `salesforce_aggregate_query` (`899` tok) only load when needed.
- **Tame enterprise orgs:** Always pair `mcp-diet`'s `16KB` cap with `salesforce_aggregate_query` first, `includeBody=false` on debug logs, and **Terse** if you run heavy multi-row SOQL exports.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `@tsmztech/mcp-server-salesforce` average 490 tokens/tool with only 15 tools?
Nearly half (`3,593` of `7,351` tokens = `48.9%`) is inline SOQL/SOSL tutorials and JSON usage examples embedded inside tool descriptions (`salesforce_aggregate_query` has 1,989 chars alone), while `inputSchema` (`3,199` tok) carries depth-7 search trees and a 17-value Salesforce field `type` enum in `salesforce_manage_field`.

### 2. Why is `salesforce_describe_object` so dangerous in real Salesforce orgs?
Production `Account`, `Opportunity`, and `Contact` objects often accumulate 300–800+ custom fields and long picklist arrays. A single unguarded `salesforce_describe_object` call returns tens of kilobytes of JSON metadata that keeps replaying on every subsequent turn.

### 3. Does `salesforce_search_all` support pagination or `limit`?
No—probing its `inputSchema` shows `salesforce_search_all` has no top-level `limit` parameter. Use `salesforce_query_records` (which supports `limit` and explicit `fields` projection) whenever you need bounded results, and keep a `16KB` truncation rail active.

### 4. Should I stack `Terse` with `hardfence mcp-diet` for Salesforce?
Yes, if your workflow repeatedly inspects large SOQL query arrays (`salesforce_query_records`) or custom field metadata under `16KB`–`50KB`. `mcp-diet` cuts Turn-1 schemas by `94.7%` (`7,351 → 387` tok), while `Terse` losslessly deduplicates repeated CRM keys in Layer 2 outputs.

---

## Related Benchmarks

- [Benchmarks Home](../index.md)
- [50 MCP Tools Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer CRM & Ops Benchmarks: [HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
