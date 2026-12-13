[简体中文](../../zh-CN/tools/linear.md) | [All 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# Linear MCP Token Cost Benchmark: Why 198 Tools Burn 77,477 Tokens/Turn & How to Cut It by 99.5%

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

Connecting an AI coding agent directly to Linear turns sprint triage, issue decomposition, release tracking, and engineering documentation updates into a closed-loop workflow. Yet when teams wire the popular `@tacticlaunch/mcp-linear` server into Claude Code, Cursor, Codex CLI, or Antigravity, they immediately encounter two painful surprises: **every conversation turn starts with 77,477 tokens of static `tools/list` schema overhead**, and clients with strict tool-count ceilings—such as Cursor's 40-tool limit and OpenAI/VS Code's 128-function limit—reject or silently truncate the catalog before a single issue is queried.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Local Workstation Probe` (`local_measured`)
- **Evidence Reference:** Local stdio probe (`mcp_probe.probe_server`): `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (identical across every benchmark in this matrix)
- **Server Variant Note:** Measurements below cover `@tacticlaunch/mcp-linear` (`198` tools). Lighter or hosted alternatives have very different footprints: [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) exposes just `5` core issue tools, while Linear's official hosted MCP runs over remote HTTP at `https://mcp.linear.app/mcp`.

| Metric | Value | Notes |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **198** | Exceeds Cursor 40-tool cap (4.95x) and OpenAI/VS Code 128-tool cap (1.55x) |
| **Raw Schema Weight (`raw_tokens`)** | **77,477** tok/turn | `583,744` raw UTF-8 JSON bytes sent on Turn 1 before user input |
| **Average Weight (`avg_tokens_per_tool`)** | **391** tok/tool | Driven by response schemas rather than tool prose |
| **Minified Weight (`minified_tokens`)** | **29,473** tok/turn | `-62.0%` via `minify_tool_schema()`, yet still 198 tools in `tools/list` |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-99.5%** | `77,477 -> 387` tokens/turn |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `outputSchema` alone accounts for `50.3%` of raw weight |

To put `77,477` tokens/turn in perspective: on a reference 5-server creative/dev workstation (`davinci-resolve` `37` tools / `39,780` tok, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471`), five entire servers total **193 tools = 99,331 tok/turn** (`387` tok/turn folded, `-99.6%`). Mounting `@tacticlaunch/mcp-linear` alone consumes **78% of that entire five-server budget**—and exceeds a standalone `comfy-mcp` server (`39` tools ≈ `19,341` tok/turn) by `4x`.

---

## Why Linear Burns 77,477 Tokens/Turn: Two-Layer Cost Breakdown

### Layer 1: `tools/list` Schema Bloat & Metadata Duplication

Inspecting the raw `tools/list` payload from `@tacticlaunch/mcp-linear` reveals an unusual culprit. Most bloated MCP servers suffer from multi-paragraph prompt-engineering docstrings; in `@tacticlaunch/mcp-linear`, tool descriptions total only **2,749 tokens** across all 198 tools (~14 tokens per tool). The real `77,477`-token explosion comes from three structural sources:

1. **`outputSchema` on 198/198 tools (`38,938` tokens — `50.3%` of raw weight):** Every single tool declares a verbose JSON `outputSchema` describing nested return objects, status fields, and timestamp wrappers, even though standard LLM tool-calling loops primarily inspect `inputSchema` to populate arguments.
2. **`annotations` on 198/198 tools (`5,435` tokens — `7.0%` of raw weight):** Each tool repeats `readOnlyHint`, `destructiveHint`, `idempotentHint`, and `openWorldHint` blocks. Combined, `outputSchema` + `annotations` consume **44,373 tokens (`57.3%`)** before any input parameter is defined.
3. **19+ domain sprawl & deep filter trees (`24`+ administrative surfaces):** The catalog spans `Issue` (`33` tools), `Project` (`18`), `Customer` (`14`), `Document` (`13`), `Initiative` (`13`), `Team` (`12`), `OAuth` (`10`, including `linear_createManagedOAuthApplication` and secret rotation endpoints), `Cycle` (`7`), `Webhook` (`6`), `Roadmap` (`5`), `Release` / `ReleasePipeline`, and `AuditEvents`. Most coding sessions touch 4–6 issue/comment tools, yet every turn pays for OAuth application administration and customer-tier CRUD.

#### Top 5 Heaviest Tools in `@tacticlaunch/mcp-linear`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Structural Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2,098** | **731** | `7,305`-byte schema embedding a 7-way `dates` object (`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`), each repeating `{after, before, on}` sub-schemas |
| 2 | `linear_updateDocument` | **1,134** | **455** | Full `outputSchema` mirror + multi-field document metadata and Markdown body parameters |
| 3 | `linear_createManagedOAuthApplication` | **1,016** | **556** | Administrative OAuth scope arrays, callback URI validation, and verbose output contract |
| 4 | `linear_createDocument` | **971** | **380** | Nested project/initiative/team linkage fields plus full document `outputSchema` |
| 5 | `linear_getDocuments` | **920** | **301** | Pagination, filter predicates, and nested document list `outputSchema` |

Why doesn't provider **Prompt Caching** erase this cost? While caching discounts rapid consecutive turns, engineering workflows repeatedly break the 5-minute cache TTL: switching branches, waiting on CI runs or local test suites, spawning subagents (each cold-starting the `77,477`-token prefix), or hitting context compaction all force full uncached input or cache-write charges. Worse, `198` active tool schemas remain inside the model's attention window, diluting parameter accuracy and breaking client caps (`40` in Cursor, `128` in OpenAI/VS Code).

### Layer 2: `tools/call` Response Snowball

Once an agent queries issues or documents, **Layer 2** takes over. Unbounded `linear_searchIssues`, `linear_getIssues`, `linear_getProjectIssues`, or `linear_getDocuments` calls return rich GraphQL-derived JSON arrays—complete with full Markdown descriptions, nested assignee/creator objects, state metadata, label arrays, and comment histories. Every payload appended to the message transcript is **replayed on every subsequent turn** until compaction. Even a modest three-call triage sequence (`searchIssues` -> `getIssueById` -> `getComments`) can add `15,000–40,000` tokens of sticky conversation history.

---

## Fair Comparison: 6 MCP Token-Reduction Tools

Choosing the right mitigation depends on your MCP client mix, transport (`stdio` vs. hosted HTTP), and whether Layer 1 schemas or Layer 2 JSON payloads dominate your bill:

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Server-side Anthropic API / Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Vendor-locked to Anthropic API & Claude Code (no Cursor, Codex CLI, Antigravity); no Layer 2 response compression |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade; tunable compression + opt-in `--shrinkfit` (>20,000 chars) | **70%–97%** upfront reduction | Native Rust/PyO3/napi-rs binary dependencies; no offline non-MCP session billing autopsy or cache-collapse forensics |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + Tool Poisoning Attack (TPA) quarantine & SARIF | High upfront BM25 reduction (bypasses 40/128 caps) | Persistent daemon + quarantine approval workflow adds operational weight; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isolates servers into Namespaces/Workspaces with per-tool toggles & unified endpoints | Depends on manual split/toggles | Requires Docker/Node.js + DB; no automatic per-turn BM25 folding inside a workspace; upstream README notes maintenance delays |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`, round-trip verified) + cross-call deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **Does not fold Layer 1 schemas** (all 198 Linear tools and `77,477` tokens remain upfront unless stacked with a Layer 1 folder) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) via `<0.2ms` Okapi BM25 + `minify_tool_schema()` + `16KB` cap + `token-autopsy` | **99.5%** on Linear (`77,477 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (no Web GUI, Streamable HTTP, or OAuth proxy for `mcp.linear.app/mcp`); requires **Python >=3.11**; hard **`16KB` (`16,384 B`) truncation** instead of Terse lossless serialization |

### Where Alternatives Outperform `hardfence` on Linear

Be pragmatic about transport and capability boundaries:
- If your team connects to Linear's **official hosted HTTP MCP (`https://mcp.linear.app/mcp`)** with OAuth rather than local `stdio` (`npx @tacticlaunch/mcp-linear`), `hardfence` cannot proxy it today because `mcp-diet` is strictly `stdio`-only. Use **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`**, or **Anthropic `defer_loading`** (if Claude-only).
- If you keep `@tacticlaunch/mcp-linear` on `stdio` and run heavy `linear_searchIssues` queries where truncating at `16KB` would drop tail issues, **stack Terse underneath a Layer 1 folder** (`mcp-diet` or `mcp-compressor`) so repeated issue JSON keys are compressed losslessly by `40%–80%+`.

---

## 60-Second CLI Self-Audit & Decision Guide

Measure your live MCP configuration offline before changing anything:

```bash
# 1. Read-only audit of configured local stdio MCP servers (0 network calls)
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of session burn (schema vs. tool payloads vs. cache cliffs)
uvx hardfence autopsy --days 7
```

**Practical Linear Decision Playbook:**
1. **Only need basic issue read/create/comment?** Consider switching from the 198-tool `@tacticlaunch/mcp-linear` server to the 5-tool `jerhadf/linear-mcp-server`, or disabling unused administrative domains (OAuth/Customers/Initiatives) via **MetaMCP** per-tool toggles.
2. **Need the full 198-tool surface inside Cursor or OpenAI/VS Code (`40` / `128` caps)?** Wrap `@tacticlaunch/mcp-linear` behind **`hardfence mcp-diet`**, **`mcpproxy-go`**, or **`mcp-compressor`** to collapse `198` tools (`77,477` tok) into `2` discovery/invoke tools (`387` tok under `mcp-diet`, `-99.5%`).
3. **Using Linear's hosted HTTP/OAuth endpoint (`mcp.linear.app/mcp`)?** Choose **`mcp-compressor`** or **`mcpproxy-go`** (or **`defer_loading: true`** in Claude Code).

---

## Frequently Asked Questions (FAQ)

### 1. Why does Linear MCP hit Cursor's 40-tool limit and OpenAI's 128-function limit?
`@tacticlaunch/mcp-linear` registers `198` distinct tools across `19+` product domains (from issues and cycles to managed OAuth applications and customer needs). That exceeds Cursor's `40`-tool ceiling by nearly `5x` and OpenAI/VS Code's `128`-function limit by `70` tools. Wrapping the server in a BM25 lazy proxy (`hardfence mcp-diet`, `mcpproxy-go`, or `mcp-compressor`) presents only `2–5` meta-tools to the client, bypassing those hard caps cleanly.

### 2. Why is `outputSchema` responsible for more than half of Linear MCP's token weight?
In our local probe of `@tacticlaunch/mcp-linear`, all `198/198` tools include full JSON `outputSchema` definitions totaling `38,938` tokens (`50.3%` of the `77,477`-token payload), plus `5,435` tokens of `annotations` (`7.0%`). Because standard MCP tool invocation only validates arguments against `inputSchema`, stripping `outputSchema` and `annotations` via `minify_tool_schema()` removes 62% (`77,477 -> 29,473`)—though folding all `198` tools behind `mcp_discover` + `mcp_invoke` (`387` tokens) is still required to eliminate the remaining `29k` per-turn tax.

### 3. Does `jerhadf/linear-mcp-server` or `https://mcp.linear.app/mcp` cost 77,477 tokens too?
No. The `77,477`-token figure applies specifically to `@tacticlaunch/mcp-linear` (`198` tools) probed locally. `jerhadf/linear-mcp-server` exposes only `5` core tools, and Linear's official server at `https://mcp.linear.app/mcp` uses remote Streamable HTTP with a narrower official tool surface. Always run `uvx hardfence mcp-audit` on your own config to verify your exact variant.

### 4. Can I use `hardfence` with Linear's official hosted HTTP MCP?
Not directly today. `hardfence`'s `mcp-diet` proxy is `stdio`-only and requires Python `>=3.11` with local command spawning (`npx -y @tacticlaunch/mcp-linear`). For remote HTTP/OAuth endpoints like `https://mcp.linear.app/mcp`, use Atlassian Labs `mcp-compressor`, `mcpproxy-go`, or Anthropic native `defer_loading`.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [Jira MCP (`22,490` tok)](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
