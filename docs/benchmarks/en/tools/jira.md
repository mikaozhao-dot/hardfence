[简体中文](../../zh-CN/tools/jira.md) | [All 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# Jira MCP Token Cost Benchmark: 63 Tools, 22,490 Tokens/Turn, and FastMCP Metadata Bloat

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

Jira sits at the center of enterprise sprint planning, incident tracking, and release compliance—making `sooperset/mcp-atlassian` one of the most widely installed MCP servers in engineering workflows. Yet probing `mcp-atlassian` with Jira-only credentials reveals a silent Turn-1 tax: **63 tools consuming 22,490 input tokens on every turn** before a single JQL query runs. That immediately breaches Cursor's `40`-tool ceiling, and if you also supply Confluence credentials to the same server, it mounts `35` additional `confluence_*` tools (`13,784` more tokens, pushing the single binary past `36,200` tokens/turn).

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Local Workstation Probe` (`local_measured`)
- **Evidence Reference:** Local stdio probe (`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Server Variant Note:** Measured `sooperset/mcp-atlassian` with **Jira-only** credentials (`63` `jira_*` tools). Enabling Confluence credentials on the same `mcp-atlassian` process adds `35` `confluence_*` tools (`13,784` raw tokens). Meanwhile, Atlassian's official remote Rovo MCP Server runs over remote Streamable HTTP with OAuth rather than local `stdio`.

| Metric | Value | Notes |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **63** | Exceeds Cursor's 40-tool cap (`1.58x`), though below OpenAI/VS Code 128 cap |
| **Raw Schema Weight (`raw_tokens`)** | **22,490** tok/turn | `112,762` raw UTF-8 JSON bytes on Turn 1 |
| **Average Weight (`avg_tokens_per_tool`)** | **357** tok/tool | Inflated by FastMCP wrapper metadata and multi-paragraph docstrings |
| **Minified Weight (`minified_tokens`)** | **11,249** tok/turn | `-50.0%` via `minify_tool_schema()`, still leaving 63 tools exposed |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-98.3%** | `22,490 -> 387` tokens/turn |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | `>4,500` tokens of FastMCP metadata + `3,004` tokens of descriptions |

Against our reference 5-server workstation baseline (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193 tools, 99,331 tok/turn -> 387 folded, -99.6%**), Jira-only `mcp-atlassian` exceeds a full local `comfy-mcp` node server (`39` tools ≈ `19,341` tok/turn) even before Confluence tools are turned on.

---

## Why Jira MCP Burns 22,490 Tokens/Turn: Two-Layer Cost Breakdown

### Layer 1: FastMCP Boilerplate, RST Docstrings, and 16 Toolset Groups

Unlike `linear`—whose bloat comes overwhelmingly from `outputSchema`—`sooperset/mcp-atlassian` splits its `22,490`-token schema weight across three distinct mechanisms:

1. **FastMCP Framework Metadata (`>4,500` tokens across 63 tools):** Because `mcp-atlassian` is built with FastMCP, nearly every tool ships repetitive framework blocks:
   - `outputSchema` with `x-fastmcp-wrap-result: true` on **`61/63` tools (`2,196` tokens)**
   - `_meta.fastmcp.tags` on **`63/63` tools (`1,295` tokens)**
   - `annotations` (`readOnlyHint`, `destructiveHint`, etc.) on **`63/63` tools (`1,006` tokens)**
   - `title` strings on **`63/63` tools**
2. **Verbose Docstrings & Inline Syntax Manuals (`3,004` description tokens):** Tool docstrings double as miniature Jira user guides. `jira_update_proforma_form_answers` embeds a `1,854`-character reStructuredText/Markdown docstring containing an example Python payload and a `⚠️ KNOWN LIMITATION - DATETIME fields` block—costing `829` raw tokens (`167` minified, an `80%` drop just from trimming prose). `jira_update_issue` (`4,286` bytes) includes inline wiki-markup examples (`{expand:Title}...{expand}`), `customfield_10014`, and `attachments_base64` instructions across 12 parameters.
3. **16 `toolset:jira_*` Administrative Surfaces:** The catalog spans `jira_issues` (`10` tools), `jira_projects` (`10`), `jira_agile` (`8`), `jira_service_desk` (`6`), `jira_links` (`5`), `jira_forms` (`3`), `jira_watchers` (`3`), `jira_versions`, `jira_changelogs`, and `jira_dev_info`. Even if an agent only reads and transitions sprint tickets, every turn loads ProForma form writers and Jira Service Desk queue schemas.

#### Top 5 Heaviest Tools in `sooperset/mcp-atlassian` (Jira-Only)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Cost Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1,210** | **497** | `4,286`-byte schema with 12 parameters (`fields`, `additional_fields`, `attachments`, wiki `{expand}` prose) + FastMCP wrapper |
| 2 | `jira_get_issue` | **1,030** | **482** | `501`-char docstring + 10 parameters (`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | `1,854`-char RST/Markdown docstring with inline Python snippet and datetime limitation warning (`-79.9%` minified) |
| 4 | `jira_search` | **674** | **354** | JQL syntax examples, `fields`/`expand`/`projects_filter` options, and FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | Multi-field issue creation schema, custom field guidance, and FastMCP metadata |

Wait-heavy workflows (running a build, checking CI status, or waiting for a PR review longer than 5 minutes) expire Anthropic/OpenAI prompt-cache TTLs, turning `22,490` tokens into repeated cache-write charges—while Cursor users hit the `40`-tool wall immediately.

### Layer 2: `tools/call` JQL, ADF & `*all` Payload Bloat

Layer 2 hits as soon as the agent calls `jira_search` or `jira_get_issue`. Passing `fields="*all"` (or omitting `fields` filters) returns sprawling Jira JSON documents stuffed with Atlassian Document Format (ADF) trees, rendered HTML, full user avatar/timezone objects, workflow transition arrays, SLA timers, and dozens of `customfield_*` keys. Calling `jira_batch_get_changelogs` or pulling unfiltered JQL search pages injects `10,000–50,000+` tokens of repetitive JSON that replay on every subsequent turn.

---

## Fair Comparison: 6 MCP Token-Reduction Tools

Notice an important ecosystem irony here: **Atlassian Labs** itself built `mcp-compressor` specifically to solve massive Atlassian toolsets like Jira and Confluence. Here is how all six real tools compare:

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Server-side Anthropic API / Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Vendor-locked to Anthropic API & Claude Code (no Cursor, Codex CLI, Antigravity); no Layer 2 response compression |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade; tunable compression + opt-in `--shrinkfit` (>20,000 chars) | **70%–97%** upfront reduction | Native Rust/PyO3/napi-rs dependencies; no offline non-MCP session billing autopsy or prompt-cache collapse forensics |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + Tool Poisoning Attack (TPA) quarantine & SARIF | High upfront BM25 reduction (bypasses Cursor 40 cap) | Daemon lifecycle + quarantine approvals add setup weight; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isolates servers into Namespaces/Workspaces with per-tool toggles & metadata overrides | Depends on manual split/toggles | Requires Docker/Node.js + DB; no per-turn BM25 folding inside an active workspace; upstream README notes maintenance delays |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`, round-trip verified) + cross-call deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **Does not fold Layer 1 schemas** (all 63 Jira tools / `22,490` tok remain upfront unless stacked with a Layer 1 folder) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) via `<0.2ms` Okapi BM25 + `minify_tool_schema()` + `16KB` cap + `token-autopsy` | **98.3%** on Jira (`22,490 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (cannot proxy Atlassian's remote Rovo HTTP/OAuth endpoint); requires **Python >=3.11**; hard **`16KB` truncation** rather than lossless Terse serialization |

### Honest Transport Note: Local `mcp-atlassian` vs. Remote Atlassian Rovo MCP

- If you run **`sooperset/mcp-atlassian` locally over `stdio`** (`uvx mcp-atlassian`), **`hardfence mcp-diet`** folds all 63 tools (or 98 tools with Confluence enabled) down to `387` tokens/turn (`-98.3%` on Jira-only) with zero external dependencies, and caps runaway JQL dumps at `16KB`.
- If your organization standardizes on **Atlassian's official remote Rovo MCP (`Streamable HTTP` + `OAuth`)**, **`hardfence` cannot sit in front of it today** because `mcp-diet` is strictly `stdio`-only. In that setup, **Atlassian Labs `mcp-compressor`** (native HTTP/OAuth + `--shrinkfit`) or **`mcpproxy-go`** is the right tool for the job.

---

## 60-Second CLI Self-Audit & Decision Guide

Run a zero-network local audit to measure your exact `mcp-atlassian` footprint (especially if Confluence or Bitbucket credentials are also loaded):

```bash
# 1. Measure active local stdio MCP schemas offline
uvx hardfence mcp-audit

# 2. Inspect 7-day session logs for schema cache-misses vs. giant JQL responses
uvx hardfence autopsy --days 7
```

**Actionable Jira Mitigation Checklist:**
1. **Scope Layer 1:** Set `--enabled-tools` / `ENABLED_TOOLS` on `mcp-atlassian` if you never touch Service Desk or ProForma forms, or wrap the full server in **`hardfence mcp-diet`**, **`mcp-compressor`**, or **`mcpproxy-go`** so Cursor sees `2–5` tools instead of `63`.
2. **Scope Layer 2 in prompts and tool calls:** Instruct the agent to pass explicit `fields` (e.g., `summary,status,assignee,priority`) instead of `*all` on `jira_search` and `jira_get_issue`, and stack **Terse** if you pull large sprint boards losslessly.
3. **Remote Rovo HTTP/OAuth:** Use **`Atlassian Labs mcp-compressor`** (`--shrinkfit` enabled) or **`defer_loading: true`** (Claude-only).

---

## Frequently Asked Questions (FAQ)

### 1. Why does `sooperset/mcp-atlassian` consume 22,490 tokens when Jira only needs a few issue operations?
Our local probe measured `63` `jira_*` tools spanning 16 `toolset:jira_*` groups (Agile sprints, Service Desk queues, ProForma forms, watchers, versions, and changelogs). Over `4,500` tokens come purely from FastMCP wrapper metadata (`outputSchema` with `x-fastmcp-wrap-result`, `_meta.fastmcp.tags`, `annotations`, and `title` on nearly every tool), alongside `3,004` tokens of multi-paragraph docstrings such as `jira_update_proforma_form_answers`'s `1,854`-character RST guide.

### 2. How much larger does `mcp-atlassian` get if Confluence is enabled too?
The `22,490`-token (`63`-tool) figure reflects Jira-only credentials. Adding Confluence credentials to the same `mcp-atlassian` process exposes `35` additional `confluence_*` tools (`13,784` raw tokens), pushing the combined server past `98` tools and `36,200+` tokens/turn before folding.

### 3. Does `hardfence` work with Atlassian's official remote Rovo MCP server?
No. `hardfence`'s `mcp-diet` proxy is `stdio`-only and requires Python `>=3.11`, so it works with local `uvx mcp-atlassian` (`stdio`), not remote Streamable HTTP + OAuth endpoints. For remote Rovo MCP, use Atlassian Labs `mcp-compressor` or `mcpproxy-go`, both of which natively support Streamable HTTP and OAuth.

### 4. Why does `jira_update_issue` alone cost 1,210 tokens?
`jira_update_issue` (`4,286` bytes raw) combines 12 parameters (`issue_key`, `fields`, `additional_fields`, `attachments`, etc.), embedded Jira markup and JSON-string syntax instructions (`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`), and FastMCP `outputSchema`/`_meta`/`annotations` metadata. Minification cuts it by `58.9%` (`1,210 -> 497`), while lazy proxy folding removes it from Turn-1 context entirely until an update is actually needed.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [Linear MCP (`77,477` tok)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
