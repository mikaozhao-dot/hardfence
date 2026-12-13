# Shopify Dev MCP Token Benchmark (`@shopify/dev-mcp@1.19.6`): How 5 Tools Burn 7,459 Tokens/Turn & How `learn_shopify_api` Drives 56.4% of the Bill

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/shopify.md) | [Benchmark Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Most developers assume token bloat only happens on 50-to-150-tool enterprise MCP servers. `@shopify/dev-mcp@1.19.6` disproves that assumption with **just 5 tools**: in a direct **Local Workstation Probe**, those 5 tools inject **7,459 tokens per turn** (`1,492` tokens per tool on average—the **highest per-tool density in all of Category 4**).

Folding the server behind `hardfence mcp-diet` collapses the Turn-1 schema load from `7,459` down to **387 tokens/turn** (**-94.8%**), while schema minification alone (`minify_tool_schema()`) drops it by **76.4%** (`1,764` tokens) because almost two-thirds of the entire payload is prompt-engineering prose stuffed into tool descriptions.

---

## Measurement Provenance & Quantitative Summary

| Metric | Measured Value | Evidence & Methodology Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** | Live `stdio` `tools/list` capture via `mcp_probe.probe_server` |
| **Probe Target** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js` (`@shopify/dev-mcp@1.19.6`) | Deterministic token formula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Exposed Tools** | `5` | `learn_shopify_api`, `validate`, `feedback`, `validate_theme`, `search_docs_chunks` |
| **Raw Upfront Schema Tokens** | `7,459` tok/turn | `4,808` top-level `description` (64.5%) + `2,475` `inputSchema` + `execution` key |
| **Average Tokens / Tool** | `1,492` tok | Highest per-tool schema average across all 16 Category 4 Office/SaaS servers |
| **Minified Schema Tokens** | `1,764` tok/turn | `-76.4%` from stripping verbose manual prose (`learn_shopify_api`: `4,209 → 326`) |
| **Folded Tokens (`mcp-diet`)** | **`387`** tok/turn | **94.8% reduction** via `mcp_discover` + `mcp_invoke` micro-kernel |
| **Primary Bloat Drivers** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `13,488`-char onboarding manual + duplicated `22`/`23`-value `api` enums |

---

## Why 5 Shopify Tools Burn 7,459 Tokens Upfront (Layer 1 Analysis)

`@shopify/dev-mcp@1.19.6` exhibits a classic **"prompt-manual-inside-schema"** anti-pattern. Instead of concise tool contracts, it treats the `tools/list` payload as an always-loaded system prompt:

1. **One monolithic onboarding manual (`learn_shopify_api` = `4,209` tokens = 56.4% of the server):** Over half of `@shopify/dev-mcp`'s entire footprint lives inside a single tool. `learn_shopify_api` embeds a **13,488-character (`3,694`-token) top-level `description`** packed with urgent workflow rules (`🚨 MANDATORY FIRST STEP`), API-selection checklists, and a **22-value `api` enum** (`flow`, `use-shopify-cli`, `ucp`, `admin`, `shopifyql`, `storefront-graphql`, `partner`, `customer`, and more). Because the actual parameter schema is relatively compact, schema minification shrinks `learn_shopify_api` from `4,209` down to **`326` tokens (-92.3%)**!
2. **Duplicated multi-API enums across validation tools (`validate` & `feedback`):** `validate` (`1,167` tokens, nesting depth `7`) repeats a **23-value `api` enum** alongside an 8-value `fileType` enum; `feedback` (`1,006` tokens) adds a `1,866`-character capability scorecard prompt plus 5 enums totaling 19 values.
3. **Top-level prose dominance (`64.5%`) + `execution` metadata:** Across all 5 tools, top-level `description` strings consume `4,808` of `7,459` tokens (`64.5%`), paired with `10` enums (`77` enum values total) and MCP `execution` keys.

### All 5 Tools in `@shopify/dev-mcp@1.19.6` Ranked by Token Weight

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Bloat Driver |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4,209` | `326` | `13,488`-char mandatory workflow manual (`3,694` tok) + 22-value `api` enum |
| `validate` | `1,167` | `555` | Nesting depth `7` + duplicated 23-value `api` enum + 8-value `fileType` enum |
| `feedback` | `1,006` | `417` | `1,866`-char capability scorecard instructions + 5 enums (19 values) |
| `validate_theme` | `624` | `241` | Theme Liquid/JSON validation instructions + nested file validation schema |
| `search_docs_chunks` | `453` | `225` | Chunk search guidance + `conversationId` / `max_num_results` parameters |

Even if you think `7,459` tokens is bearable on a single Turn-1 request, remember that `@shopify/dev-mcp` is rarely mounted alone—commerce engineering workspaces routinely mount [Stripe MCP](./stripe.md) (`6,357` tok), [WordPress MCP](./wordpress.md) (`10,384` tok), or [n8n MCP](./n8n.md) (`13,530` tok) at the same time, and any 5-minute prompt-cache TTL expiry during local Shopify CLI dev-server builds triggers full uncached prefix re-billing.

---

## Layer 2 Cost Risk: Documentation Chunks & Validation Diagnostics

Once the agent starts calling Shopify Dev tools, **Layer 2 (`tools/call` payload growth)** comes from two workflows:

- **Unscoped `learn_shopify_api` & `search_docs_chunks` responses:** Calling `learn_shopify_api` returns extensive GraphQL Admin/Storefront API specs, Liquid references, and onboarding excerpts. Calling `search_docs_chunks` with a high `max_num_results` injects multiple long Markdown documentation chunks into message history—chunks that stay in context and get replayed on every code-editing turn afterward.
- **Multi-file `validate` & `validate_theme` diagnostic dumps:** Passing large theme directories or multi-operation GraphQL documents produces verbose per-file warning arrays and schema mismatch traces.

### Practical Layer 2 Mitigations for Shopify Dev MCP

1. **Preserve `conversationId` across calls:** Call `learn_shopify_api` once per target `api` (`admin`, `storefront-graphql`, `shopifyql`, etc.) and pass the returned `conversationId` rather than re-fetching full API onboarding guides repeatedly.
2. **Cap `search_docs_chunks` with `max_num_results: 3`–`5`:** Avoid broad multi-topic queries that pull 10+ chunks into context at once.
3. **Validate scoped file subsets:** Pass only modified `.liquid` / `.graphql` files to `validate_theme` and `validate`, and rely on `hardfence`'s `>16KB` truncation guard (or **Terse** if processing large structured JSON validation reports) to stop oversized diagnostics from filling the context window.

---

## 6 MCP Token-Reduction Tools Compared for Shopify Dev Workflows

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero extra local middleware for pure Claude Code Shopify theme/app work |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront reduction | Rust core; Python / TS / Rust CLI | Tunable compression levels + `--shrinkfit` (>20k char) response trimming |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local daemon + Web UI | BM25 lazy discovery + TPA quarantine when combining Shopify with community MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + Web GUI | Isolates `"Shopify Storefront"` projects from unrelated backend/ops MCP catalogs |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40%–80%+ on verbose JSON (59.1% GitHub API) | Python `terse-mcp` transparent proxy | Compresses large repetitive JSON validation outputs; does NOT reduce `7,459` Layer 1 tax alone |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **94.8%** on Shopify (`7,459 → 387`); **99.6%** on 5-server baseline (`193` tools, `99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep offline BM25 proxy (`mcp-diet`) + `token-autopsy` forensics & `>16KB` cap |

### Honest Architectural Tradeoffs for `hardfence` on Shopify

- **Requires `mcp_discover` before calling `learn_shopify_api`:** Because `@shopify/dev-mcp` relies heavily on its `13,488`-character manual inside `learn_shopify_api`, folding via `mcp-diet` hides those instructions until the agent calls `mcp_discover`. That saves **94.8%** (`7,459 → 387` tokens/turn) on every non-Shopify turn and cold start, at the cost of one lightweight discovery turn when Shopify API lookups actually begin.
- **No Web GUI, HTTP proxy, or lossless JSON serializer:** `hardfence mcp-diet` is `stdio`-only, requires Python `3.11+`, has no Web UI or remote HTTP transport, and truncates `>16KB` tool responses rather than applying **Terse**-style lossless JSON serialization.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Confirm Shopify's exact Turn-1 weight alongside your other mounted MCPs (offline)
uvx hardfence mcp-audit

# 2. Check 7-day transcripts to see whether Layer 1 schemas or docs chunks dominate spend
uvx hardfence autopsy --days 7
```

- **Co-mounting Shopify + Stripe + CMS tools:** Wrap `@shopify/dev-mcp` (`7,459` tok), [Stripe MCP](./stripe.md) (`6,357` tok), and [WordPress MCP](./wordpress.md) (`10,384` tok) behind `hardfence mcp-diet` (or **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) so the combined `24,200`-token commerce stack collapses to **387 tokens/turn**.

---

## Frequently Asked Questions (FAQ)

### 1. How can a 5-tool MCP server like `@shopify/dev-mcp` consume 7,459 tokens?
Because `64.5%` (`4,808` tokens) of the server's `tools/list` payload is instructional prose—led by `learn_shopify_api` (`4,209` tokens), which embeds a `13,488`-character onboarding manual and a 22-value `api` enum directly inside its tool definition.

### 2. Why does minification cut `@shopify/dev-mcp` by 76.4% when it barely dents OpenAPI servers?
`minify_tool_schema()` strips verbose narrative tutorials and redundant property descriptions while preserving structural parameter types and names. Since `learn_shopify_api` shrinks from `4,209` to `326` tokens (-92.3%) once prose is stripped, `@shopify/dev-mcp` compresses sharply—and folding behind `mcp-diet` pushes total upfront cost all the way down to `387` tokens/turn (**-94.8%**).

### 3. Does hiding `learn_shopify_api`'s instructions behind `mcp-diet` break Shopify code generation?
No—as soon as the agent runs `mcp_discover` for Shopify APIs, it retrieves the minified schema cleanly on demand. Meanwhile, every subagent, chat turn, or coding session that does *not* actively query Shopify APIs avoids paying the `7,459`-token upfront tax.

### 4. Should I use `hardfence` or `Terse` for Shopify Dev MCP?
Start with Layer 1 folding (`hardfence mcp-diet`, `mcp-compressor`, or Anthropic `defer_loading`), because **7,459 tokens upfront on 5 tools** is overwhelmingly a Layer 1 schema-prose problem. Only add **Terse** if your Layer 2 `validate` calls repeatedly return massive structured JSON diagnostic arrays.

---

## Related Benchmarks & Navigation

- [Benchmark Index (English)](../index.md)
- [50 MCP Tools Master Token Benchmark Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Tools: [Stripe MCP](./stripe.md) | [WordPress MCP](./wordpress.md) | [n8n MCP](./n8n.md) | [Notion MCP](./notion.md)
