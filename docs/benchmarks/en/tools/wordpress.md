# WordPress MCP Token Benchmark (`docdyhr/mcp-wordpress`): 73 Flat REST Tools vs. 3-Meta-Tool Adapters & How to Cut 10,384 Tokens by 96.3%

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/wordpress.md) | [Benchmark Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

WordPress bridges illustrate a fundamental MCP architecture fork better than almost any other CMS ecosystem. In a **Public Repo Schema Extraction** of `docdyhr/mcp-wordpress` (`mcp-wordpress@4.2.20`), exposing every WordPress REST endpoint as an individual flat tool creates **73 tools** totaling **10,384 tokens per turn**—even though the average tool is relatively lean (`142` tokens/tool).

Crucially, because those `73` tools lack bloated multi-paragraph docstrings, simple schema minification barely moves the needle (`10,384` → `8,623` tokens, **-17.0%**). Instead, cutting the Turn-1 bill requires structural folding: either switching to an architecture like WordPress's official GPL-2.0 `WordPress/mcp-adapter` (which exposes just **3 meta-tools**) or wrapping `docdyhr/mcp-wordpress` behind `hardfence mcp-diet` to drop Turn-1 schema load to **387 tokens/turn** (**-96.3%**).

---

## Measurement Provenance & Quantitative Summary

| Metric | Extracted Value | Evidence & Methodology Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Public Repo Schema Extraction** | Static extraction from published repository & npm build artifacts |
| **Target Repository** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress` (`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`, `mcp-wordpress@4.2.20` `dist/tools/index.js`) |
| **Exposed Tools** | `73` | Flat REST-endpoint-per-tool catalog (surpasses Cursor's 40-tool ceiling) |
| **Raw Upfront Schema Tokens** | `10,384` tok/turn | `2,584` top-level `description` + `6,405` `inputSchema` + `9` `title` metadata fields |
| **Average Tokens / Tool** | `142` tok | Low per-tool size, high cumulative **tool sprawl** across 73 endpoints |
| **Minified Schema Tokens** | `8,623` tok/turn | Only `-17.0%` via `minify_tool_schema()`—proving minification cannot solve sprawl |
| **Folded Tokens (`mcp-diet`)** | **`387`** tok/turn | **96.3% reduction** via `mcp_discover` + `mcp_invoke` micro-kernel |
| **Primary Bloat Drivers** | `Redundant enums`, `Tool sprawl` | 73 flat REST endpoints + repeated post/page/comment status enums |

---

## Why 73 Flat WordPress Tools Resist Minification (Layer 1 Analysis)

Unlike documentation-heavy servers such as [Shopify Dev MCP](./shopify.md) (where minification eliminates `76.4%` of prose bloat), `docdyhr/mcp-wordpress` suffers from **horizontal tool sprawl**:

1. **REST-endpoint-per-tool fragmentation (`73` tools):** The `dist/tools/index.js` catalog splits WordPress administration into `11` `wp_seo_*` tools, `6` `wp_performance_*` tools, `7` `wp_list_*` tools, `6` post tools, `7` comment tools, `6` page tools, `6` user tools, `5` media tools, `5` category tools, `5` tag tools, `4` cache tools, `3` auth tools, and `3` application-password tools. Across `178` properties (`max depth 5`), `inputSchema` accounts for `6,405` tokens (`61.7%`), while descriptions take just `2,584` tokens (`24.9%`).
2. **Repeated status & role enums (`15` enums, `70` values):** `wp_create_post`, `wp_update_post`, `wp_list_posts`, and parallel page/comment endpoints repeatedly declare the same WordPress status enums (`publish`, `draft`, `pending`, `private`, `future`).
3. **Why minification fails (`-17.0%` only) & why 73 tools break IDE caps:** Stripping prose from 73 already-concise tools leaves `8,623` structural tokens—still too large, and still **exceeding Cursor's 40-tool hard cap** (`73 > 40`). Only meta-tool folding (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, or `defer_loading`) fixes both token weight and tool-count ceilings simultaneously.
4. **Architectural contrast with `WordPress/mcp-adapter`:** Notably, the official `WordPress/mcp-adapter` (GPL-2.0) avoids flat REST sprawl altogether by exposing only **3 discovery/execution meta-tools** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`)—mirroring the exact meta-tool pattern that `mcp-diet` provides externally for any `stdio` MCP server.

### Top 5 Heaviest Tools in `docdyhr/mcp-wordpress`

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Bloat Driver |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | Post fields + repeated `status`/`comment_status`/`ping_status` enums |
| `wp_update_post` | `581` | `367` | Mirrors `wp_create_post` schema + post `id` targeting & taxonomy arrays |
| `wp_list_posts` | `456` | `282` | Pagination, date range, author/category/tag filters & ordering enums |
| `wp_list_users` | `271` | `120` | Role/context filtering parameters without `per_page`/`page` pagination fields |
| `wp_switch_auth_method` | `265` | `229` | Multi-auth method switching schema (`app-password`, `jwt`, `cookie`, etc.) |

---

## Layer 2 Cost Risk: Missing Pagination & Rendered Gutenberg HTML Dumps

Even after folding the `10,384`-token schema down to `387` tokens, **Layer 2 (`tools/call` payload bloat)** can quickly overwhelm a WordPress editing session:

