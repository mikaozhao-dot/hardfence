**Languages:** English | [简体中文](../../zh-CN/tools/cua-driver.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# CUA Driver MCP (`cua-driver`) Token Consumption Benchmark: 63 Tools, 63,122 Tokens/Turn & Why Client Caches Hide 33.7% of Its Schema

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its real architecture, strengths, and tradeoffs, alongside `hardfence`'s own constraints (`stdio`-only today, Python `>=3.11` required, no Web GUI/HTTP/OAuth, and hard `16KB` / `16,384`-byte response truncation). All schema numbers can be reproduced offline via `uvx hardfence mcp-audit`.

> **Data Source Boundary — Local Workstation Probe (`local_measured`):** All metrics below come from a **Local Workstation Probe** executing `cua-driver mcp` directly over `stdio` (63 live tools = `63,122` raw tokens; compared transparently against the Antigravity workstation normalized cache snapshot = `41,836` tokens) and measured with `hardfence`'s deterministic token estimator: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Executive Summary & Benchmark Snapshot

`cua-driver` is a native desktop computer-use automation server exposing **63 tools** for macOS accessibility trees, pixel-coordinate input, window/app lifecycle, virtual display (`agent_display`), cursor badges, trajectory recording, and an embedded browser bridge. That breadth carries an extraordinary Layer 1 price tag: a live `stdio` probe of `cua-driver mcp` emits **`63,122` raw schema tokens on Turn 1** (an average of **`1,002` tokens per tool**)—surpassing `Firecrawl MCP` (`52,954` tokens), [Playwright MCP](../tools/playwright.md) (`6,049` tokens), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`9,165` tokens), and [Filesystem MCP](../tools/filesystem.md) (`16` tools = `5,769` tokens) combined.

One single tool in `cua-driver`—`get_window_state` at **`3,995` tokens**—costs more on Turn 1 than all 9 tools of `gbrain` (`3,471` tokens) in our 5-server workstation baseline (`davinci-resolve`: `37`/`39,780`; `libtv`: `70`/`38,413`; `chrome-devtools`: `33`/`9,165`; `editroom`: `44`/`8,502`; `gbrain`: `9`/`3,471` — **`193` tools = `99,331` tokens/turn → `387` tokens/turn folded, `-99.6%`**). Yet because `cua-driver` packs **over 55%** of its schema into `outputSchema`, operational docstrings, and custom metadata, folding it behind `hardfence mcp-diet` collapses all `63,122` tokens down to **`387` tokens/turn (`-99.4%`)**.

| Metric | Measured Value | Technical Context |
|---|---:|---|
| **Measurement Tier** | `Local Workstation Probe` | Live `cua-driver mcp` `stdio` probe (`63` tools) |
| **Exposed Tools (`tools/list`)** | `63` | Native OS apps/windows, GUI input, clipboard, cursor, embedded browser, recording, macros |
| **Raw Upfront Schema Tax (Live `stdio`)** | `63,122` tok/turn | Full wire payload including `outputSchema`, `annotations`, `risk` & `capabilities` |
| **Antigravity Normalized Cache Snapshot** | `41,836` tok/turn | Client strips `outputSchema`, `annotations`, `risk`, and `capabilities` (`-33.7%`) |
| **Average Tokens / Tool** | `1,002` tok | Second only to `firecrawl` (`1,358`) and `sentry` (`1,149`) in Category 2 |
| **Minified Schema Tokens** | `19,211` tok | **`-69.6%`** from `minify_tool_schema()` stripping prose & output/metadata blocks |
| **Folded Proxy Tokens (`hardfence mcp-diet`)** | `387` tok/turn | **`-99.4%`** (`mcp_discover` + `mcp_invoke` microkernel) |
| **Detected Bloat Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16,089` tok `outputSchema` + `15,323` tok `description` prose |

---

## Live Probe vs. Client Cache Delta & `top_heavy_tools` Breakdown

### Why Live `cua-driver mcp` (`63,122`) Differs from Antigravity Cache (`41,836`)
Auditing both the live `cua-driver mcp` `tools/list` response and the Antigravity workstation MCP cache resolves a discrepancy engineers often miss when estimating MCP overhead from client-side files:

- **Live `stdio` `tools/list` (`63,122` tokens):** Emits the full MCP specification fields across `63` tools:
  - **`outputSchema` (`34/63` tools):** `16,089` tokens (`25.5%` of total schema)
  - **`description` prose (`63/63` tools):** `15,323` tokens (`24.3%`)
  - **`annotations` (`63/63` tools):** `1,728` tokens (`2.7%`)
  - **`risk` (`63/63` tools):** `1,629` tokens (`2.6%`)
  - **`capabilities` metadata (`63/63` tools):** `817` tokens (`1.3%`)
  - **`deprecated` flags (`3/63` tools) + JSON key/framing & `inputSchema`→`parameters` normalization:** `142` tokens (`0.2%`) + `881` tokens (`1.4%`, i.e., `1,023` tokens combined outside the four main metadata blocks)
- **Antigravity normalized cache (`41,836` tokens):** Inspection of all `63` cached tool JSONs (such as `get_window_state.json`) confirms Antigravity normalizes definitions down to `['name', 'description', 'parameters']`, stripping `outputSchema`, `annotations`, `risk`, `capabilities`, and `deprecated` before storing/forwarding (`16,089 + 1,728 + 1,629 + 817 + 142 + 881 = 21,286` tokens stripped, matching `63,122 - 41,836 = 21,286`). Clients that forward raw `tools/list` payloads—or custom API harnesses—absorb the full **`63,122` tokens**, while Antigravity still absorbs **`41,836` tokens** per cold start before any folding.

### Top 5 Heaviest Tools (`top_heavy_tools`)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Reduction | Primary Schema Weight Driver |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3,995` | `685` | `-82.9%` | `20` input props (`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.); `description` = `996` tok; `outputSchema` = `1,120` tok |
| 2 | `start_session` | `2,428` | `809` | `-66.7%` | `5` input props (`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`); verbose prose + `outputSchema` = `593` tok |
| 3 | `drag` | `2,263` | `761` | `-66.4%` | `17` input props (`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`); `description` = `542` tok; `outputSchema` = `606` tok |
| 4 | `click` | `2,218` | `704` | `-68.3%` | `18` input props (`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`); `description` = `451` tok; `outputSchema` = `606` tok |
| 5 | `hotkey` | `2,179` | `579` | `-73.4%` | `12` input props; `description` = `656` tok; `outputSchema` = `606` tok |

Even tools outside the top 5 carry multi-paragraph manuals: `start_recording` embeds `1,175` description tokens and `run_steps` embeds `1,145` description tokens explaining macro DSL syntax, coordinate scaling, and fallback heuristics. Across all 63 tools (`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, 5 `agent_cursor` tools, 11 `browser_*` bridge tools, recording/replay, and session/macro helpers), `minify_tool_schema()` alone drops `63,122 → 19,211` tokens (`-69.6%`)—still leaving nearly `20k` tokens exposed unless folded to `387` tokens/turn (`-99.4%`).

