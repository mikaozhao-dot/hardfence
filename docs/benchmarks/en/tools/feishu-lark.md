# Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) Token Benchmark: 14,153 Tokens/Turn Preset Audit & Depth-18 OpenAPI Schema Analysis

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/feishu-lark.md) | [Benchmarks Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

ByteDance's official `@larksuiteoapi/lark-mcp` server connects AI coding and operations agents directly to Feishu / Lark group chats, Bitable (multi-dimensional spreadsheets), Docs, Wiki nodes, Contacts, and Drive permissions. It is a staple in bilingual engineering and ops workflows across Claude Code, Cursor, Codex CLI, and Antigravity.

Because `@larksuiteoapi/lark-mcp` ships a curated **19-tool default preset**, teams often assume its context cost is lightweight. Probing the live server over local `stdio` tells a different story: even the slim **19-tool preset** consumes **14,153 tokens per turn** (averaging **745 tokens/tool**), driven by **depth-18** OpenAPI-derived `inputSchema` trees. Enabling the full `-t preset.all` OpenAPI catalog pushes past **100+ tools** and over ~75,000 tokens per turn.

---

## Audit Provenance & Key Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source** | **Local Workstation Probe** | Live local `stdio` `tools/list` probe (`mcp_probe.probe_server`) |
| **Upstream Target** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **Exposed Tools** | **19** *(default preset)* | Expands to **100+ tools** under `-t preset.all` / custom OpenAPI flags |
| **Raw Schema Cost (Turn 1)** | **14,153 tok/turn** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Average Tokens / Tool** | **745 tok/tool** | Highest schema density among IM/workspace servers in this batch |
| **Minified Schema Cost** | **6,190 tok/turn** | `-56.3%` after depth-tiered description & metadata trimming |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tok/turn** | **97.3% reduction** (`mcp_discover` + `mcp_invoke` micro-kernel) |
| **Bloat Classification** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema` alone = `12,830` tok (**90.7%** of total) |

---

## Layer 1 Anatomy: Depth-18 OpenAPI Trees & Enum Matrices

Inspecting the captured 19-tool schema reveals why `@larksuiteoapi/lark-mcp` averages 745 tokens per tool while top-level tool `description` fields only total **701 tokens**:

1. **Extreme `inputSchema` dominance (`12,830` of `14,153` tokens = 90.7%):** Almost every endpoint mirrors Feishu OpenAPI's nested `path` + `params` + `data` envelope. Across 19 tools, `inputSchema` packs **209 properties**, **31 enums (135 enum values)**, and an extra `execution` metadata key (`Metadata noise`).
2. **JSON nesting depth 18 (`bitable_v1_appTable_create`):** Reaching **2,142 raw tokens**, `bitable_v1_appTable_create` nests 43 properties and 4,152 characters of schema descriptions down to depth 18 (`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`).
3. **Enum & permission-matrix explosion:** `im_v1_chat_create` (**2,299 raw tokens**) packs 30 properties, 9 enums (19 values), and 5,630 schema description characters; `drive_v1_permissionMember_create` (**1,055 tokens**) encodes 5 enums totaling 30 values (`8` `member_type` variants, `7` `type` variants, and permission role enums).
4. **The `-t preset.all` trap:** While the 19-tool default preset costs 14,153 tokens/turn, flipping `-t preset.all` exposes 100+ OpenAPI endpoints and explodes past Cursor's 40-tool ceiling and ~75k+ tokens per turn.

### Top 5 Heaviest Tools in `@larksuiteoapi/lark-mcp` (19-Tool Preset)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2,299** | 853 | 30 properties, 9 enums (19 values), 5,630 chars of nested parameter docs |
| 2 | `bitable_v1_appTable_create` | **2,142** | 782 | **Depth 18** Bitable field/auto-serial tree (43 properties, 4,152 desc chars) |
| 3 | `im_v1_message_create` | **1,262** | 271 | Long messaging/card payload guidelines inside `inputSchema` |
| 4 | `bitable_v1_appTableRecord_search` | **1,087** | 561 | **Depth 11** filter AST with 12-operator enum and sort conditions |
| 5 | `drive_v1_permissionMember_create` | **1,055** | 494 | 5 permission/member enums (30 total enum values) |

Even after aggressive schema minification strips `14,153 → 6,190` tokens (`-56.3%`), the residual OpenAPI AST still burns over 6,000 tokens per turn. Folding behind `hardfence mcp-diet` reduces both the 19-tool preset and 100+ `-t preset.all` configurations to **387 tokens/turn (-97.3%)**.

---

## Layer 2 Risks: Nested Pagination & 500-Row Bitable Dumps

`@larksuiteoapi/lark-mcp` also creates subtle **Layer 2 (`tools/call`)** bloat traps:

1. **Hidden pagination parameters (`params.page_size` vs. top-level `limit`):** None of the 10 read/list tools expose top-level `limit` or `page` fields. Instead, pagination lives nested inside `params` or `data` (`page_size`, `page_token`), and `bitable_v1_appTableRecord_search` allows up to **500 rows per query**. Calling it without an explicit small `page_size` and `field_names` projection returns huge JSON arrays of rich-text, person, and attachment objects.
2. **Full document & chat history dumps:** `docx_v1_document_rawContent` returns an entire Feishu Doc's raw text/structure in one payload, while `im_v1_message_list` can return dense multi-user card and thread payloads that replay on every subsequent turn.

### Practical Feishu / Lark Hygiene Rules

- **Bind Bitable projections tightly:** Always specify `params.page_size` (e.g., `20`–`50`) and `data.field_names` in `bitable_v1_appTableRecord_search`, plus narrow `filter` conditions.
- **Paginate messages and Wiki searches:** Pass explicit `page_size` and `start_time`/`end_time` windows to `im_v1_message_list` instead of scanning entire group histories.
- **Cap raw document pulls:** Guard `docx_v1_document_rawContent` behind a `16KB` response truncation rail so multi-thousand-word specs do not flood active context.

---

## 6 MCP Token-Reduction Solutions Compared

Across heavy workstations (where a 5-server stack of **193 tools = 99,331 tok/turn** folds to **387 tok/turn**, `-99.6%`) and bilingual Lark/Feishu setups, six real solutions address Layer 1 and Layer 2 differently:

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra proxies | Zero local proxy setup inside Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in cap | Claude Code, Cursor, Codex, Antigravity | 70%–97% upfront schema reduction | Rust core + Python / TS / Rust CLI | Supports `stdio`, Streamable HTTP, OAuth, and `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | Bypasses 40/128-tool caps with TPA quarantine & SARIF checks |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker + DB + Web GUI | Clean visual separation between Lark Ops and Coding workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any `stdio` MCP client | 40%–80%+ (59.1% on GitHub API JSON) | Python `terse-mcp` transparent proxy | Lossless `__terse_table__` serialization for 500-row Bitable JSON |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB` Cap + Audit | Any `stdio` MCP client | **97.3%** on Lark preset (14,153 → **387** tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | `<0.2ms` BM25 folding across 19 or 100+ OpenAPI tools + `16KB` rail |

### Solution Breakdown & Honest Tradeoffs

1. **Anthropic Tool Search (`defer_loading`):** Lets Claude Code defer `bitable_*` and `drive_*` schemas until needed, cutting ~85% upfront overhead. *Tradeoff:* Bound to Claude/Anthropic API only; does not work in Cursor or Codex CLI, and leaves `docx_v1_document_rawContent` responses uncompressed.
2. **Atlassian Labs `mcp-compressor`:** Great fit if you expose `@larksuiteoapi/lark-mcp` over Streamable HTTP or need `--shrinkfit` (>20k chars) recovery for large Bitable queries. *Tradeoff:* Relies on compiled native bindings and lacks offline session billing forensics.
3. **`mcpproxy-go`:** Essential if you want a central Go daemon with **TPA quarantine** and BM25 retrieval across 100+ `-t preset.all` endpoints. *Tradeoff:* Daemon lifecycle and quarantine approvals add operational weight for solo users, and it does not deduplicate Layer 2 Bitable JSON keys.
4. **MetaMCP:** Separates `"Feishu Ops"` from `"Backend Dev"` via Web GUI namespaces. *Tradeoff:* Requires Docker/Node.js + backing database, and does **not** perform per-turn BM25 folding inside an active Lark workspace (all 14,153 preset tokens still load together).
5. **Terse:** Ideal **Layer 2** companion when `bitable_v1_appTableRecord_search` or `im_v1_message_list` returns repetitive arrays of JSON objects—compressing keys and shapes losslessly via `__terse_table__`. *Tradeoff:* Leaves all 14,153 Layer 1 tokens untouched unless paired with a Layer 1 folder.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Folds `@larksuiteoapi/lark-mcp` from **14,153 → 387 tokens/turn (-97.3%)**—and keeps the exact same **387-token** ceiling even if you turn on `-t preset.all` (100+ tools)—while enforcing a `16KB` (`16,384` B) response rail and offline `token-autopsy` diagnostics. *Honest tradeoffs:* `stdio`-only today (no Web GUI and no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and truncates `>16KB` responses with pagination hints rather than Terse-style lossless encoding.

---

## 60-Second Self-Audit & Feishu / Lark Playbook

Audit your local config offline before changing presets:

```bash
# 1. Measure actual Turn-1 schema weight across lark-mcp and co-mounted servers
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of session burn (schema cache misses vs. Bitable/Doc dumps)
uvx hardfence autopsy --days 7
```

- **If you want full `-t preset.all` (100+ tools) capability without blowing Cursor's 40-tool cap or burning ~75k+ tok/turn:** Wrap `@larksuiteoapi/lark-mcp` behind **`hardfence mcp-diet`** (or **`mcp-compressor`** / **`mcpproxy-go`**) so only **387 tokens** stay resident.
- **If you query large Bitable tables repeatedly:** Stack **Terse** underneath `mcp-diet`, and pass explicit `params.page_size` + `data.field_names`.

---

## Frequently Asked Questions (FAQ)

### 1. Why does the 19-tool Feishu / Lark preset still cost 14,153 tokens per turn?
Because 90.7% (`12,830` tokens) sits inside OpenAPI-generated `inputSchema` trees—including depth-18 nested Bitable field builders (`bitable_v1_appTable_create` at `2,142` tok), 31 enums (135 values), and `im_v1_chat_create` (`2,299` tok). Even minification leaves `6,190` tokens behind, making lazy folding far more effective.

### 2. What happens if I enable `-t preset.all` on `@larksuiteoapi/lark-mcp`?
Enabling `-t preset.all` exposes 100+ Feishu OpenAPI endpoints, blowing past Cursor's 40-tool limit and ~75,000+ tokens per turn unless placed behind a BM25 folding proxy (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) or Anthropic `defer_loading`.

### 3. Why don't top-level `limit` filters show up on Feishu read tools?
In `@larksuiteoapi/lark-mcp`, pagination parameters (`page_size`, `page_token`) are nested inside `params` or `data` objects rather than top-level arguments. Agents that miss nested pagination can accidentally pull up to 500 Bitable records in a single `bitable_v1_appTableRecord_search` call.

### 4. How does `hardfence` handle `docx_v1_document_rawContent` dumps?
`hardfence mcp-diet` enforces a deterministic `16KB` (`16,384`-byte) response truncation ceiling with pagination guidance, stopping multi-megabyte document or chat dumps from permanently bloating subsequent conversation turns.

---

## Related Benchmarks

- [Benchmarks Home](../index.md)
- [50 MCP Tools Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Comms & Workspace Benchmarks: [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