- **19 read/list tools lack `per_page`/`page` pagination limits in schema:** Specifically, tools such as `wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_get_page_revisions`, and `wp_seo_site_audit` expose no `per_page` or `page` caps in `inputSchema`. On mature sites with dozens of plugins, hundreds of user accounts, or deep revision histories, a single call dumps an unbounded JSON array.
- **Rendered HTML + Gutenberg blocks (`wp_list_posts`, `wp_get_post`, `wp_get_post_revisions`):** WordPress REST objects return both raw and rendered HTML fields (`content.rendered`, `excerpt.rendered`), verbose `<!-- wp:paragraph -->` Gutenberg block comments, Yoast/SEO meta blobs, and `_links` HAL hypermedia arrays on every post record.
- **Prompt cache invalidation during publishing previews:** Switching between WordPress admin checks, CSS edits, or plugin debugging routinely exceeds 5-minute prompt-cache TTL windows, causing every unpruned REST payload in message history to be re-billed in full.

### Practical Layer 2 Mitigations for WordPress MCP

1. **Always bound `per_page` (e.g., `5`–`10`) and filter by `status`:** On `wp_list_posts` and other paginated endpoints, keep `per_page` small instead of pulling default batches of 10–100 posts.
2. **Avoid full-site audits and revision dumps mid-edit:** Treat `wp_get_post_revisions`, `wp_search_site`, and `wp_seo_site_audit` as targeted diagnostics rather than routine pre-flight checks.
3. **Evaluate `WordPress/mcp-adapter` vs. `mcp-diet` + `Terse`:** If your stack supports WordPress 6.8+ Abilities API over `WordPress/mcp-adapter` (GPL-2.0), you get 3-meta-tool discovery natively; if you use `docdyhr/mcp-wordpress` over `stdio`, wrap it with `hardfence mcp-diet` (`10,384 → 387` tok + `>16KB` truncation rail) and optionally stack **Terse** when bulk-reading structured post arrays.

---

## 6 MCP Token-Reduction Tools Compared for WordPress Workflows

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local middleware for Claude-only WordPress content workflows |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront reduction | Rust core; Python / TS / Rust CLI | Strong when bridging local tools alongside remote HTTP/OAuth endpoints |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local daemon + Web UI | Bypasses Cursor's 40-tool ceiling cleanly + TPA security quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + Web GUI | Isolates `"WordPress CMS"` servers from coding tools via GUI workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40%–80%+ on verbose JSON (59.1% GitHub API) | Python `terse-mcp` transparent proxy | Deduplicates repetitive WordPress REST JSON keys; does NOT shrink 73-tool count |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **96.3%** on WordPress (`10,384 → 387`); **99.6%** on 5-server baseline (`193` tools, `99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps | Collapses 73 tools below Cursor's 40-tool cap (`387` tok) + `>16KB` truncation guard |

### Honest Architectural Tradeoffs for `hardfence` on WordPress

- **Requires `stdio` transport and Python `3.11+`:** `hardfence mcp-diet` wraps local `stdio` servers like `npx -y mcp-wordpress` cleanly, but offers no Web UI and no remote Streamable HTTP / OAuth proxy if you host WordPress MCP remotely across a team. Use **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, or **MetaMCP** for remote HTTP endpoints.
- **Hard `>16KB` truncation vs. lossless serialization:** When `wp_list_posts` or `wp_get_post_revisions` returns `>16KB` of Gutenberg HTML, `hardfence` truncates with pagination hints rather than performing **Terse**-style lossless JSON key folding.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Measure whether WordPress's 73 tools are breaking your Turn-1 budget or 40-tool cap
uvx hardfence mcp-audit

# 2. Check 7-day transcripts for cache collapses or unpaginated wp_list_* dumps
uvx hardfence autopsy --days 7
```

- **Publishing & e-commerce stack:** Wrapping `docdyhr/mcp-wordpress` (`10,384` tok) alongside [Shopify Dev MCP](./shopify.md) (`7,459` tok) and [Stripe MCP](./stripe.md) (`6,357` tok) inside `mcp-diet` cuts `100` upstream tools (`24,200` tokens) down to **2 micro-kernel tools (`387` tokens/turn)**.

---

## Frequently Asked Questions (FAQ)

### 1. Why does schema minification only cut `docdyhr/mcp-wordpress` by 17.0%?
Because each of its `73` REST tools already averages only `142` tokens (`2,584` total description tokens across 73 tools). Removing prose leaves `8,623` tokens of structural REST parameters—so **tool folding** (`10,384 → 387`, **-96.3%**) or a 3-meta-tool server design (`WordPress/mcp-adapter`) is essential.

### 2. Does `docdyhr/mcp-wordpress` hit Cursor's 40-tool limit?
Yes. Exposing `73` active tools exceeds Cursor's 40-tool ceiling unless you disable tool groups manually or wrap the server behind a BM25 folding proxy (`hardfence mcp-diet`, `mcpproxy-go`, or Atlassian `mcp-compressor`), which exposes only 2–5 meta-tools to the client.

### 3. How does `docdyhr/mcp-wordpress` compare to official `WordPress/mcp-adapter`?
`docdyhr/mcp-wordpress` maps WordPress REST endpoints directly to `73` flat tools (`10,384` tokens), which is easy to configure via npm (`mcp-wordpress@4.2.20`) but heavy on Layer 1 context. Official `WordPress/mcp-adapter` (GPL-2.0) uses **3 meta-tools** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) to achieve progressive discovery natively inside WordPress.

### 4. Which WordPress MCP tools cause the worst Layer 2 context explosions?
Watch out for the `19` read tools lacking `per_page`/`page` limits (`wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_seo_site_audit`) plus unpaginated `wp_list_posts` calls returning rendered HTML and Gutenberg block comments.

---

## Related Benchmarks & Navigation

- [Benchmark Index (English)](../index.md)
- [50 MCP Tools Master Token Benchmark Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Tools: [Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