---

## Two-Layer Cost Mechanics: 63k Turn-1 Tax vs. Accessibility + Screenshot Snowball

### Layer 1: 63-Tool Cap Breaches & Multi-Server Collapse
With `63` tools and `63,122` tokens (`41,836` even after Antigravity cache stripping), `cua-driver` breaks Cursor's 40-tool ceiling **all by itself** and consumes nearly a third of a 200k context window on Turn 1. When mounted alongside code or creative tools—such as [Filesystem MCP](../tools/filesystem.md) (`16` tools / `5,769` tok) or the 5-server workstation baseline (`193` tools = `99,331` tok/turn)—every 5-minute GUI observation pause or subagent spawn triggers a massive cache write.

### Layer 2: `tools/call` Accessibility Tree & Base64 Screenshot Snowball
In GUI automation, **Layer 2 (`tools/call`)** repeats on every single action-verify loop:
- **Unfiltered tree dumps:** Calling `get_window_state` with `full_output: true` (up to `2,000` UI nodes) or `tree_format: "both"` (emitting both markdown and structured JSON elements) can return tens of thousands of tokens per step. Similarly, `list_windows` or `get_desktop_state` across dozens of background desktop apps dumps irrelevant window chrome.
- **Inline base64 screenshots:** Passing `include_screenshot: true` without `screenshot_out_file` injects multi-kilobyte base64 PNG payloads directly into the message array, multiplying vision-token billing across every follow-up turn.

**`cua-driver`'s built-in Layer 2 controls (and why they matter):** Fortunately, `cua-driver` engineers built strong token-hygiene defaults right into `get_window_state`:
- Defaults to **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25`, and **`include_screenshot: false`**.
- Supports **`since: "latest"`** (or `<snapshot_id>`) for incremental UI diffs instead of re-reading the whole window tree after every click.
- Supports **`query`** substring filtering to isolate specific buttons, inputs, or menus.
- Supports **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` so visual verification images write to disk without stuffing base64 bytes into the chat transcript.

---

## 6-Solution Comparison Matrix for Desktop GUI Automation

