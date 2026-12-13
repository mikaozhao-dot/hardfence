**Languages:** English | [简体中文](../../zh-CN/tools/sentry.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# Sentry MCP Token Cost Benchmark: Why 79 Tools Burn 90,743 Tokens/Turn (51.1% Is `outputSchema`)

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

Wiring Sentry into Claude Code, Cursor, Codex CLI, or Antigravity lets an agent pull production stacktraces, trace spans, alert rules, and Seer AI insights directly alongside your repository. Yet a live local `stdio` probe of [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) uncovers one of the sharpest token shocks in the entire 50-tool benchmark: **`79` tools burn `90,743` tokens on every single turn (`1,149` tokens/tool on average)**.

That means **one single Sentry MCP server consumes nearly as many tokens as an entire five-server production workstation** (`193` tools = `99,331` tok/turn across `davinci-resolve`, `libtv`, `chrome-devtools`, `editroom`, and `gbrain`), and exceeds `comfy-mcp` (`39` tools ≈ `19,341` tok/turn) by **`4.69x`**. Even more startling: **more than half of Sentry's `90,743` tokens (`46,344` tokens, or `51.1%`) come from `outputSchema` return-type definitions** attached to 72 of its 79 tools—including a single tool, `get_issue_details`, whose `outputSchema` alone weighs **`4,837` tokens**.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Local Workstation Probe` (`local_measured`)
- **Evidence Reference:** `Local stdio probe (mcp_probe.probe_server): npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` on compact UTF-8 JSON (identical across all 50 tools in this matrix)
- **Client Limit Note:** At `79` tools, `@sentry/mcp-server` immediately exceeds **Cursor's `40`-tool cap (`1.98x`)** even before any Git, filesystem, or browser server is added.

| Metric | Value | Engineering Impact |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **79** | Nearly `2x` Cursor's `40`-tool ceiling by itself |
| **Raw Schema Weight (`raw_tokens`)** | **90,743** tok/turn | `292,632` compact JSON bytes (`~45%` of a 200k context window) on Turn 1 |
| **Average Weight (`avg_tokens_per_tool`)** | **1,149** tok/tool | Denser per tool than `davinci-resolve` (`1,075` tok/tool) |
| **Minified Weight (`minified_tokens`)** | **29,804** tok/turn | **-67.2%** via `minify_tool_schema()` stripping `outputSchema` & metadata—yet `29.8k` still stays too heavy |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-99.6%** | `90,743 -> 387` tokens/turn |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `46,344` tok (`51.1%`) is `outputSchema` on 72/79 tools |

Placed beside our reference 5-server workstation (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193 tools, 99,331 tok/turn → 387 folded, `-99.6%`**), Sentry (`90,743` tok) reaches **91.4% of that entire five-server baseline** in a single server.

---

## Why Sentry MCP Burns 90,743 Tokens/Turn: `outputSchema` Explosion & Layer 2 Dumps

### Layer 1: `outputSchema` (`51.1%`) + Depth-6 Rule & Monitor Inputs

Decomposing `@sentry/mcp-server`'s `90,743` raw tokens by top-level JSON key reveals the exact root cause:

- **`outputSchema`: `46,344` tokens (`51.1%`)** across **72 of 79 tools** — exhaustive JSON Schema mirrors of Sentry API response objects (`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests`, etc.).
- **`inputSchema`: `34,148` tokens (`37.6%`)** across `79` tools — driven heavily by depth-5/depth-6 alert rule, metric monitor, and trace search schemas.
- **`description`: `5,648` tokens (`6.2%`)** (`~71` tokens/tool).
- **`annotations`: `1,710` tokens (`1.9%`)**, **`title`: `422` tokens**, **`name`: `408` tokens**, and **`_meta`: `62` tokens** (on 2 tools).

Because `minify_tool_schema()` strips `outputSchema`, `annotations`, `title`, `_meta`, and `$schema` metadata while keeping `100%` of `inputSchema` contracts intact, minification cuts Sentry by **-67.2%** (`90,743 -> 29,804` tokens). Yet **`29,804` tokens across `79` tools still burns ~15% of a 200k window on every turn** and still violates Cursor's 40-tool ceiling. Only BM25 lazy folding (`hardfence mcp-diet` → `387` tokens/turn, `-99.6%`) collapses both the `outputSchema` weight and the `29.8k` `inputSchema` catalog simultaneously.

#### Top 5+ Heaviest Tools in `@sentry/mcp-server`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Structural Bloat Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5,295** | **308** | **`outputSchema` alone is `4,837` tokens (`91.3%`, `16,322` chars)** covering 11 nested return objects (`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`), while `inputSchema` is only `321` tokens |
| 2 | `get_alert_rule` | **2,966** | **279** | `outputSchema` = `2,513` tokens vs. `inputSchema` = `333` tokens |
| 3 | `get_issue_activity` | **2,304** | **257** | `outputSchema` = `1,957` tokens vs. `inputSchema` = `258` tokens |
| 4 | `get_agent_conversation_details` | **2,209** | **332** | `outputSchema` = `1,705` tokens vs. `inputSchema` = `345` tokens |
| 5 | `update_alert_rule` | **2,207** | **1,033** | **Dual bloat**: depth-6 `inputSchema` (`1,241` tok: `triggers`, `actionFilters`, `addProjectSlugs`, etc.) **plus** `outputSchema` (`786` tok) |

Right behind the top five sit five more `~2,000`-token tools: `get_replay_details` (`2,084` raw / `451` min), `search_traces` (`2,058` / `694`, depth 5), `create_alert_rule` (`2,003` / `809`, depth 6), `update_metric_monitor` (`1,977` / `954`, depth 6), and `create_metric_monitor` (`1,956` / `923`, depth 6). In a normal bug-fix loop, waiting 6 minutes to reproduce an error locally or re-run tests expires the 5-minute Prompt Cache TTL—re-charging `90,743` tokens on the next prompt unless Layer 1 is folded.

### Layer 2: Stacktrace, Breadcrumb, Trace & Replay JSON Dumps

Sentry is equally lethal on **Layer 2 (`tools/call` responses)**. Inspecting a real production error via `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details`, or `get_profile_details` returns deeply nested stack frames, source-context lines, request headers, breadcrumbs, and Seer/span trees. Once appended to the conversation transcript, those multi-kilobyte JSON dumps are replayed on every code-edit turn until compaction.

---

## Fair Comparison: 6 MCP Token-Reduction Tools on Sentry MCP

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Locked to Anthropic API & Claude Code (does not help Cursor 40-cap or Codex CLI); no Layer 2 stacktrace compression |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade; tunable compression + `--shrinkfit` (>20,000 chars) | **70%–97%** upfront reduction | Native Rust/PyO3/napi-rs dependencies; no offline session replay autopsy or cache-collapse forensics |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA quarantine & SARIF | High BM25 reduction (bypasses 40-tool cap) | Persistent daemon + quarantine workflow adds operational weight; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces with per-tool toggles (e.g., hiding alert/metric monitor CRUD) | Depends on manual toggles/splits | Requires Docker/Node.js + DB; no automatic per-turn BM25 folding inside an active workspace; maintenance delays noted |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`, round-trip verified) + deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **Does not fold Layer 1 schemas**—Sentry's `90,743` tokens (`46,344` in `outputSchema`) still load upfront unless stacked under a Layer 1 folder |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) via `<0.2ms` BM25 + `minify_tool_schema()` + `16KB` cap + `token-autopsy` | **99.6%** on Sentry (`90,743 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (cannot proxy Sentry's remote HTTP/OAuth `mcp.sentry.dev/mcp` endpoint); requires **Python >=3.11**; hard **`16KB` (`16,384 B`) truncation** instead of lossless JSON encoding |

### Remote Sentry HTTP/OAuth (`mcp.sentry.dev`) vs. Local `stdio` (`@sentry/mcp-server`)

Sentry offers both a local `stdio` server (`npx -y @sentry/mcp-server --access-token=...`) and a remote hosted HTTP/OAuth MCP server (`https://mcp.sentry.dev/mcp`). Because `hardfence mcp-diet` is **`stdio`-only today** and does not handle Streamable HTTP or OAuth flows, teams running the remote hosted Sentry endpoint should use **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`**, or **Anthropic `defer_loading`** (if Claude-only). Teams running local `stdio` `@sentry/mcp-server` get `-99.6%` Layer 1 compression (`90,743 -> 387` tokens/turn) and automatic `16KB` truncation of massive stacktrace/breadcrumb dumps from `hardfence mcp-diet` with zero external dependencies—and can stack **Terse** underneath if they want lossless compression of repetitive trace/event JSON arrays below `16KB`–`50KB`.

---

## 60-Second CLI Self-Audit & Decision Matrix

Audit whether Sentry's `outputSchema` bloat or Layer 2 stacktrace dumps are driving your token spend:

```bash
# 1. Measure active stdio MCP schemas offline (0 network calls)
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of session burn (schema prefix vs. trace/stacktrace replay)
uvx hardfence autopsy --days 7
```

**Practical Sentry Decision Playbook:**
1. **Using local `stdio` (`npx -y @sentry/mcp-server`) across Cursor / Claude Code / Codex / Antigravity?** Wrap it in **`hardfence mcp-diet`** (`90,743 -> 387` tok/turn, `-99.6%`) to eliminate all `46,344` `outputSchema` tokens, bypass Cursor's `40`-tool cap, and cap runaway trace dumps at `16KB`.
2. **Using Sentry's remote hosted HTTP/OAuth MCP (`mcp.sentry.dev`)?** Deploy **Atlassian Labs `mcp-compressor`** or **`mcpproxy-go`** (or Anthropic `defer_loading: true` on Claude Code).
3. **Investigating long multi-span traces or event lists where `16KB` truncation drops needed frames?** Stack **`Terse`** behind your Layer 1 proxy, or use `mcp-compressor --shrinkfit` for recoverable >20,000-char responses.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `@sentry/mcp-server` consume 90,743 tokens across just 79 tools (`1,149` avg/tool—nearly matching an entire 5-server workstation)?
In our live `stdio` probe, **`46,344` tokens (`51.1%`) of Sentry's `90,743`-token footprint come from `outputSchema` definitions** present on `72` of `79` tools. For example, `get_issue_details` alone weighs **`5,295` raw tokens**, of which **`4,837` tokens (`91.3%`) are its `outputSchema`** covering 11 nested return objects (`issue`, `event`, `seer`, `replays`, `suspectCommit`, etc.), compared to only `321` tokens for `inputSchema`.

### 2. Why does `minify_tool_schema()` cut Sentry from `90,743` to `29,804` tokens (`-67.2%`), and why is `29,804` still too high?
`minify_tool_schema()` strips `outputSchema`, `annotations` (`1,710` tok), `title` (`422` tok), `_meta`, and redundant metadata while preserving `100%` of `inputSchema`. That removes `60,939` tokens immediately—yet `29,804` tokens of depth-5/depth-6 `inputSchema` parameters across `79` tools (`update_alert_rule` `1,033` min tok, `update_metric_monitor` `954` min tok) still burn ~15% of a 200k window per turn and breach Cursor's 40-tool ceiling. Folding into `mcp_discover` + `mcp_invoke` (`387` tokens, `-99.6%`) eliminates both layers of Turn-1 bloat.

### 3. How do you stop Sentry stacktraces, breadcrumbs, traces, and replays from blowing up Layer 2 context?
First, avoid unconstrained calls to `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, and `get_replay_details` without tight filters or limits. Second, wrap `stdio` Sentry behind **`hardfence mcp-diet`** (enforcing a hard `16KB` / `16,384 B` ceiling with pagination hints), **`mcp-compressor --shrinkfit`** (recoverable >20k-char truncation), or stack **`Terse`** to losslessly compress repetitive JSON span/frame arrays by `40%–80%+`.

### 4. When should a team choose `mcp-compressor` / `mcpproxy-go` vs. `hardfence mcp-diet` for Sentry MCP?
Choose **`hardfence mcp-diet`** when running `@sentry/mcp-server` locally over `stdio` with Python `>=3.11` and you want zero external dependencies, fixed `387`-token folding (`-99.6%`), and offline `token-autopsy` billing diagnostics. Choose **`mcp-compressor`** or **`mcpproxy-go`** when connecting to Sentry's remote hosted HTTP/OAuth MCP endpoint (`mcp.sentry.dev`), since `hardfence` is `stdio`-only today.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [GitHub MCP (`48,589` tok)](../tools/github.md) · [Cloudflare MCP (`55,112` tok)](../tools/cloudflare.md) · [Linear MCP (`77,477` tok)](../tools/linear.md)
