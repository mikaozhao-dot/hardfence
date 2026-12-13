**Languages:** English | [简体中文](../../zh-CN/tools/playwright.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# Playwright MCP (`@playwright/mcp`) Token Consumption Benchmark: Lean Prose, `anyOf` Resistance & Accessibility-Tree Bloat

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its real architecture, strengths, and tradeoffs, alongside `hardfence`'s own constraints (`stdio`-only today, Python `>=3.11` required, no Web GUI/HTTP/OAuth, and hard `16KB` / `16,384`-byte response truncation). All schema numbers can be reproduced offline via `uvx hardfence mcp-audit`.

> **Data Source Boundary — Local Workstation Probe (`local_measured`):** All metrics below come from a **Local Workstation Probe** over `stdio` running `npx -y @playwright/mcp --headless --isolated` (25 live tools captured via `tools/list`) and evaluated with `hardfence`'s deterministic token estimator: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Executive Summary & Benchmark Snapshot

Microsoft's `@playwright/mcp` is one of the cleanest browser automation schemas in the MCP ecosystem. Across **25 exposed tools**, its raw `tools/list` footprint is **`6,049` tokens per turn** (an average of **`242` tokens per tool**), making it `34.0%` smaller than [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` tools = `9,165` tokens), `90.4%` smaller than native macOS GUI [CUA Driver MCP](../tools/cua-driver.md) (`63` tools = `63,122` tokens), and `88.6%` smaller than [Firecrawl MCP](../tools/firecrawl.md) (`39` tools = `52,954` tokens).

Yet `@playwright/mcp` exposes a counter-intuitive optimization quirk: **naive schema minification barely shrinks it.** Running `minify_tool_schema()` drops Playwright from `6,049` to `3,782` tokens—just a **`37.5%` reduction**, compared to `-69.6%` on `cua-driver` or `-69.5%` on `firecrawl`. Because Playwright's tool descriptions are already ultra-terse (`499` tokens total across 25 tools), most of its schema weight lives in structural JSON Schema (`anyOf` nullable enums, uniform `element` + `target` parameters) and MCP `annotations` (`716` tokens). Folding `@playwright/mcp` behind `hardfence mcp-diet` collapses the entire 25-tool surface down to **`387` tokens/turn (`-93.6%`)**.

| Metric | Measured Value | Technical Context |
|---|---:|---|
| **Measurement Tier** | `Local Workstation Probe` | `npx -y @playwright/mcp --headless --isolated` (`stdio` live `tools/list`) |
| **Exposed Tools (`tools/list`)** | `25` | Navigation, ARIA snapshot, element interaction, media emulation, network/console, tabs |
| **Raw Upfront Schema Tax** | `6,049` tok/turn | Lean `499`-tok descriptions offset by `716`-tok `annotations` & `anyOf` unions |
| **Average Tokens / Tool** | `242` tok | Smallest upfront footprint among Category 2A browser/web tools |
| **Minified Schema Tokens** | `3,782` tok | Only **`-37.5%`** drop because `anyOf` structures cannot be stripped safely |
| **Folded Proxy Tokens (`hardfence mcp-diet`)** | `387` tok/turn | **`-93.6%`** (`mcp_discover` + `mcp_invoke` microkernel) |
| **Detected Bloat Tags** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations`, repeated `$schema` + `element`/`target`, `anyOf` unions |

---

## Schema Anatomy & `top_heavy_tools` Breakdown

Probing `@playwright/mcp` live reveals a stark contrast with prose-heavy servers:

1. **Ultra-lean descriptions vs. uniform `annotations` metadata:** Total `description` text across all `25` tools is only **`499` tokens** (~20 tokens per tool). By contrast, MCP `annotations` (`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`) appear on **`25/25` tools** and consume **`716` tokens (`11.8%` of the entire raw schema)**—meaning metadata annotations outweigh the tool descriptions themselves.
2. **Repeated JSON Schema 2020-12 and interaction parameter scaffolding:** All `25` tools carry `"$schema": "https://json-schema.org/draft/2020-12/schema"` and `"additionalProperties": false`, while `7` interactive tools repeat the exact `"element"` (human-readable permission label) and `"target"` (exact snapshot ref or selector) parameter blocks.
3. **`anyOf` nullable unions resist structural minification:** Take a look at the top 5 heaviest tools in `@playwright/mcp`:

| Rank | Tool Name | Raw Tokens | Minified Tokens | Reduction | Primary Schema Weight Driver |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47.5%` | 6 properties (`element`, `target`, `type` enum `["png","jpeg","webp"]`, `filename`, `fullPage`, `scale` enum `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18.7%`** | 5 properties (`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`), each using nested `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` |
| 3 | `browser_fill_form` | `350` | `171` | `-51.1%` | Nested `fields` array of objects (`element`, `target`, `name`, `type` enum `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55.9%` | `text`, `regex`, `filename`; explicitly documented as `"cheaper than capturing the whole snapshot"` |
| 5 | `browser_drop` | `325` | `223` | `-31.4%` | `element`, `target`, `paths` array, and `data` object with `propertyNames` + `additionalProperties` constraints |

The complete 25-tool catalog covers `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs`, and `browser_wait_for`. Notice `browser_emulate_media` drops only `18.7%` during minification (`369 → 300`) because its nullable `anyOf` unions sit at shallow schema depth and must be preserved for type validity. Also notable from a security audit standpoint: `browser_run_code_unsafe` explicitly notes `"RCE-equivalent"` execution semantics in its schema, meaning teams should restrict or gate it in shared environments.

---

## Two-Layer Cost Mechanics: Why a 6,049-Token Server Still Snowballs

### Layer 1: Standalone Tolerance vs. Multi-Server Caps
If `@playwright/mcp` is the sole MCP server attached to a dedicated QA agent, `6,049` tokens/turn (or `3,782` minified) is manageable—though folding behind `hardfence mcp-diet` (`387` tokens/turn) still reclaims `5,662` tokens per turn (`-93.6%`).

Where `6,049` tokens and **25 tools** hurt immediately is inside **mixed developer stacks**:
- **Cursor's 40-tool hard cap:** Mounting `@playwright/mcp` (`25` tools) alongside `GitHub MCP` (`158` tools), or even alongside `filesystem` (`16` tools) + `docker` (`19` tools), blows past Cursor's 40-tool ceiling (`60` tools total, or `41` even with `playwright` + `filesystem` alone).
- **Workstation prompt-cache blast radius:** On our 5-server workstation baseline (`davinci-resolve` 37/39,780 + `libtv` 70/38,413 + `chrome-devtools` 33/9,165 + `editroom` 44/8,502 + `gbrain` 9/3,471 = **`193` tools / `99,331` tokens/turn**), adding Playwright un-folded pushes Turn 1 past `105k` tokens. Folding everything behind `mcp-diet` keeps the combined catalog fixed at `387` tokens/turn (`-99.6%` on the 5-server baseline).

### Layer 2: `tools/call` Accessibility Tree & Screenshot Bloat
Playwright's real cost multiplier is **Layer 2 (`tools/call`)** during multi-step E2E runs:

- **`browser_snapshot` tree dumps:** Playwright replaces brittle CSS scraping with structured ARIA accessibility snapshots. On modern dashboards, feeds, or e-commerce pages, a single unrestricted `browser_snapshot` call—especially if `boxes: true` (bounding boxes) is enabled—injects **10,000–35,000+ tokens** of YAML/markdown-formatted accessibility nodes into the transcript, replayed on every turn thereafter.
- **Inline screenshots & network waterfalls:** Calling `browser_take_screenshot` without `filename` returns image payloads directly into context; calling `browser_network_requests` with `static: true` or `browser_console_messages` with `all: true` dumps noise across every static asset request.

**Playwright's built-in Layer 2 escape hatches:** `@playwright/mcp` gives agents three strong native defenses if prompted or configured properly:
1. **`browser_find` instead of `browser_snapshot`:** Query `text` or `regex` against the accessibility tree to verify assertions without dumping the full tree (`"cheaper than capturing the whole snapshot"`).
2. **`depth` and `target` scoping on `browser_snapshot`:** Scope snapshots to a specific container `target` and bounded tree `depth` instead of the full `document`.
3. **`filename` disk offload across 8 tools:** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, and `browser_snapshot` all accept a `filename` parameter to save outputs to disk rather than replaying them in chat history.

---

## 6-Solution Comparison Matrix for Playwright Workflows

| Solution | Primary Target | License / Runtime | Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs on `@playwright/mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Proprietary; Anthropic API / Claude Code (`0` proxy processes) | `managed-api`, `mcp_toolset` | `defer_loading: true` + server-side regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85%** upfront reduction | Claude-only (not portable to Cursor, Codex CLI, or Antigravity); 0 Layer 2 snapshot compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Apache-2.0; Rust core + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; tunable compression + opt-in `--shrinkfit` (>20k chars) | **70%–97%** upfront reduction | Native compiled binaries; no offline session autopsy for Layer 2 snapshot replay |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | MIT; compiled Go binary + embedded Web UI | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA quarantine + SARIF | High upfront BM25 savings (bypasses 40/128 caps) | Useful if quarantining `browser_run_code_unsafe` via approval gates, though heavy for solo E2E scripts; no Layer 2 lossless compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolated Namespaces/Workspaces with per-tool toggles & metadata overrides | Depends on workspace split granularity | Great for toggling off `browser_run_code_unsafe` per workspace, but requires Docker/DB and doesn't fold active tools per turn; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Responses | MIT; Python (`terse-mcp==0.52.2`) transparent proxy | `stdio` | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub payloads; **40%–80%+** on verbose JSON | **0%** Layer 1 schema folding; excels on structured JSON (e.g., `browser_network_requests`), less impactful on raw ARIA YAML text |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT; pure Python `>=3.11` stdlib (`0` external deps, `0` network imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` cap + `token-autopsy` | **`93.6%`** on Playwright (`6,049 → 387`); **`99.6%`** on 5-server baseline (`99,331 → 387`) | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` truncation clips large `browser_snapshot` outputs cleanly rather than compressing them losslessly |

---

## 60-Second CLI Self-Audit & Scenario Decision Guide

Check whether your Playwright sessions are paying Layer 1 multi-server taxes or Layer 2 snapshot replay bloat:

```bash
# 1. Audit Turn-1 schema costs across your configured stdio MCP servers (0 network calls)
uvx hardfence mcp-audit

# 2. Inspect 7 days of historical session transcripts for snapshot snowballing
uvx hardfence autopsy --days 7

# 3. Fold Playwright + companion servers to 387 tok/turn (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Decision Guide
1. **Standalone Playwright E2E sessions with `<30` total tools across all servers:** Keep `@playwright/mcp` direct to avoid an extra discovery call, but instruct your agent to prefer `browser_find`, scope `browser_snapshot` with `depth`/`target`, and pass `filename` on screenshots and traces.
2. **Playwright mounted alongside `chrome-devtools`, `cua-driver`, `github`, or `firecrawl`:** Fold the full `stdio` stack behind **`hardfence mcp-diet`** (`387` tokens/turn, `-93.6%` on Playwright alone and `-99.6%` on the 5-server baseline) or **`mcp-compressor`**.
3. **Enterprise teams needing to disable or gate `browser_run_code_unsafe`:** Use **MetaMCP** per-tool toggles or **`mcpproxy-go`** execution approvals.
4. **Claude Code-only pipelines:** Enable **Anthropic Tool Search (`defer_loading: true`)** with zero external dependencies.

---

## Frequently Asked Questions (FAQ)

### 1. Is `@playwright/mcp` (`6,049` tokens / 25 tools) small enough to skip schema folding?
If Playwright is your **only** MCP server in a short session, `6,049` tokens/turn is relatively affordable and avoiding a `mcp_discover` step keeps latency minimal. Once Playwright is mounted alongside other dev tools—for example, `github` (`158` tools / `48,589` tok) or `firecrawl` (`39` tools / `52,954` tok)—or hits Cursor's 40-tool ceiling, folding behind `mcp-diet` (`387` tok/turn, `-93.6%`) eliminates both the tool-count cap and Turn-1 prefix bloat.

### 2. Why does `minify_tool_schema` only shrink Playwright MCP by `37.5%` (`6,049 → 3,782`) while `mcp-diet` cuts `93.6%` (`→ 387`)?
Playwright's `description` fields only total `499` tokens across all 25 tools, so stripping prose yields modest gains. Its remaining weight sits in structural contracts—`25/25` `annotations` (`716` tokens), nested `fields` arrays (`browser_fill_form`), and `anyOf` nullable enums (`browser_emulate_media` shrinks only `18.7%`, from `369` to `300`). Only lazy discovery (`mcp_discover` + `mcp_invoke`) decouples Turn-1 context from the full 25-tool surface, dropping it to `387` tokens.

### 3. `browser_find` vs. `browser_snapshot` vs. `browser_take_screenshot`: which burns the fewest Layer 2 tokens?
`browser_find` burns the fewest tokens because it queries the live ARIA tree by `text` or `regex` without serializing the entire DOM/a11y tree. `browser_snapshot` is next when scoped with `target` and `depth` (and `boxes: false`), whereas an unscoped `browser_snapshot` or an inline `browser_take_screenshot` (without `filename` disk offload) consumes 10x–50x more tokens across subsequent turns.

### 4. Should I combine `hardfence mcp-diet` with `Terse` or `filename` offloading for Playwright E2E sessions?
Using `@playwright/mcp`'s built-in `filename` parameter on `browser_snapshot`, `browser_take_screenshot`, `browser_network_requests`, and `browser_console_messages` is the cleanest first defense because disk files consume zero conversation tokens. Combining `mcp-diet` (which caps stray oversized responses at `16KB`) with `filename` offloading covers both Layer 1 and Layer 2; adding `Terse` helps specifically when inspecting large JSON network payloads returned inline.

---

## Related Benchmarks
- [50-Tool Master MCP Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser, Dev & Cloud Infra MCP Token Roundup](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Chrome DevTools MCP Token Benchmark](../tools/chrome-devtools.md) (`33` tools = `9,165` tok/turn)
- [CUA Driver MCP Token Benchmark](../tools/cua-driver.md) (`63` tools = `63,122` tok/turn)
- [Firecrawl MCP Token Benchmark](../tools/firecrawl.md) (`39` tools = `52,954` tok/turn)
