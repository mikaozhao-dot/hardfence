# Notion MCP Token Benchmark: 23,921 Tokens, OpenAPI `inputSchema` Density & Minification Limits

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/notion.md) | [Benchmarks Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Wiring `@notionhq/notion-mcp-server` into Claude Code, Cursor, Codex CLI, or Antigravity looks deceptively simple—it registers just **24 tools**. Yet a live stdio probe reveals **23,921 tokens/turn** on Turn 1, averaging **997 tokens per tool**. More importantly, because **93.8%** of that weight sits inside OpenAPI-generated `inputSchema` payloads rather than verbose descriptions, naive schema minification barely scratches it (**-7.9%**), making lazy discovery folding (**-98.4%**) essential.

---

## Measurement Provenance & Baseline Metrics

| Metric | Measured Value | Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** | `mcp_probe.probe_server`: `NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **Exposed Tools** | **24** | OpenAPI-derived `API-*` endpoints (`API-post-search`, `API-patch-page`, `API-query-data-source`, etc.) |
| **Raw Schema Footprint (Layer 1)** | **23,921 tokens / turn** | Averaging **997 tokens / tool** (highest per-tool density among local KB probes) |
| **Minified Schema Footprint** | **22,030 tokens / turn** | Minification saves only **-7.9%** (`1,891` tokens) |
| **Folded Footprint (`mcp-diet`)** | **387 tokens / turn** | **98.4%** Layer 1 reduction (saves `23,534` tokens/turn) |
| **Primary Bloat Tag** | `Deep schemas` | `22,445` of `23,921` tokens sit inside `inputSchema` |

---

## Layer 1 Schema Diagnosis: Why OpenAPI Generation Defeats Minification

Unlike prose-heavy MCP servers such as [Obsidian MCP](../tools/obsidian.md) (where 30.7% of tokens are instructions), `@notionhq/notion-mcp-server` has **tiny top-level descriptions (`521` tokens total across all 24 tools)** and modest `annotations` (`375` tokens). Instead, **22,445 tokens (93.8%)** are locked inside deeply nested `inputSchema` graphs generated directly from Notion's REST OpenAPI specification:

- **Deep union and property trees:** Schemas reach **nesting depth 10** and pack **100 enum definitions (129 values)** covering Notion block types, rich-text styling flags, color palettes, filter compound operators (`and`/`or`), and markdown patch unions.
- **Minification hits a hard wall:** Stripping docstrings and whitespace only lowers the catalog from `23,921` to **`22,030` tokens (-7.9%)**. Even minified, Notion's 24 tools still occupy over 11% of a 200k context window on every fresh turn or subagent spawn—whereas folding behind `mcp_discover` + `mcp_invoke` drops Turn-1 overhead to **387 tokens/turn (-98.4%)**.

### Top 5 Heaviest Tools in `@notionhq/notion-mcp-server`

| Tool Name | Raw Tokens | Minified Tokens | Why It Stays Heavy After Minification |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1,794** | 1,330 | Depth-5 union schema with 20 properties for markdown search/replace & page updates |
| `API-post-search` | **1,459** | 1,047 | Workspace search filters, sort object unions, and pagination cursors |
| `API-patch-page` | **1,215** | 1,075 | Nested page property maps, icon/cover unions, and archive flags |
| `API-post-page` | **1,114** | 994 | Parent object unions (`page_id` / `database_id` / `data_source_id`), properties, and child block arrays |
| `API-query-data-source` | **1,051** | 1,029 | Compound database filter AST (`and`/`or`/type predicates) and multi-key sorts |

Notice `API-query-data-source`: minification removes just **22 tokens** (`1,051 → 1,029`) because nearly every byte is structural JSON Schema.

---

## Layer 2 Response Bloat Risks (`tools/call`)

Notion's REST responses are notoriously verbose in multi-turn sessions, compounding Layer 1 costs:

1. **Block-tree JSON inflation (`API-get-block-children`, `API-retrieve-a-block`):** Every single paragraph, heading, bullet, or callout returns nested `rich_text[]` arrays, `annotations` objects, `parent` pointers, and `created_by` / `last_edited_by` UUID blocks. A medium 1,500-word spec page can expand into `20KB–45KB` of raw Notion block JSON.
2. **Wide database row dumps (`API-query-data-source`):** Returning 100 database rows without property filtering dumps full multi-column property dictionaries (select options, relation ID arrays, date objects, and user objects) for every row.

**Practical Layer 2 mitigations:**
- Prefer `API-retrieve-page-markdown` over `API-get-block-children` whenever you only need readable page text rather than block UUIDs.
- Always pass tight `page_size` bounds and `filter_properties` on `API-query-data-source` / `API-retrieve-a-page`.
- Keep `mcp-diet`'s `>16KB` truncation rail active (or stack **Terse** upstream if you run repeated structured database queries that must stay lossless).

---

## 6 MCP Token-Reduction Solutions Compared

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local proxy; native prompt-cache integration |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70–97% upfront schema reduction | Rust core; Python / TS / Rust packages + CLI | Configurable compression + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local proxy daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & approval gates |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Docker / Node.js gateway + backing DB + Web GUI | Visual workspace boundaries across projects |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40–80%+ on verbose JSON outputs | Python `terse-mcp` transparent stdio proxy | Lossless `__terse_table__` compression on Notion row/block arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **98.4%** on Notion (`23,921 → 387` tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep `<0.2ms` BM25 folding + `token-autopsy` forensics |

### Tradeoffs When Deploying with Notion MCP

- **Anthropic Tool Search (`defer_loading`):** Great for Claude-only pipelines, eliminating most of Notion's `23,921`-token cold-start tax with zero local wrappers—though it will not help in Cursor or Codex CLI, nor shrink `API-get-block-children` payloads.
- **Atlassian `mcp-compressor`:** Solid cross-client proxy; use maximum folding rather than description-only minification since Notion's descriptions are already just `521` tokens. Useful if you also connect remote HTTP/OAuth servers.
- **`mcpproxy-go`:** Strong choice if Notion runs alongside community MCPs and you want BM25 lazy loading plus TPA security quarantine in a single Go daemon.
- **MetaMCP:** Lets you isolate Notion into a `"Docs & PM"` workspace so coding sessions stay lean, but inside that workspace all `23,921` tokens still load unless paired with lazy discovery.
- **Terse:** Because Notion block and database responses repeat identical keys (`rich_text`, `annotations`, `plain_text`, `type`) dozens of times per call, **Terse** shines as a Layer 2 companion—just never rely on it alone since it leaves all `23,921` Layer 1 schema tokens untouched.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Folds all 24 `API-*` tools down to **387 tokens/turn (-98.4%)** with zero external dependencies. **Honest tradeoffs:** `stdio`-only today (no Web GUI, no remote HTTP/OAuth proxy), requires **Python 3.11+**, and enforces a hard `>16KB` response cap with pagination hints rather than Terse-style lossless structural serialization.

---

## 60-Second CLI Self-Audit & Playbook

Verify Notion's live token cost inside your own client config (read-only, zero network calls):

```bash
uvx hardfence mcp-audit
```

Check historical session transcripts to see whether Turn-1 schema writes or `API-get-block-children` / `API-query-data-source` responses dominate your bill:

```bash
uvx hardfence autopsy --days 7
```

1. **Immediate Layer 1 fix:** Wrap `@notionhq/notion-mcp-server` with `mcp-diet` (`387` tok/turn), `mcp-compressor`, `mcpproxy-go`, or Claude `defer_loading`.
2. **Layer 2 hygiene:** Default to `API-retrieve-page-markdown` for reads, pass `page_size` + `filter_properties` on database queries, and stack **Terse** if you pull large lossless row sets.

---

## Frequently Asked Questions (FAQ)

### 1. Why does Notion MCP cost 23,921 tokens for only 24 tools?
`@notionhq/notion-mcp-server` auto-generates `API-*` schemas directly from Notion's OpenAPI specification, embedding 10-level nested property filters, rich-text objects, and **100 enum blocks** inside `inputSchema`—pushing average tool weight to **997 tokens/tool**.

### 2. Why didn't schema compression/minification reduce Notion MCP much?
Because **93.8% (`22,445` tokens)** of Notion's footprint is structural `inputSchema` fields and nested unions rather than long prose docstrings (`521` tokens total). Minifying whitespace and descriptions only trims **-7.9%** (`23,921 → 22,030`), whereas lazy tool folding cuts **98.4%** down to **387 tokens/turn**.

### 3. Should I use `API-retrieve-page-markdown` instead of `API-get-block-children`?
Yes, for reading page content. `API-get-block-children` returns verbose per-block JSON (UUIDs, `rich_text[]`, `annotations`, user references) that inflates Layer 2 conversation replay, whereas Markdown retrieval stays compact unless you specifically need block IDs to edit individual blocks.

### 4. Can I combine `hardfence mcp-diet` with `Terse` on Notion MCP?
Yes. Layer 1 folding (`mcp-diet` / `mcp-compressor` / `defer_loading`) removes the `23,921`-token upfront schema tax, while `Terse` compresses repetitive Layer 2 `API-query-data-source` and block-list JSON payloads before hitting the `16KB` truncation ceiling.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Database, Knowledge & Office/SaaS MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Peer Knowledge & SaaS Benchmarks:** [Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **Directory:** [Benchmarks Index](../index.md)
