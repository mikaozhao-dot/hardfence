**Languages:** English | [简体中文](../../zh-CN/tools/chrome-devtools.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# Chrome DevTools MCP Token Consumption Benchmark: 33 Tools, 9,165 Tokens/Turn & How It Compounds in Multi-Server Stacks

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its real architecture, strengths, and tradeoffs, alongside `hardfence`'s own constraints (`stdio`-only today, Python `>=3.11` required, no Web GUI/HTTP/OAuth, and hard `16KB` / `16,384`-byte response truncation). All schema numbers can be reproduced offline via `uvx hardfence mcp-audit`.

> **Data Source Boundary — Local Workstation Probe (`local_measured`):** All metrics in this benchmark come from a **Local Workstation Probe** against the Antigravity workstation MCP cache (33 normalized tool schemas captured from the active Chrome DevTools MCP server) and measured with `hardfence`'s deterministic token estimator: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Executive Summary & Benchmark Snapshot

Viewed in isolation, Chrome DevTools MCP looks deceptively moderate: **33 tools** consume **`9,165` raw tokens per turn** (an average of **`278` tokens per tool**), placing it well below heavyweights like [CUA Driver MCP](../tools/cua-driver.md) (`63` tools = `63,122` tokens) or [Sentry MCP](../tools/sentry.md) (`79` tools = `90,743` tokens), though roughly `51.5%` heavier than [Playwright MCP](../tools/playwright.md) (`25` tools = `6,049` tokens).

In real engineering and creator workflows, however, Chrome DevTools MCP rarely runs alone. On our 5-server resident workstation baseline, `chrome-devtools` stays mounted permanently alongside four creative and knowledge servers (`davinci-resolve`: `37` tools / `39,780` tokens; `libtv`: `70` tools / `38,413` tokens; `chrome-devtools`: `33` tools / `9,165` tokens; `editroom`: `44` tools / `8,502` tokens; `gbrain`: `9` tools / `3,471` tokens), totaling **`193` tools = `99,331` raw tokens/turn**. Folding the catalog with `hardfence mcp-diet` collapses the entire 5-server stack—and `chrome-devtools` on its own—down to **`387` tokens/turn** (`-99.6%` across the 5-server baseline; **`-95.8%`** on `chrome-devtools` standalone).

| Metric | Measured Value | Technical Context |
|---|---:|---|
| **Measurement Tier** | `Local Workstation Probe` | Antigravity workstation MCP cache (`33` normalized tool schemas) |
| **Exposed Tools (`tools/list`)** | `33` | Interaction, DOM/CSS, console, network, Lighthouse, heap & trace tools |
| **Raw Upfront Schema Tax** | `9,165` tok/turn | `parameters` normalized to `inputSchema`; injected every cold start |
| **Average Tokens / Tool** | `278` tok | Higher than `playwright` (`242` tok/tool) due to CSS/emulation/logpoint schemas |
| **Minified Schema Tokens** | `6,073` tok | **`-33.7%`** via `minify_tool_schema()` (prose & `$schema` stripping) |
| **Folded Proxy Tokens (`hardfence mcp-diet`)** | `387` tok/turn | **`-95.8%`** (`mcp_discover` + `mcp_invoke` microkernel) |
| **Detected Bloat Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,555` description tokens + repeated `$schema` & `pageId` boilerplate |

---

## Schema Anatomy & `top_heavy_tools` Breakdown

Inspecting all 33 tool definitions in the captured Chrome DevTools MCP schema reveals three structural characteristics:

1. **Normalized `parameters` with zero `outputSchema` or `annotations` overhead:** Unlike `Firecrawl MCP` (`22,865` tokens of `outputSchema`) or [Playwright MCP](../tools/playwright.md) (`716` tokens of MCP `annotations`), `chrome-devtools` carries `0` `outputSchema` blocks and `0` `annotations` blocks. All `9,165` tokens live inside tool names, `1,555` tokens of `description` prose, and JSON Schema parameter definitions.
2. **Repeated JSON Schema 2020-12 and `pageId` boilerplate:** Every one of the `33` tools repeats `"$schema": "https://json-schema.org/draft/2020-12/schema"` and `"additionalProperties": false`, while `31` of `33` tools repeat the exact `"pageId": {"description": "Targets a specific page by ID.", "type": "number"}` property object.
3. **Dense multi-enum matrices and operational manuals on debugging tools:** Just five tools account for **`2,905` raw tokens (`31.7%` of the entire server)**:

| Rank | Tool Name | Raw Tokens | Minified Tokens | Reduction | Primary Schema Weight Driver |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39.0%` | 11 properties (`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders`, etc.) + 5 enum sets |
| 2 | `get_css_styles` | `602` | `266` | `-55.8%` | `307`-token `description` explaining cascade order, `[overloaded]`, `var()` resolution & pagination |
| 3 | `set_logpoints` | `587` | `147` | `-75.0%` | `248`-token `description` + inline logpoint syntax examples across `logpoints` and `pageId` |
| 4 | `evaluate_script` | `581` | `316` | `-45.6%` | 8 properties (`function`, `args`, `format` enum `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16.1%` | 6 properties including a 20-item `types` enum (`"log"`, `"debug"`, `"info"`, ..., `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` |

Across the full 33-tool surface (`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`), deterministic minification (`minify_tool_schema()`) trims `9,165 → 6,073` tokens (`-33.7%`), primarily by cutting `get_css_styles` and `set_logpoints` prose while preserving required enums (`emulate`, `list_console_messages`) that still leave >6k tokens exposed.

---

## Two-Layer Cost Mechanics: Schema Tax vs. Runtime Snowball

### Layer 1: Permanent Residency & Cache-TTL Vulnerability
At `9,165` tokens, `chrome-devtools` rarely triggers a panic when tested alone. The problem is **permanent residency**. Browser inspection is commonly left enabled in global MCP configs while engineers work on backend code, DevOps, or—as documented in our [Video MCP Benchmark](../roundups/video-mcp-token-benchmark.md)—post-production pipelines (`193` tools = `99,331` tokens/turn; `232` tools > `118,000` when `comfy-mcp`'s `39` tools ≈ `19,341` tok/turn are mounted).

Every 5-minute pause while waiting on a build, Lighthouse audit, or local render expires provider prompt caches, turning that `9,165`-token block (plus any co-mounted servers) into a fresh uncached prefix write. Worse, mounting `chrome-devtools` (`33` tools) alongside a single large server like `github` (`158` tools) immediately exceeds Cursor's 40-tool ceiling unless folded behind a discovery proxy.

### Layer 2: `tools/call` Payload Snowball (Snapshots, Traces & Console Dumps)
Even after folding Layer 1 down to `387` tokens, Chrome DevTools MCP can explode mid-session context via **Layer 2 (`tools/call`)** responses—which are replayed on every subsequent turn in conversation history:

- **Full accessibility tree inflation:** Calling `take_snapshot` on a complex SPA (especially with `verbose: true`) returns thousands of UID-tagged accessibility nodes. Even worse, **7 action tools** (`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`) expose an `includeSnapshot` boolean flag; setting `includeSnapshot: true` re-injects an entire accessibility snapshot into the chat history after every single click or keystroke.
- **Unpaginated network & console floods:** Calling `list_console_messages` with `includeStackTraces: true` or `list_network_requests` without `pageIdx` / `pageSize` pagination can dump megabytes of third-party tracker requests and minified stack frames.
- **Heavy diagnostics & media:** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start`, and `take_heapsnapshot` generate massive payloads unless routed to disk.

**Built-in schema mitigations to enforce:** Chrome DevTools MCP already exposes the knobs needed to contain Layer 2—keep `includeSnapshot: false` (its default) unless a UI mutation genuinely changes navigation state, always pass `pageIdx` and `pageSize` on `get_css_styles`, `list_console_messages`, and `list_network_requests`, and pass `filePath` or `outputDirPath` (supported across **9 tools**: `evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`) so large artifacts stay on disk instead of inside the LLM transcript.

---

## 6-Solution Comparison Matrix for Browser & Dev MCP Stacks

| Solution | Primary Target | License / Runtime | Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs on `chrome-devtools` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Proprietary; Anthropic API / Claude Code (`0` proxy processes) | `managed-api`, `mcp_toolset` | `defer_loading: true` + server-side regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85%** upfront reduction | Locked to Claude API / Claude Code; doesn't carry over to Cursor, Codex CLI, or Antigravity; 0 Layer 2 compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Apache-2.0; Rust core + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; tunable compression + opt-in `--shrinkfit` (>20k chars) | **70%–97%** upfront reduction | Requires compiled native bindings; no offline session billing autopsy or prompt-cache collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | MIT; compiled Go binary + embedded Web UI | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA quarantine + SARIF | High upfront BM25 savings (bypasses 40/128 caps) | Daemon lifecycle + Web UI add setup weight for local browser debugging; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolated Namespaces/Workspaces with per-tool toggles & metadata overrides | Depends on workspace split granularity | Heavy Docker/DB stack; no automatic per-turn BM25 folding inside an active workspace; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Responses | MIT; Python (`terse-mcp==0.52.2`) transparent proxy | `stdio` | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub payloads; **40%–80%+** on verbose JSON | **0%** Layer 1 schema reduction (`9,165` tok/turn stays intact); one-time primer overhead; best stacked under a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT; pure Python `>=3.11` stdlib (`0` external deps, `0` network imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` cap + `token-autopsy` | **`95.8%`** standalone (`9,165 → 387`); **`99.6%`** on 5-server baseline (`99,331 → 387`) | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` truncation drops excess DOM/network rows instead of lossless serialization |

### Practical Comparison on Browser Workloads
- **Where `hardfence` wins:** If `chrome-devtools` (`33` tools, `9,165` tokens) sits inside a 5-server workstation baseline (`193` tools = `99,331` tokens), `mcp-diet` reduces the entire Turn-1 surface to `387` tokens (`-99.6%`) with zero external dependencies, while its `16KB` truncation rail prevents an unpaginated `take_snapshot` or `list_network_requests` call from blowing up the session before you notice.
- **Where `Terse` or `filePath` wins over `hardfence`:** Hard `16KB` truncation drops trailing network entries or CSS rules cleanly with pagination hints, whereas `Terse` preserves 100% of structured JSON arrays (such as `list_network_requests` metadata) at `40%–80%+` compression, and Chrome DevTools' native `filePath` parameter preserves full traces/snapshots on disk for selective `grep` inspection.
- **Where `mcp-compressor` / `mcpproxy-go` win:** If your Chrome DevTools MCP runs over remote Streamable HTTP in a CI container or alongside unvetted community MCPs requiring TPA quarantine, `mcp-compressor` or `mcpproxy-go` handles transports and security gates that `stdio`-only `hardfence` does not support.

---

## 60-Second CLI Self-Audit & Scenario Decision Guide

Run a zero-network local audit against your active MCP configuration in under 60 seconds:

```bash
# 1. Measure Turn-1 schema weight across all configured stdio MCP servers
uvx hardfence mcp-audit

# 2. Check 7-day session logs for cache collapses vs. Layer 2 snapshot/network snowballing
uvx hardfence autopsy --days 7

# 3. Fold heavy multi-server stacks to 387 tokens/turn (fully reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Decision Guide
1. **Using Claude Code exclusively:** Enable **Anthropic Tool Search (`defer_loading: true`)** for ~85% upfront reduction with zero proxy setup, and pass `filePath` on traces/screenshots.
2. **Mounting `chrome-devtools` inside a mixed `stdio` workstation (Claude Code, Cursor, Codex CLI, Antigravity):** Wrap your `.mcp.json` with **`hardfence mcp-diet`** (`99,331 → 387` tokens/turn on the 5-server baseline) or **`mcp-compressor`** (`70%–97%`).
3. **Only running headless UI assertions and form fills (no CSS cascade, logpoints, or heap snapshots needed):** Consider switching to [Playwright MCP](../tools/playwright.md) (`25` tools = `6,049` tokens) to save `3,116` raw tokens upfront, or use MetaMCP workspaces to keep DevTools detached during pure backend sessions.
4. **Analyzing large JSON network logs repeatedly:** Stack **Terse** beneath your Layer 1 folding proxy and enforce `pageIdx`/`pageSize` pagination.

---

## Frequently Asked Questions (FAQ)

### 1. Why does Chrome DevTools MCP cost 9,165 tokens for only 33 tools—and why does it matter in a 5-server stack?
Even with zero `outputSchema` or `annotations`, Chrome DevTools MCP embeds `1,555` tokens of verbose instructions (`get_css_styles` alone uses `307` tokens of prose; `set_logpoints` uses `248`), dense multi-enum matrices (`emulate` at `712` tokens, `list_console_messages`'s 20-item `types` enum), and 31–33 repetitions of `$schema` and `pageId`. In a real 5-server workstation (`davinci-resolve` 37/39,780 + `libtv` 70/38,413 + `chrome-devtools` 33/9,165 + `editroom` 44/8,502 + `gbrain` 9/3,471 = `193` tools / `99,331` tokens), keeping it permanently active prevents cache consolidation and pushes Cursor closer to its 40-tool limit.

### 2. Chrome DevTools MCP (`9,165` tokens) vs. Playwright MCP (`6,049` tokens): which burns fewer tokens?
On Layer 1 upfront schemas, [Playwright MCP](../tools/playwright.md) is **34.0% lighter** (`6,049` vs. `9,165` tokens, with `25` tools vs. `33`). However, Playwright lacks CDP-level `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot`, and `lighthouse_audit`. Use Playwright for lean E2E flows and Chrome DevTools when live CDP inspection is required—or fold both behind `mcp-diet` (`387` tokens/turn).

### 3. How do `includeSnapshot: false`, `pageSize`/`pageIdx`, and `filePath` stop Layer 2 context snowballing?
Keeping `includeSnapshot: false` stops `click`, `fill`, `drag`, and `hover` from re-dumping the full accessibility tree on every interaction. Setting `pageIdx` and `pageSize` bounds `get_css_styles`, `list_console_messages`, and `list_network_requests` output slices. Passing `filePath` or `outputDirPath` across the 9 disk-offload tools writes screenshots, heap snapshots, Lighthouse reports, and performance traces straight to local files so they never replay across subsequent LLM turns.

### 4. Can `defer_loading`, `mcp-compressor`, or `hardfence mcp-diet` fold `chrome-devtools` without breaking `pageId` or `uid` tracking?
Yes. Schema-folding proxies only summarize or lazily retrieve tool definitions at discovery time (`mcp_discover` / `get_tool_schema`); once the agent invokes `select_page`, `take_snapshot`, or `click` via `mcp_invoke`, the exact JSON arguments (`pageId`, `uid`) and stateful Chromium browser session pass through unchanged to the underlying Chrome DevTools MCP process.

---

## Related Benchmarks
- [50-Tool Master MCP Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser, Dev & Cloud Infra MCP Token Roundup](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Playwright MCP Token Benchmark](../tools/playwright.md) (`25` tools = `6,049` tok/turn)
- [CUA Driver MCP Token Benchmark](../tools/cua-driver.md) (`63` tools = `63,122` tok/turn)
- [Sentry MCP Token Benchmark](../tools/sentry.md) (`79` tools = `90,743` tok/turn)
