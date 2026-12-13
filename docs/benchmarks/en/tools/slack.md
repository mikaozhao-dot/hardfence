# Slack MCP (`korotovsky/slack-mcp-server`) Token Benchmark: 5,744 Tokens/Turn Schema Audit & 6 Optimization Tools Compared

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/slack.md) | [Benchmarks Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Wiring a coding or operations agent directly into Slack via `korotovsky/slack-mcp-server` turns chat history into queryable engineering context: triaging incident threads, checking unread mentions across channels, resolving user IDs, and posting status updates without leaving Claude Code, Cursor, Codex CLI, or Antigravity.

At **5,744 raw tokens per turn** across **22 tools**, Slack MCP looks modest next to 40k-token IDE or smart-home servers. Yet when paired with Jira, GitHub, Chrome DevTools, or CRM connectors, those 5,744 upfront schema tokens still compound on every cold start and cache miss—and its **Layer 2 (`tools/call`)** message-search and attachment payloads can balloon a context window within three calls.

---

## Audit Provenance & Key Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source** | **Public Repo Schema Extraction** | Extracted from source definitions without live Slack workspace tokens |
| **Upstream Target** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524` (`pkg/server/server.go`) |
| **Exposed Tools** | **22** | Channels, conversations, reactions, usergroups, saved items, attachments |
| **Raw Schema Cost (Turn 1)** | **5,744 tok/turn** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Average Tokens / Tool** | **261 tok/tool** | Driven by parameter-level prose rather than deep JSON nesting |
| **Minified Schema Cost** | **3,693 tok/turn** | `-35.7%` via depth-tiered description trimming |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tok/turn** | **93.3% reduction** (`mcp_discover` + `mcp_invoke` micro-kernel) |
| **Bloat Classification** | `Verbose prose` | `inputSchema` consumes `4,224` tok (`73.5%` of total) |

---

## Layer 1 Anatomy: Why `korotovsky/slack-mcp-server` Costs 5,744 Tokens

Unlike enterprise OpenAPI-generated MCP servers that explode through 15-level JSON nesting or dozens of enum lists, `korotovsky/slack-mcp-server` has **zero enums**, **zero `anyOf` unions**, **zero MCP `annotations`**, and a maximum `inputSchema` depth of just **3** across **78 total properties** (with 24 `default` values).

Instead, Slack MCP's Layer 1 cost comes almost entirely from **parameter-level instructional prose inside `inputSchema`**:

- Top-level tool `description` fields total **1,110 tokens** (~50 tokens per tool), which is reasonably concise.
- Parameter descriptions inside `inputSchema` push the schema block to **4,224 tokens (73.5% of the entire server)**.
- A single tool, `conversations_search_messages`, embeds **1,920 characters of schema description text** across 12 filter parameters (`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor`, and `limit`), instructing the model on channel prefixes (`#general`), DM resolution, and `YYYY-MM-DD` date syntax inline.

### Top 5 Heaviest Tools in `korotovsky/slack-mcp-server`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 search/filter properties with 1,920 chars of syntax examples |
| 2 | `conversations_unreads` | **414** | 257 | Multi-channel aggregation filters (`include_messages`, `max_channels`, `max_messages_per_channel`) |
| 3 | `conversations_add_message` | **402** | 234 | Channel/thread targeting, `payload`, and `content_type` markdown/text rules |
| 4 | `conversations_replies` | **390** | 246 | Thread timestamp `thread_ts`, `cursor`, and range pagination semantics |
| 5 | `channels_list` | **371** | 198 | `channel_types` comma-delimited string format and sorting/cursor rules |

Notice how schema minification alone trims `5,744 → 3,693` tokens (`-35.7%`) by compacting parameter descriptions, whereas lazy folding behind `hardfence mcp-diet` drops the persistent Turn-1 footprint to **387 tokens (`-93.3%`)**.

---

## Layer 2 Risks: Where Slack Actually Burns Context Mid-Session

Even though 5,744 tokens is manageable in isolation, Slack conversations generate severe **Layer 2 (`tools/call`) response bloat** because chat logs are verbose, repetitive, and often unguarded:

1. **Multi-channel unread sweeps (`conversations_unreads`):** When `include_messages` is enabled with generous `max_channels` and `max_messages_per_channel` values on an active company workspace, a single call returns nested arrays of message objects with repeated `user_id`, `username`, `channel`, `ts`, `thread_ts`, and Block Kit metadata.
2. **Thread and history dumps (`conversations_search_messages`, `conversations_history`, `conversations_replies`):** Incident channels and CI alert bots emit long JSON attachments, stack traces, and multi-paragraph replies. Every `tools/call` output stays in the transcript and replays on every subsequent turn until compaction.
3. **Unbounded attachment fetches (`attachment_get_data`):** Inspection of the extracted schema shows `attachment_get_data` exposes **no pagination or byte/size limit parameters** in its `inputSchema`—meaning a large uploaded log file or CSV snippet retrieved via attachment ID can dump tens of kilobytes directly into model context.

### Practical Slack Hygiene Rules

- **Scope searches tightly:** Always combine `filter_in_channel`, `filter_date_after`, and a small `limit` (e.g., `10`–`20`) on `conversations_search_messages` and `conversations_history`, paginating with `cursor` only when needed.
- **Cap `conversations_unreads`:** Keep `include_messages=false` for initial triage, or pass strict `max_channels` and `max_messages_per_channel` bounds.
- **Protect attachment reads:** Avoid blind `attachment_get_data` calls without knowing file size, and enforce a `16KB` response ceiling via a proxy rail or Layer 2 serializer.

---

## 6 MCP Token-Reduction Solutions Compared

Whether Slack MCP is mounted alongside heavy engineering servers (on a 5-server workstation baseline of **193 tools = 99,331 tok/turn**, folding cuts upfront schemas to **387 tok/turn**, a **99.6%** reduction) or paired with CRM/workspace bridges, six real tools solve different layers of the problem:

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in server-side (`defer_loading: true`), 0 proxies | Zero extra local processes and native prompt-cache prefix stability |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in cap | Claude Code, Cursor, Codex, Antigravity | 70%–97% upfront schema reduction | Rust core + Python / TS / Rust CLI | Supports `stdio`, Streamable HTTP, SSE, OAuth, and `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & SARIF security scanning |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker + DB + Web GUI | Visual workspace separation (e.g., Comms vs. Production DB) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any `stdio` MCP client | 40%–80%+ (59.1% on GitHub API JSON) | Python `terse-mcp` transparent proxy | Lossless `__terse_dict__`/`__terse_table__` compression for message arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB` Cap + Audit | Any `stdio` MCP client | **93.3%** on Slack (5,744 → **387** tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | `<0.2ms` BM25 folding, `16KB` response rail, and offline session forensics |

### Solution Breakdown & Honest Tradeoffs

1. **Anthropic Tool Search (`defer_loading`):** Marks non-core MCP tools with `defer_loading: true` so Claude loads Slack search or usergroup schemas on demand. *Tradeoff:* Locked to Anthropic API and Claude Code; does not transfer to Cursor, Codex CLI, or Antigravity, and does not compress Layer 2 Slack message arrays.
2. **Atlassian Labs `mcp-compressor`:** Wraps `korotovsky/slack-mcp-server` behind `get_tool_schema` + `invoke_tool` with tunable compression and optional `--shrinkfit` recovery when `conversations_search_messages` exceeds 20,000 characters. *Tradeoff:* Compiled native Rust/PyO3/napi-rs dependency and no offline session billing forensics.
3. **`mcpproxy-go`:** Runs a Go daemon with BM25 discovery plus **TPA quarantine**—useful if you pair Slack with untrusted community MCP servers where message or docstring injection is a concern. *Tradeoff:* Heavier daemon lifecycle for solo developers and no lossless Layer 2 JSON compaction.
4. **MetaMCP:** Lets teams isolate `"Comms & Support"` (Slack, Gmail, HubSpot) from `"Code & Infra"` via Web GUI namespaces. *Tradeoff:* Requires Docker/Node.js + database containers and performs **no** automatic per-turn BM25 folding inside an active workspace.
5. **Terse:** Targets Slack's **Layer 2** pain directly—deduplicating repeated `channel`, `user`, `ts`, and `text` keys across `conversations_search_messages` and `conversations_replies` JSON payloads via `__terse_table__` without losing a single character. *Tradeoff:* Leaves all 5,744 Layer 1 schema tokens intact unless stacked behind a Layer 1 folder.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Compresses Slack's 22 tools from **5,744 → 387 tokens/turn (-93.3%)** using pure Python stdlib BM25 (`<0.2ms`), caps runaway `attachment_get_data` or unread dumps at `16KB` (`16,384` bytes) with pagination hints, and diagnoses historical cache collapses via `token-autopsy`. *Honest tradeoffs:* `stdio`-only today (no Web GUI and no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and enforces a hard `>16KB` truncation ceiling rather than Terse-style lossless structural serialization.

---

## 60-Second Self-Audit & Slack Mitigation Playbook

Measure your actual MCP footprint before adding middleware:

```bash
# 1. Inspect upfront tools/list schema weight across all local stdio servers (offline)
uvx hardfence mcp-audit

# 2. Check the last 7 days of agent transcripts for cache collapses vs. giant tool responses
uvx hardfence autopsy --days 7
```

- **If Slack is your only MCP server** (`5,744` tok/turn) and your primary burn is repeated multi-channel thread dumps, start with **Terse** plus strict `limit`/`filter_date_after` parameters.
- **If Slack sits alongside Notion, HubSpot, Salesforce, or Chrome DevTools**, fold the entire stack behind **`hardfence mcp-diet`** (or **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**), and keep `16KB` truncation active so a single `attachment_get_data` call never blows up your session.

---

## Frequently Asked Questions (FAQ)

### 1. Is 5,744 tokens worth folding for Slack MCP alone?
If Slack is the only server mounted in a short 5-turn chat, 5,744 tokens is modest. In multi-server stacks—for example alongside [Feishu / Lark](./feishu-lark.md) (`14,153` tok), [Gmail](./gmail.md) (`14,167` tok), or [HubSpot](./hubspot.md) (`11,753` tok)—folding Slack into the shared `387`-token `mcp-diet` micro-kernel removes 5,357 tokens of permanent prefix overhead per turn with `<0.2ms` BM25 lookup latency.

### 2. Why did `conversations_search_messages` hit 821 tokens without any enums?
Because `korotovsky/slack-mcp-server` embeds 1,920 characters of inline syntax examples inside its 12 filter properties (`filter_in_channel`, `filter_date_during`, `filter_users_with`, etc.). Depth-tiered minification trims it from `821` to `464` tokens, while lazy folding hides it until the agent actually queries Slack.

### 3. Why does `attachment_get_data` pose a context-explosion risk?
The extracted schema for `attachment_get_data` contains no `limit`, `offset`, or `max_bytes` parameter. Calling it on a large uploaded debug log or export dumps the raw payload directly into the message transcript, where it is replayed on every future turn.

### 4. Can I combine `hardfence mcp-diet` with `Terse` for Slack?
Yes. Wrapping `korotovsky/slack-mcp-server` with `Terse` underneath `mcp-diet` (or `mcp-compressor`) cuts Layer 1 schemas to `387` tokens/turn while losslessly compressing repetitive `conversations_history` and `conversations_replies` JSON arrays under `16KB`.

---

## Related Benchmarks

- [Benchmarks Home](../index.md)
- [50 MCP Tools Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Comms & CRM Benchmarks: [Feishu / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
