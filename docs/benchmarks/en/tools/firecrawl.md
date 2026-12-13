**Languages:** English | [简体中文](../../zh-CN/tools/firecrawl.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# Firecrawl MCP (`firecrawl-mcp`) Token Consumption Benchmark: 39 Tools, 52,954 Tokens/Turn & Why `outputSchema` Eats 43.2% of Turn 1

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its real architecture, strengths, and tradeoffs, alongside `hardfence`'s own constraints (`stdio`-only today, Python `>=3.11` required, no Web GUI/HTTP/OAuth, and hard `16KB` / `16,384`-byte response truncation). All schema numbers can be reproduced offline via `uvx hardfence mcp-audit`.

> **Data Source Boundary — Local Workstation Probe (`local_measured`):** All metrics below come from a **Local Workstation Probe** over `stdio` executing `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (39 live authenticated tools captured via `tools/list`; note that unauthenticated/keyless sessions expose a smaller `web`-only subset) and measured with `hardfence`'s deterministic token estimator: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Executive Summary & Benchmark Snapshot

If you mount `firecrawl-mcp` expecting a handful of web-scraping primitives, its Turn-1 bill comes as a shock. Across **39 exposed tools**, Firecrawl's live `stdio` `tools/list` payload consumes **`52,954` raw tokens per turn**—an average of **`1,358` tokens per tool**, giving it the **highest per-tool token density** among all browser and web-extraction servers in our benchmark, ahead of `CUA Driver MCP` (`1,002` tok/tool), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`278` tok/tool), [Playwright MCP](../tools/playwright.md) (`242` tok/tool), and even [GitHub MCP](../tools/github.md) (`158` tools = `48,589` tokens, `308` tok/tool).

The single biggest culprit is not input complexity—it is **`outputSchema`**. Every single one of Firecrawl's `39/39` tools carries an exhaustive JSON Schema `outputSchema` totaling **`22,865` tokens (`43.2%` of the entire server)**, plus `8,569` tokens of instructional `description` prose. Even though Firecrawl tags four core tools with `_meta: {"anthropic/alwaysLoad": true}` expecting Anthropic-managed deferred loading, standard `stdio` MCP clients (Cursor, Codex CLI, Antigravity) ignore that hint and inject all `52,954` tokens on Turn 1. Folding `firecrawl-mcp` behind `hardfence mcp-diet` drops the entire 39-tool catalog to **`387` tokens/turn (`-99.3%`)**.

| Metric | Measured Value | Technical Context |
|---|---:|---|
| **Measurement Tier** | `Local Workstation Probe` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`stdio`, 39 authenticated tools) |
| **Exposed Tools (`tools/list`)** | `39` | 5 bundled clusters: scrape/crawl, Alexandria, monitors/jobs, biomedical research, verticals |
| **Raw Upfront Schema Tax** | `52,954` tok/turn | `22,865`-tok `outputSchema` (`43.2%`) + `8,569`-tok descriptions + `1,300`-tok `annotations` |
| **Average Tokens / Tool** | `1,358` tok | Highest per-tool average among Category 2A browser/web tools |
| **Minified Schema Tokens** | `16,174` tok | **`-69.5%`** via `minify_tool_schema()` (drops `outputSchema`, `annotations`, `_meta` & prose) |
| **Folded Proxy Tokens (`hardfence mcp-diet`)** | `387` tok/turn | **`-99.3%`** (`mcp_discover` + `mcp_invoke` microkernel) |
| **Detected Bloat Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 39/39 `outputSchema` blocks + 5 distinct product suites bundled in one server |

---

## Schema Anatomy, 5-Cluster Sprawl & `top_heavy_tools` Breakdown

Probing `firecrawl-mcp` with an API key reveals why a "web scraper" grew to `52,954` tokens: the package bundles **five distinct product verticals** inside a single `stdio` catalog:

1. **Core Scrape, Crawl, Agent & Interact (`11` tools):** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Alexandria Semantic Tool Library & Feedback (`5` tools):** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **Monitors & Scheduled Jobs (`12` tools):** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **Biomedical & Academic Research (`5` tools):** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **Domain Search & Enrichment Verticals (`6` tools):** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

Because `39/39` tools attach both `annotations` (`1,300` tok) and huge `outputSchema` definitions (`22,865` tok), tools with tiny inputs dominate the top 5 heaviest definitions:

| Rank | Tool Name | Raw Tokens | Minified Tokens | Reduction | Primary Schema Weight Driver |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3,562` | `535` | `-85.0%` | `14` input props; **`outputSchema` = `2,525` tokens (`70.9%` of the tool!)** |
| 2 | `firecrawl_search` | `3,114` | `1,367` | `-56.1%` | `15` input props incl. nested `scrapeOptions`, `jsonOptions`, `screenshotOptions`, `sources` union, `categories` enum; `description` = `545` tok; `outputSchema` = `420` tok |
| 3 | `firecrawl_research_lookup_protein` | `2,987` | `164` | **`-94.5%`** | Takes only **2** input args (`protein`, `organism`)! **`outputSchema` = `2,246` tok** + `description` = `450` tok |
| 4 | `shopping_search` | `2,918` | `513` | `-82.4%` | `13` input props; **`outputSchema` = `1,980` tokens (`67.9%` of the tool!)** |
| 5 | `firecrawl_scrape` | `2,701` | `843` | `-68.8%` | `23` input props (`formats` 11-value enum, `actions[]` 9-type enum, `screenshotOptions`, `pdfOptions`, `location`, `profile`, `proxy` enum); `outputSchema` = `1,350` tok |

Look closely at `firecrawl_research_lookup_protein`: an agent that only wants to scrape a documentation page still pays **`2,987` tokens on Turn 1** just to carry a protein-lookup response contract (`2,246` tokens of `outputSchema`) that collapses by `94.5%` to `164` tokens the moment `minify_tool_schema()` drops `outputSchema` and extra prose.

---

## Two-Layer Cost Mechanics: Why `anthropic/alwaysLoad` Doesn't Save Stdio Clients

### Layer 1: `_meta["anthropic/alwaysLoad"]` Blind Spot & Multi-Server Compounding
Inside `firecrawl-mcp`, exactly four tools (`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`) set `_meta: {"anthropic/alwaysLoad": true}`—signaling Anthropic's managed tool-search layer to defer the other 35 vertical/monitor/biomedical tools.

However, **standard `stdio` clients ignore `_meta["anthropic/alwaysLoad"]`.** In Cursor, Codex CLI, Antigravity, or generic MCP SDK hosts, all `39` tools (`52,954` tokens) load eagerly on Turn 1—pushing Cursor right against its 40-tool ceiling before you add a single extra server. Combine `firecrawl` (`52,954` tok) with [GitHub MCP](../tools/github.md) (`158` tools / `48,589` tok) or our 5-server workstation baseline (`davinci-resolve` `37`/`39,780` + `libtv` `70`/`38,413` + `chrome-devtools` `33`/`9,165` + `editroom` `44`/`8,502` + `gbrain` `9`/`3,471` = **`193` tools = `99,331` tok/turn → `387` tok/turn folded, `-99.6%`**), and un-folded Turn-1 context exceeds `100k–150k` tokens immediately.

### Layer 2: `tools/call` Crawl Markdown & `scrapeOptions` Multiplication
Firecrawl's **Layer 2 (`tools/call`)** cost explosion hits whenever extraction scope isn't clamped:
- **`formats` bloat in `firecrawl_scrape`:** Requesting `rawHtml` or `html` alongside `markdown` and `links` multiplies response size by `3x–10x` with navigation bars, inline SVGs, and `<script>` tags—all replayed on every subsequent turn.
- **`scrapeOptions` inside `firecrawl_search`:** Firecrawl's own schema warns that enabling `scrapeOptions` on search fetches and bills full page bodies for **every** SERP hit, turning one search query into 5–10 full web pages stuffed into chat history.
- **Unbounded `firecrawl_crawl`:** Crawling a documentation tree without tight `limit` and `maxDiscoveryDepth` drags dozens of Markdown pages into the context window.

**Built-in server retention vs. client rails:** `firecrawl_scrape`'s `outputSchema` documents server-side `inlineTokenBudget` handling (`delivery: "retained"` with a `workspaceId` when payloads exceed inline budgets). Still, `10KB–50KB` inline responses routinely pass through and snowball across turns. Enforce `onlyMainContent: true`, `formats: ["markdown"]`, omit `scrapeOptions` during initial `firecrawl_search` triage, and pair with `hardfence`'s `16KB` rail or `Terse` when pulling structured search verticals.

---

## 6-Solution Comparison Matrix for Web Extraction & Research Stacks

| Solution | Primary Target | License / Runtime | Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs on `firecrawl-mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Proprietary; Anthropic API / Claude Code (`0` proxy processes) | `managed-api`, `mcp_toolset` | `defer_loading: true` + server-side regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85%** upfront reduction | Respects `anthropic/alwaysLoad` inside Claude ecosystems, but provides zero protection in Cursor/Codex CLI/Antigravity and 0 Layer 2 crawl compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Apache-2.0; Rust core + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; tunable compression + opt-in `--shrinkfit` (>20k chars) | **70%–97%** upfront reduction | Requires compiled native bindings; `--shrinkfit` caps >20k-char pages, but lacks offline `token-autopsy` session billing forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | MIT; compiled Go binary + embedded Web UI | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA quarantine + SARIF | High upfront BM25 savings (bypasses 40/128 caps) | Good TPA protection when mixing web scrapers with untrusted MCPs, but daemon setup is heavier; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolated Namespaces/Workspaces with per-tool toggles & metadata overrides | Depends on workspace split granularity | Lets you toggle off the 5 biomedical/job/monitor tools manually via GUI, but requires Docker/DB and doesn't fold active schemas per turn; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Responses | MIT; Python (`terse-mcp==0.52.2`) transparent proxy | `stdio` | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub payloads; **40%–80%+** on verbose JSON | **0%** Layer 1 reduction (leaves `52,954`-tok Turn-1 tax intact); excels on JSON search lists (`jobs_search`, `people_company_search`), minimal gain on prose Markdown |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT; pure Python `>=3.11` stdlib (`0` external deps, `0` network imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` cap + `token-autopsy` | **`99.3%`** on Firecrawl (`52,954 → 387`); **`99.6%`** on 5-server baseline (`99,331 → 387`) | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` truncation clips long scraped pages unless paginated/retried |

---

## 60-Second CLI Self-Audit & Scenario Decision Guide

Audit whether `firecrawl-mcp`'s `52,954`-token schema or large `firecrawl_scrape` / `firecrawl_search` outputs are driving your API spend:

```bash
# 1. Measure Firecrawl's Turn-1 schema tax offline (0 network calls by hardfence)
uvx hardfence mcp-audit

# 2. Attribute 7 days of historical session spend (schema tax vs. crawl payload replay)
uvx hardfence autopsy --days 7

# 3. Fold all 39 Firecrawl tools behind the 387-token microkernel (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Decision Guide
1. **Using Firecrawl across Cursor, Codex CLI, Antigravity, or multi-server stacks:** Wrap `firecrawl-mcp` with **`hardfence mcp-diet`** (`52,954 → 387` tokens/turn, **`-99.3%`**) or **`mcp-compressor`**. This immediately strips the `22,865` tokens of `outputSchema` from Turn 1 and lets you keep `firecrawl` available alongside `playwright` (`25` tools, `6,049` tok), `chrome-devtools` (`33` tools, `9,165` tok), or `github` (`158` tools, `48,589` tok) without hitting tool caps.
2. **Running heavy JSON vertical queries (`jobs_search`, `shopping_search`, `people_company_search`):** Stack **Terse** beneath your Layer 1 folder so repetitive JSON result records compress by `40%–80%+` without losing fields to `16KB` truncation.
3. **Interactive JS-heavy SPAs requiring DOM clicks, auth state, or live debugging:** Use [Playwright MCP](../tools/playwright.md) (`25` tools / `6,049` tok) or [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` tools / `9,165` tok) instead of Firecrawl's cloud scraping tools.
4. **Claude Code-only teams:** Enable **Anthropic Tool Search (`defer_loading: true`)**, which natively pairs with Firecrawl's `anthropic/alwaysLoad` annotations.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `firecrawl-mcp` average 1,358 tokens per tool (`52,954` total across 39 tools), even more than `cua-driver`?
Firecrawl bundles five separate verticals (core scraping/crawling, Alexandria library, monitors/jobs, biomedical/academic research, and people/jobs/shopping search) and attaches verbose `outputSchema` definitions to **all 39/39 tools** (`22,865` tokens = `43.2%` of total weight) alongside `8,569` tokens of `description` prose. By contrast, `CUA Driver MCP` carries `outputSchema` on `34/63` tools (`1,002` avg tok/tool), and [GitHub MCP](../tools/github.md) averages just `308` tok/tool across `158` tools.

### 2. Why does `firecrawl_research_lookup_protein` cost 2,987 tokens when it only takes two arguments (`protein` and `organism`)?
Its input schema is tiny, yet its `outputSchema` alone consumes **`2,246` tokens** and its `description` takes **`450` tokens**. Because `minify_tool_schema()` drops `outputSchema` and trims docstrings, that single tool shrinks by **`94.5%`** (`2,987 → 164` tokens)—and folding behind `mcp-diet` eliminates it from Turn 1 altogether (`387` tok/turn across all 39 tools).

### 3. Does Firecrawl's `anthropic/alwaysLoad` metadata protect Cursor, Codex CLI, or Antigravity users from the 52,954-token Turn-1 tax?
No. `_meta: {"anthropic/alwaysLoad": true}` (present on `firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, and `alexandria_library_read`) is an Anthropic-specific client hint. Standard `stdio` MCP clients outside Anthropic's native Tool Search runtime ignore `_meta` and inject all `39` tools (`52,954` tokens) into Turn 1.

### 4. How do `onlyMainContent`, avoiding `scrapeOptions` in `firecrawl_search`, and `hardfence mcp-diet`'s 16KB rail control Layer 2 web-crawl bloat?
Setting `onlyMainContent: true` with `formats: ["markdown"]` strips HTML chrome, navbars, and scripts before they enter conversation history; omitting `scrapeOptions` during initial `firecrawl_search` calls prevents fetching 5–10 full web pages on every search query; and `hardfence mcp-diet`'s deterministic `16KB` response rail catches runaway `firecrawl_crawl` or un-filtered page dumps before they snowball across turns.

---

## Related Benchmarks
- [50-Tool Master MCP Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser, Dev & Cloud Infra MCP Token Roundup](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token Benchmark](../tools/playwright.md) (`25` tools = `6,049` tok/turn)
- [Chrome DevTools MCP Token Benchmark](../tools/chrome-devtools.md) (`33` tools = `9,165` tok/turn)
- [GitHub MCP Token Benchmark](../tools/github.md) (`158` tools = `48,589` tok/turn)