| Solution | Primary Target | License / Runtime | Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs on `cua-driver` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Proprietary; Anthropic API / Claude Code (`0` proxy processes) | `managed-api`, `mcp_toolset` | `defer_loading: true` + server-side regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85%** upfront reduction | Claude-only (cannot help Codex CLI, Cursor, or Antigravity desktop agents); 0 Layer 2 diff/truncation control |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Apache-2.0; Rust core + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; tunable compression + opt-in `--shrinkfit` (>20k chars) | **70%–97%** upfront reduction | Native binaries required; `--shrinkfit` helps >20k-char AX trees, but no offline `token-autopsy` cache forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | MIT; compiled Go binary + embedded Web UI | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA quarantine + SARIF | High upfront BM25 savings (bypasses 40/128 caps) | Useful if gating destructive GUI actions (`kill_app`, `run_script`), though daemon adds setup weight; no Layer 2 lossless compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolated Namespaces/Workspaces with per-tool toggles & metadata overrides | Depends on workspace split granularity | Isolates `cua-driver` out of coding workspaces, but inside a GUI workspace all 63 tools still load in full; requires Docker/DB; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Responses | MIT; Python (`terse-mcp==0.52.2`) transparent proxy | `stdio` | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub payloads; **40%–80%+** on verbose JSON | **0%** Layer 1 reduction (leaves `63,122`-tok Turn-1 tax intact); best stacked beneath a Layer 1 folder when querying JSON AX element arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT; pure Python `>=3.11` stdlib (`0` external deps, `0` network imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` cap + `token-autopsy` | **`99.4%`** on `cua-driver` (`63,122 → 387`); **`99.6%`** on 5-server baseline (`99,331 → 387`) | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` cap truncates giant AX dumps unless `since: "latest"` / `query` are used |

---

## 60-Second CLI Self-Audit & Scenario Decision Guide

Verify whether your workstation is paying `63,122` or `41,836` tokens on `cua-driver` and detect Layer 2 tree-dump leaks offline:

```bash
# 1. Measure live stdio schema weight (0 network calls)
uvx hardfence mcp-audit

# 2. Attribute 7 days of session costs (Turn-1 schemas vs. AX-tree replay)
uvx hardfence autopsy --days 7

# 3. Fold cua-driver's 63 tools down to 387 tokens/turn (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Decision Guide
1. **Browser-only task (no native macOS Finder, DaVinci, or system dialogs):** Prefer [Playwright MCP](../tools/playwright.md) (`25` tools / `6,049` tok) or [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` tools / `9,165` tok) instead of loading `cua-driver`'s `63`-tool OS surface.
2. **Native GUI automation across Cursor, Codex CLI, Antigravity, or Claude Code:** Always wrap `cua-driver mcp` with **`hardfence mcp-diet`** (`63,122 → 387` tokens/turn, **`-99.4%`**) or **`mcp-compressor`**, and enforce `since: "latest"`, `query`, `tree_format: "markdown"`, and `screenshot_out_file`.
3. **Claude Code exclusively:** Use **Anthropic Tool Search (`defer_loading: true`)** with zero extra middleware.
4. **High-security shared hosts requiring approval on `kill_app` / `run_script`:** Use **`mcpproxy-go`** (`call_tool_destructive` gates) or **MetaMCP** per-tool toggles.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `cua-driver mcp` report 63,122 raw tokens in `stdio` `tools/list` while Antigravity's cache snapshot shows 41,836 tokens?
Live `cua-driver mcp` emits full MCP metadata across `63` tools, including `16,089` tokens of `outputSchema` (on `34/63` tools), `1,728` tokens of `annotations`, `1,629` tokens of `risk` objects, `817` tokens of `capabilities`, `142` tokens of `deprecated` (`3/63` tools), and `881` tokens of JSON key/framing & `inputSchema`→`parameters` normalization (`1,023` tokens combined outside the four main metadata blocks; `21,286` tokens total). Antigravity strips those non-core fields when normalizing its cache (`name`, `description`, `parameters`), reducing the cached copy to `41,836` tokens—whereas `stdio` clients that forward the raw server catalog pay all `63,122` tokens.

### 2. Why is `get_window_state` alone 3,995 tokens—and how much does `hardfence mcp-diet` save on `cua-driver`?
`get_window_state` packs `20` input parameters (`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.), `996` tokens of instructional `description` prose, and `1,120` tokens of `outputSchema`—making one tool heavier than all `9` tools of `gbrain` (`3,471` tokens). Folding `cua-driver` behind `hardfence mcp-diet` replaces all 63 tools with the `387`-token `mcp_discover` + `mcp_invoke` microkernel (**`-99.4%`**).

### 3. How do `since: "latest"`, `query`, and `screenshot_out_file` prevent Layer 2 context explosion during native GUI automation?
Passing `since: "latest"` returns only UI elements that changed since the previous `get_window_state` snapshot instead of re-sending 250+ nodes every turn; `query` filters the tree by substring before serialization; and `screenshot_out_file` (with `include_screenshot: false` when visual inspection isn't needed) avoids injecting base64 image tokens into the conversation transcript.

### 4. When should an agent use `playwright` (`6,049` tok) or `chrome-devtools` (`9,165` tok) instead of `cua-driver` (`63,122` tok)?
Use [Playwright MCP](../tools/playwright.md) for deterministic headless web testing/form automation and [Chrome DevTools MCP](../tools/chrome-devtools.md) for live browser DOM/CSS/console/network inspection—they need 85%–90% fewer upfront tokens and provide reliable DOM selectors without OS window focus. Reserve `cua-driver` for native macOS desktop apps, system file pickers, or hybrid GUI workflows where browser-only APIs cannot reach.

---

## Related Benchmarks
- [50-Tool Master MCP Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser, Dev & Cloud Infra MCP Token Roundup](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token Benchmark](../tools/playwright.md) (`25` tools = `6,049` tok/turn)
- [Chrome DevTools MCP Token Benchmark](../tools/chrome-devtools.md) (`33` tools = `9,165` tok/turn)
- [Filesystem MCP Token Benchmark](../tools/filesystem.md) (`16` tools = `5,769` tok/turn)
