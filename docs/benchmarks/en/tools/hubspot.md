# HubSpot MCP (`@hubspot/mcp-server`) Token Benchmark: 11,753 Tokens/Turn Audit & Unpaginated Read Risk

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/hubspot.md) | [Benchmarks Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

HubSpot's official `@hubspot/mcp-server` lets AI agents inside Claude Code, Cursor, Codex CLI, or Antigravity query CRM objects, batch-create records and associations, edit custom CRM properties, log engagements, and inspect workflows directly over local `stdio`.

Probing the live server reveals **21 tools consuming 11,753 raw tokens per turn** (averaging **560 tokens/tool**). That footprint comes from a distinctive mix of emoji-structured prompt-engineering inside tool descriptions, **depth-13** batch association schemas, duplicated property-type enums, and—most dangerously on Layer 2—**8 out of 12 read tools shipping without any `limit` or `page` pagination parameters**.

---

## Audit Provenance & Key Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source** | **Local Workstation Probe** | Live local `stdio` `tools/list` probe (`mcp_probe.probe_server`) |
| **Upstream Target** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **Exposed Tools** | **21** | Objects, search, batch ops, associations, properties, engagements, workflows |
| **Raw Schema Cost (Turn 1)** | **11,753 tok/turn** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Average Tokens / Tool** | **560 tok/tool** | Driven by `inputSchema` (`58.0%`) + structured description blocks |
| **Minified Schema Cost** | **5,037 tok/turn** | `-57.1%` after trimming structured prompt blocks and `annotations` |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tok/turn** | **96.7% reduction** (`mcp_discover` + `mcp_invoke` micro-kernel) |
| **Bloat Classification** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `inputSchema` = `6,816` tok; max depth `13`; `144` props; `10` enums (`57` values) |

---

## Layer 1 Anatomy: Structured Emoji Guardrails & Depth-13 CRM Trees

Inspecting the live `@hubspot/mcp-server` `tools/list` response highlights three concrete Layer 1 bloat patterns across its 21 tools (all 21 tools also attach MCP `annotations`, alongside 18 `default` values):

1. **Emoji prompt-engineering blocks in descriptions (`3,576` tok):** Nearly every tool embeds multi-section `🎯 Purpose`, `📋 Prerequisites`, and `🛡️ Guardrails` (`Data Modification Warning...`) guidance inside its top-level `description`—reaching **1,439 characters** on `hubspot-search-objects`, **1,073 characters** on `hubspot-create-property`, and **1,043 characters** on `hubspot-create-engagement`.
2. **Depth-13 batch trees & depth-10 search ASTs (`6,816` tok = 58.0% in `inputSchema`):** `hubspot-batch-create-objects` hits **JSON depth 13** along `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`. Meanwhile, `hubspot-search-objects` (**1,252 raw tokens**) hits **depth 10** for its `filterGroups -> filters -> operator` AST (carrying a **13-value operator enum**: `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN`, etc.).
3. **Duplicated property-schema enums:** `hubspot-create-property` (**1,180 raw tokens**) and `hubspot-update-property` (**918 raw tokens**) duplicate identical 6-value `type` and 10-value `fieldType` enums across both tool definitions.

### Top 5 Heaviest Tools in `@hubspot/mcp-server`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1,252** | 503 | 1,439-char Purpose/Guardrails prose + depth-10 `filterGroups` (13-operator enum) |
| 2 | `hubspot-create-property` | **1,180** | 624 | 1,073-char description + 6-value `type` & 10-value `fieldType` enums |
| 3 | `hubspot-update-property` | **918** | 544 | Duplicates the `type` & `fieldType` property DDL enums |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | Nested batch association payload schema + guardrail prose |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | **Depth 13** `inputs -> associations -> types -> associationCategory` tree |

Even after minification strips `11,753 → 5,037` tokens (`-57.1%`), 5,037 tokens remains heavy alongside dev/workspace servers. Folding via `hardfence mcp-diet` compresses all 21 tools to **387 tokens/turn (-96.7%)**.

---

## Layer 2 Risks: 8 of 12 Read Tools Lack Pagination (`>50KB` Property Dumps)

HubSpot MCP's **Layer 2 (`tools/call`)** risk is structurally severe because **8 of its 12 read tools expose zero `limit` or `page` parameters** in their `inputSchema`:

1. **Unbounded schema & property dumps (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`):** On any mature HubSpot portal with hundreds of custom Contact/Deal/Company properties, `hubspot-list-properties` returns the entire portal's property definitions and dropdown option arrays in one shot (**easily exceeding 50KB**), while `hubspot-get-workflow` dumps complete multi-branch workflow action trees.
2. **Unprojected CRM object arrays (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`):** Calling object queries without an explicit minimal `properties` list returns bloated CRM objects full of timestamps, `archived` flags, and nested `associations` that replay on every subsequent turn.

### Practical HubSpot Hygiene Rules

- **Prefer single-property lookup:** Call `hubspot-get-property` when inspecting a specific field instead of dumping the full portal catalog via `hubspot-list-properties`.
- **Always project `properties` + `limit` + `after`:** On `hubspot-search-objects` and `hubspot-list-objects`, pass only the 3–5 property names you need, a small `limit` (e.g., `10`–`25`), and paginate via `after`.
- **Enforce a `16KB` response ceiling:** Protect sessions against accidental `hubspot-list-properties` or `hubspot-get-workflow` explosions using `mcp-diet`'s `16KB` truncation rail.

---

## 6 MCP Token-Reduction Solutions Compared

Across heavy workstations (where a 5-server baseline of **193 tools = 99,331 tok/turn** folds to **387 tok/turn**, `-99.6%`) or CRM + marketing ops stacks, six real solutions address HubSpot's bloat from complementary angles:

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra proxies | Zero local proxy overhead inside Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in cap | Claude Code, Cursor, Codex, Antigravity | 70%–97% upfront schema reduction | Rust core + Python / TS / Rust CLI | Supports `stdio`, Streamable HTTP, OAuth, and `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | BM25 lazy retrieval + Tool Poisoning Attack (TPA) quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker + DB + Web GUI | Visual workspace isolation (e.g., Growth/CRM vs. Engineering) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any `stdio` MCP client | 40%–80%+ (59.1% on GitHub API JSON) | Python `terse-mcp` transparent proxy | Lossless `__terse_table__` compression for CRM record & property arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB` Cap + Audit | Any `stdio` MCP client | **96.7%** on HubSpot (11,753 → **387** tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | `<0.2ms` BM25 folding, `16KB` cap against `>50KB` property dumps, offline forensics |

### Solution Breakdown & Honest Tradeoffs

1. **Anthropic Tool Search (`defer_loading`):** Defers property DDL and workflow tools inside Claude Code (~85% upfront reduction). *Tradeoff:* Locked to Anthropic API / Claude Code; does not cover Cursor or Codex CLI, and does not cap 50KB `hubspot-list-properties` responses.
2. **Atlassian Labs `mcp-compressor`:** Strips HubSpot's emoji guardrails/enums behind `get_tool_schema` + `invoke_tool`, and its opt-in `--shrinkfit` (>20,000 chars) catches runaway `hubspot-list-properties` dumps. *Tradeoff:* Requires native compiled packages and lacks offline session billing forensics.
3. **`mcpproxy-go`:** Great for teams running HubSpot alongside community MCPs who want **TPA quarantine** and a local Go daemon. *Tradeoff:* Extra daemon management for solo developers and no lossless Layer 2 JSON compaction.
4. **MetaMCP:** Separates `"HubSpot RevOps"` from `"Code"` via Web GUI namespaces. *Tradeoff:* Requires Docker/Node.js + database and still loads all 11,753 HubSpot tokens upfront inside the active CRM workspace.
5. **Terse:** Compresses HubSpot's repetitive CRM property arrays and `hubspot-search-objects` result sets losslessly via `__terse_table__`. *Tradeoff:* Does not reduce the 11,753-token Turn-1 schema tax unless stacked behind a Layer 1 folder.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Folds all 21 HubSpot tools from **11,753 → 387 tokens/turn (-96.7%)**, catches unpaginated `>50KB` `hubspot-list-properties` or `hubspot-get-workflow` dumps at `16KB` (`16,384` bytes), and tracks historical replay bloat via `token-autopsy`. *Honest tradeoffs:* `stdio`-only today (no Web GUI and no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and performs hard `>16KB` truncation rather than Terse-style lossless encoding.

---

## 60-Second Self-Audit & HubSpot Mitigation Playbook

```bash
# 1. Measure HubSpot + co-mounted MCP schema cost offline
uvx hardfence mcp-audit

# 2. Check the last 7 days for property-list dumps or prompt-cache collapses
uvx hardfence autopsy --days 7
```

- **Eliminate the 11,753-token Turn-1 tax:** Wrap `@hubspot/mcp-server` behind **`hardfence mcp-diet`** (or **`mcp-compressor`** / **`defer_loading`**) so property-DDL and batch-association schemas load only when required.
- **Stop unpaginated Layer 2 explosions:** Use `hubspot-get-property` over `hubspot-list-properties`, enforce `properties` projection + `limit` on search/list calls, and stack **Terse** underneath `mcp-diet` if you process large CRM exports.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `@hubspot/mcp-server` reach 11,753 tokens across just 21 tools?
Two compounding drivers: structured emoji prompt-engineering (`🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`) adds `3,576` tokens of prose, while `inputSchema` (`6,816` tok = 58.0%) embeds depth-13 batch association objects, depth-10 search `filterGroups`, and duplicated `type`/`fieldType` enums across `hubspot-create-property` and `hubspot-update-property`.

### 2. Why are HubSpot's read tools prone to Layer 2 context blowups?
Because **8 of 12 read tools** (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`, etc.) expose no `limit` or `page` parameter in their schema. On mature portals, calling `hubspot-list-properties` dumps over 50KB of custom property JSON in a single turn.

### 3. Does HubSpot's `hubspot-search-objects` support filtering and pagination?
Yes—`hubspot-search-objects` supports `filterGroups`, `properties`, `limit`, and `after`. Always pass a narrow `properties` array and small `limit` so returned CRM objects stay compact.

### 4. Should I use `Terse` or `hardfence mcp-diet` for HubSpot?
Start with `hardfence mcp-diet` (or `mcp-compressor` / `defer_loading`) to cut Turn-1 schemas by **96.7%** (`11,753 → 387` tok) and cap runaway unpaginated reads at `16KB`. Add `Terse` underneath if your workflow regularly pulls multi-record CRM search lists under `16KB`–`50KB` with heavy key repetition.

---

## Related Benchmarks

- [Benchmarks Home](../index.md)
- [50 MCP Tools Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer CRM & Ops Benchmarks: [Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
