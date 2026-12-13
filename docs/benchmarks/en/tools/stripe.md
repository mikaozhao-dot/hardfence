# Stripe MCP Token Benchmark (`@stripe/mcp@0.2.5`): Why 22 Payment Tools Cost 6,357 Tokens/Turn & How to Cut It by 93.9%

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/stripe.md) | [Benchmark Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Connecting an AI coding or billing-ops agent directly to Stripe via the Model Context Protocol (MCP) makes customer lookups, invoice checks, subscription updates, and dispute handling immediate—until you inspect your Turn-1 prompt weight. In a direct **Local Workstation Probe** of `@stripe/mcp@0.2.5 --tools=all`, the server injects **6,357 tokens per turn** across **22 tools** (`289` tokens per tool on average) before a single user prompt is sent. Folded behind `hardfence mcp-diet`, that upfront footprint drops to **387 tokens/turn** (**-93.9%**).

Critically, `@stripe/mcp@0.2.5` is also the **final local `stdio` release** in the `@stripe/mcp` line: starting with `@stripe/mcp@0.3.x`, Stripe moved tool definitions server-side to its hosted remote endpoint (`https://mcp.stripe.com`), which changes both transport choices and which optimization proxies can wrap it.

---

## Measurement Provenance & Quantitative Summary

| Metric | Measured Value | Evidence & Methodology Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** | Live `stdio` `tools/list` capture via `mcp_probe.probe_server` |
| **Probe Command** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | Deterministic token formula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Exposed Tools** | `22` | Full `--tools=all` catalog in final local `stdio` build (`0.2.5`) |
| **Raw Upfront Schema Tokens** | `6,357` tok/turn | `1,796` top-level `description` + `2,970` `inputSchema` + `1,591` `annotations`/`execution` |
| **Average Tokens / Tool** | `289` tok | Above typical lightweight APIs due to duplicated arg prose & metadata |
| **Minified Schema Tokens** | `3,031` tok/turn | `-52.3%` from schema/metadata stripping alone (`minify_tool_schema()`) |
| **Folded Tokens (`mcp-diet`)** | **`387`** tok/turn | **93.9% reduction** via `mcp_discover` + `mcp_invoke` micro-kernel |
| **Primary Bloat Drivers** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Arg-by-arg docstring duplication + universal `annotations` & `execution` keys |

---

## Why Stripe MCP Consumes 6,357 Tokens Upfront (Layer 1 Analysis)

Unlike REST-generated OpenAPI wrappers that dump 100+ raw endpoints, `@stripe/mcp@0.2.5` only registers `22` curated billing and documentation tools. Yet its raw schema still reaches `6,357` tokens (`289` tok/tool) because of three distinct Layer 1 mechanics:

1. **Arg-by-arg docstring duplication (`1,796` top-level description tokens):** Stripe's TypeScript tool definitions manually enumerate parameters in bulleted prose inside the tool's top-level `description` (for example, `It takes several arguments:` followed by `- name (str): ...`), and then repeat the exact same explanations inside `inputSchema.properties[*].description`. On `create_coupon`, top-level prose consumes 665 characters alongside 643 characters of property descriptions. `update_subscription` embeds 885 characters in its top description alone.
2. **Metadata overhead outside `description` and `inputSchema` (`1,591` tokens = 25.0%):** Every single one of the `22` tools carries both MCP `annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) and an `execution` block. Together, those two non-parameter metadata keys add `1,591` tokens—a quarter of the entire server's Turn-1 tax.
3. **Nested subscription schemas & status enums (`Deep schemas`, `Redundant enums`):** `update_subscription` reaches JSON nesting depth `6` (`items.items.properties.id.type`) and carries a 4-value `proration_behavior` enum; `list_subscriptions` embeds an 8-value `status` enum; and `search_stripe_documentation` embeds an 8-value category enum.

### Top 5 Heaviest Tools in `@stripe/mcp@0.2.5`

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Bloat Driver |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | Duplicated argument prose (`665` + `643` chars) + discount/currency parameter validation |
| `update_subscription` | `599` | `239` | `885`-char top docstring + depth-6 `items` array + `proration_behavior` enum |
| `update_dispute` | `570` | `268` | `683`-char top docstring + evidence submission parameter definitions + `annotations` |
| `list_subscriptions` | `366` | `201` | 8-value subscription `status` enum + `customer`/`price` filter descriptions |
| `list_disputes` | `323` | `159` | Pagination cursor/limit prose + `charge`/`payment_intent` filter metadata |

Because `2,970` tokens sit inside `inputSchema` while `3,387` tokens sit in duplicated docstrings and `annotations`/`execution` metadata, `hardfence`'s lossless schema minifier cuts `@stripe/mcp` by **52.3%** (`6,357` → `3,031` tokens) before lazy discovery even begins. Folding behind `mcp-diet` reduces the standing Turn-1 footprint to **387 tokens/turn** (**-93.9%**), and keeps that fixed `387`-token ceiling even when co-mounted alongside heavy CRM or automation servers like [HubSpot MCP](./hubspot.md) or [n8n MCP](./n8n.md).

---

## Layer 2 Cost Risk: Stripe Object Snowballing in `tools/call`

Even though `6,357` tokens of Layer 1 schema is modest compared to monolithic servers like [Home Assistant MCP](./home-assistant.md) (`88,301` tokens), **Layer 2 (`tools/call` response bloat)** escalates billing sessions quickly:

- **Deep nested Stripe JSON objects (`list_invoices`, `list_payment_intents`, `list_subscriptions`, `list_customers`, `list_disputes`):** Stripe's API payloads are famously wide and deeply nested. Each invoice object includes `lines.data[]`, `payment_settings`, `automatic_tax`, `status_transitions`, `customer_address`, and `metadata` blocks. Requesting just `limit: 10` on `list_invoices` or `list_payment_intents` regularly returns **16KB–40KB+** of repetitive JSON, which is then replayed on every subsequent turn in conversation history.
- **Unbounded documentation search (`search_stripe_documentation`):** The documentation lookup tool exposes **no `limit` parameter** in its `inputSchema`—meaning broad queries (`"Stripe webhook signature verification"` or `"Subscription proration"`) can inject multiple multi-kilobyte documentation chunks directly into the message transcript.
- **Prompt cache TTL misses:** In billing/support debugging, engineers frequently pause for 5+ minutes to inspect Stripe Dashboard logs or test webhook payloads locally, invalidating provider prompt caches so the entire `tools/list` prefix and replayed `tools/call` JSON get re-billed at uncached or cache-write rates.

### Practical Layer 2 Mitigations for Stripe MCP

1. **Tighten `limit` and pre-filter IDs:** Always pass `limit: 5` to `limit: 10` on `list_invoices`, `list_payment_intents`, and `list_subscriptions`, and scope by `customer`, `payment_intent`, or `status` before fetching lists.
2. **Constrain documentation queries:** Keep `search_stripe_documentation` `question` strings narrow and specific to a single API object or error code.
3. **Cap or structurally compress bulk billing lists:** Pair Layer 1 folding with `hardfence`'s deterministic `>16KB` truncation rail (preventing accidental 50-invoice dumps) or stack **Terse** when auditing tabular Stripe object lists where preserving every line-item field losslessly matters.
4. **Account for v0.2.5 vs. v0.3.x transport:** If you pin `@stripe/mcp@0.2.5 --tools=all` (or `--tools=invoices.read,customers.read`) over local `stdio`, any `stdio` proxy (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, `Terse`) works directly. If you migrate to Stripe's hosted `https://mcp.stripe.com` (`@stripe/mcp@0.3.x`+), you need an HTTP/OAuth-capable proxy (`mcp-compressor`, `mcpproxy-go`, `MetaMCP`) or Anthropic native `defer_loading`.

---

## 6 MCP Token-Reduction Tools Compared for Stripe Workflows

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local middleware; works cleanly with hosted `https://mcp.stripe.com` inside Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront reduction | Rust core; Python / TS / Rust CLI + OAuth/HTTP | Bridges both `@stripe/mcp@0.2.5` (`stdio`) and hosted `https://mcp.stripe.com` (`HTTP` + OAuth) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & SARIF checks when mixing payment & third-party MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + Web GUI | Isolates `"Billing Ops"` workspaces from daily coding workspaces without editing JSON |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40%–80%+ on verbose JSON (59.1% GitHub API) | Python `terse-mcp` transparent proxy | Lossless `__terse_table__` / `__terse_dict__` deduplication on deep `list_invoices` arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **93.9%** on Stripe (`6,357 → 387`); **99.6%** on 5-server baseline (`193` tools, `99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep offline BM25 proxy (`mcp-diet`) + `token-autopsy` forensics & `>16KB` cap |

### Honest Architectural Tradeoffs for `hardfence` on Stripe

- **Local `stdio` only (`@stripe/mcp@0.2.5` or local `stdio` bridges):** `hardfence mcp-diet` does not provide a Web UI or a remote Streamable HTTP / OAuth proxy for Stripe's hosted `https://mcp.stripe.com` (`0.3.x`). If your team requires remote OAuth over Streamable HTTP, use **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, or **Anthropic `defer_loading`** instead.
- **Python `3.11+` runtime & `16KB` hard truncation:** Requires Python `3.11+` locally, and enforces a hard `>16KB` response ceiling with pagination hints rather than **Terse**-style lossless JSON structural encoding. For workflows that pull multi-page `list_invoices` arrays intact, stack **Terse** or tighten `limit`.

---

## 60-Second Self-Audit & Configuration Playbook

Verify whether Stripe's `6,357`-token schema or bloated Layer 2 invoice payloads are driving your session burn before choosing middleware:

```bash
# 1. Measure exact Turn-1 schema weight across your local MCP config (offline, 0 network calls)
uvx hardfence mcp-audit

# 2. Inspect last 7 days of sessions for prompt-cache collapses & large tool responses
uvx hardfence autopsy --days 7
```

- **When Stripe runs standalone in `@stripe/mcp@0.2.5`:** Switching `--tools=all` (`22` tools, `6,357` tok) down to only read-only scopes or folding via `mcp-diet` cuts Turn-1 overhead to **387 tokens**.
- **When Stripe is co-mounted with commerce & CRM servers:** Combine `@stripe/mcp@0.2.5`, [Shopify Dev MCP](./shopify.md) (`7,459` tok), and [HubSpot MCP](./hubspot.md) (`11,753` tok) behind a single `mcp-diet` wrapper so the combined `25,569`-token schema pool collapses to **387 tokens/turn**.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `@stripe/mcp@0.2.5` use 6,357 tokens for just 22 tools?
Two avoidable patterns inflate its `tools/list` payload: every tool repeats its parameter documentation both in the top-level `description` and inside `inputSchema.properties[*].description` (`1,796` + `2,970` tokens), and all `22` tools attach `annotations` plus `execution` blocks (`1,591` tokens of pure metadata overhead).

### 2. What changed between `@stripe/mcp@0.2.5` and `@stripe/mcp@0.3.x`?
`@stripe/mcp@0.2.5` is the final local `stdio` build with embedded tool schemas (`22` tools under `--tools=all`). In `@stripe/mcp@0.3.x`, Stripe moved tool definitions server-side to the hosted remote endpoint `https://mcp.stripe.com`, so local `stdio`-only proxies like `hardfence mcp-diet` apply to pinned `@stripe/mcp@0.2.5` setups, while remote OAuth connections suit Atlassian `mcp-compressor`, `mcpproxy-go`, or Anthropic `defer_loading`.

### 3. Does folding `@stripe/mcp` behind `mcp-diet` save money if I only use Stripe?
Yes—on `@stripe/mcp@0.2.5 --tools=all`, folding reduces Turn-1 schema overhead from `6,357` tokens to `387` tokens (**-93.9%**). The savings grow even larger when Stripe shares a `.mcp.json` profile with servers like [Shopify Dev MCP](./shopify.md) or [WordPress MCP](./wordpress.md), where the `387`-token micro-kernel amortizes across all mounted servers.

### 4. Why do `list_invoices` and `list_payment_intents` still spike context even after schema folding?
Because Layer 1 folding only removes upfront `tools/list` schemas. A single `list_invoices` call returning 10–20 full Stripe invoice objects injects deeply nested `lines.data`, `tax`, and `payment_method_details` JSON into conversation history, where it is replayed on every subsequent turn. Pass `limit: 5`, filter by `customer`, and pair with `hardfence`'s `16KB` truncation rail or **Terse** lossless compression.

---

## Related Benchmarks & Navigation

- [Benchmark Index (English)](../index.md)
- [50 MCP Tools Master Token Benchmark Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Tools: [Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
