# Gmail MCP (`taylorwilsdon/google_workspace_mcp`) Token Benchmark: 14,167 Tokens/Turn Audit & Pydantic `anyOf` Analysis

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/gmail.md) | [Benchmarks Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Integrating Gmail into an AI workflow via `taylorwilsdon/google_workspace_mcp` (`gmail/*.py`) gives Claude Code, Cursor, Codex CLI, or Antigravity direct access to inbox search, message/thread retrieval, batch thread inspection, draft creation, email sending, attachments, labels, and filters.

Even when isolated to just its **14 Gmail tools** (without mounting Calendar, Docs, or Drive from the same suite), the Gmail module burns **14,167 tokens per turn**—an average of **1,012 tokens per tool**. Remarkably, **52.9% of that entire budget** comes from just two compose tools packed with multi-page docstring manuals and Pydantic nullable `anyOf` boilerplate.

---

## Audit Provenance & Key Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source** | **Public Repo Schema Extraction** | Extracted directly from repository Python FastMCP definitions |
| **Upstream Target** | `taylorwilsdon/google_workspace_mcp` | Commit `519111dd6ab9e25c210827065185b0485f84ca4d` (`gmail/*.py`) |
| **Exposed Tools** | **14** | Gmail subset of `google_workspace_mcp` (search, read, batch, compose, labels, filters) |
| **Raw Schema Cost (Turn 1)** | **14,167 tok/turn** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Average Tokens / Tool** | **1,012 tok/tool** | Highest per-tool average among the 5 Comms & CRM tools audited here |
| **Minified Schema Cost** | **3,890 tok/turn** | `-72.5%` immediately from stripping massive docstrings and `anyOf` noise |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tok/turn** | **97.3% reduction** (`mcp_discover` + `mcp_invoke` micro-kernel) |
| **Bloat Classification** | `Verbose prose`, `Deep schemas` | Top descriptions = `8,401` tok (`59.3%`); `50` `anyOf` blocks (`44` nullable `T \| None`) |

---

## Layer 1 Anatomy: 7,500-Token Compose Docstrings & 44 Nullable `anyOf` Unions

Inspecting the extracted `gmail/*.py` JSON Schemas uncovers two compounding Layer 1 mechanisms that push a 14-tool server past 14k tokens:

1. **Two-tool docstring concentration (`59.3%` top-level `description` share):** Top-level `description` strings consume **8,401 of 14,167 tokens (59.3%)**, while `inputSchema` takes **5,247 tokens** across 112 properties and 13 enums (37 values). Just two tools—`draft_gmail_message` (**3,899 raw tokens**, **7,667-character** description) and `send_gmail_message` (**3,601 raw tokens**, **7,442-character** description)—account for **7,500 tokens (52.9% of the entire server)** by embedding full HTML formatting rules, signature handling, thread-reply headers, and usage examples straight into their docstrings.
2. **Pydantic `T | None` `anyOf` schema inflation:** Across the 14 tools, FastMCP/Pydantic emits **50 `anyOf` union blocks**, of which **44 are simple `Optional[T]` (`T | None`) nullable wrappers** (`anyOf: [..., {"type": "null"}]`). `draft_gmail_message` alone contains **17 `anyOf` blocks** and `send_gmail_message` contains **13**, pushing schema nesting to **depth 5–7**.

### Top 5 Heaviest Tools in `taylorwilsdon/google_workspace_mcp` (`gmail/`)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3,899** | 1,004 | 7,667-char docstring manual + 17 Pydantic `anyOf` nullable blocks |
| 2 | `send_gmail_message` | **3,601** | 796 | 7,442-char docstring manual + 13 Pydantic `anyOf` nullable blocks |
| 3 | `get_gmail_message_content` | **1,395** | 347 | Verbose HTML vs. plain-text body extraction guide & format parameters |
| 4 | `get_gmail_thread_content` | **721** | 211 | Thread payload formatting options and parameter docstrings |
| 5 | `manage_gmail_label` | **668** | 259 | Label action enums (`create`/`update`/`delete`), visibility enums, and docs |

Because prose dominates `gmail/`, schema minification alone drops the server from **14,167 → 3,890 tokens (`-72.5%`)**, and lazy folding behind `hardfence mcp-diet` compresses it all the way to **387 tokens/turn (`-97.3%`)**.

---

## Layer 2 Risks: HTML Reply-Chain Cascades & Unbounded Batch Endpoints

Once the agent starts reading your inbox, **Layer 2 (`tools/call`)** quickly overshadows the 14k Layer 1 schema cost:

1. **Batch and thread HTML cascades (`get_gmail_messages_content_batch`, `get_gmail_threads_content_batch`, `get_gmail_thread_content`):** Fetching threads or batch message sets with `body_format="html"` or `"raw"` returns full MIME headers, newsletter inline `<style>` blocks, marketing tracking markup, and nested quoted reply chains repeated across every message in the thread.
2. **Missing schema bounds on attachments & metadata lists (`get_gmail_attachment_content`, `list_gmail_labels`, `list_gmail_filters`):** None of those three tools define `page_size` or `format` limits in their `inputSchema`, and `get_gmail_attachment_content` can drop oversized decoded or base64 attachment payloads straight into session history.

### Practical Gmail Hygiene Rules

- **Default to text & metadata first:** Call `get_gmail_message_content` with `format="metadata"` or `body_format="text"` before ever requesting HTML or raw MIME.
- **Avoid blind `*_batch` sweeps:** Paginate `search_gmail_messages` with small `page_size` values and inspect single messages selectively instead of dumping 20-message threads in one batch call.
- **Guard attachment reads:** Never fetch large attachments unconditionally; keep a `16KB` response truncation ceiling enabled.

---

## 6 MCP Token-Reduction Solutions Compared

On a full workstation stack (where 5 resident servers totaling **193 tools = 99,331 tok/turn** fold to **387 tok/turn**, `-99.6%`) or an email + CRM automation setup, six real solutions handle Gmail's schema and payload overhead differently:

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra proxies | Zero local proxy processes inside Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in cap | Claude Code, Cursor, Codex, Antigravity | 70%–97% upfront schema reduction | Rust core + Python / TS / Rust CLI | Supports `stdio`, Streamable HTTP, OAuth, and `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go daemon + Web UI | BM25 lazy discovery + Tool Poisoning Attack (TPA) quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker + DB + Web GUI | Visual workspace isolation (e.g., Email Ops vs. Dev) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any `stdio` MCP client | 40%–80%+ (59.1% on GitHub API JSON) | Python `terse-mcp` transparent proxy | Lossless `__terse_dict__`/`__terse_table__` serialization for repetitive message lists |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB` Cap + Audit | Any `stdio` MCP client | **97.3%** on Gmail (14,167 → **387** tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | `<0.2ms` BM25 folding, `16KB` attachment/thread cap, and offline session forensics |

### Solution Breakdown & Honest Tradeoffs

1. **Anthropic Tool Search (`defer_loading`):** Defers `draft_gmail_message` and `send_gmail_message` inside Claude Code (~85% upfront savings). *Tradeoff:* Locked to Anthropic API / Claude Code; does not protect Cursor or Codex CLI, and does not cap HTML email thread dumps.
2. **Atlassian Labs `mcp-compressor`:** Strips verbose docstrings across compression levels and offers `--shrinkfit` (>20,000 chars) recovery for oversized `get_gmail_thread_content` payloads. *Tradeoff:* Requires compiled Rust/PyO3/napi-rs packages and provides no historical session billing autopsy.
3. **`mcpproxy-go`:** Useful when connecting Gmail alongside untrusted third-party servers because its **TPA quarantine** flags mutated tool descriptions and enforces approval gates. *Tradeoff:* Heavier Go daemon management and no Layer 2 lossless JSON compression.
4. **MetaMCP:** Lets you isolate `"Inbox & CRM"` from `"Code"` via Web GUI namespaces. *Tradeoff:* Requires Docker/Node.js + database and still loads all 14,167 Gmail tokens upfront whenever the `"Inbox & CRM"` workspace is active.
5. **Terse:** Compresses repetitive structured fields across batch Gmail responses and label lists without dropping data. *Tradeoff:* Leaves the 7,500-token compose docstrings loaded on Turn 1 unless paired with a Layer 1 folder.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Collapses Gmail's 14 tools from **14,167 → 387 tokens/turn (-97.3%)**, blocks runaway HTML threads or `get_gmail_attachment_content` payloads at `16KB` (`16,384` bytes), and lets you inspect historical cache-miss spikes offline via `token-autopsy`. *Honest tradeoffs:* `stdio`-only today (no Web GUI and no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and performs hard `>16KB` truncation rather than Terse-style lossless encoding.

---

## 60-Second Self-Audit & Gmail Mitigation Playbook

```bash
# 1. Measure Gmail + co-mounted MCP schema cost offline
uvx hardfence mcp-audit

# 2. Check whether HTML thread payloads or prefix cache misses dominate your last 7 days
uvx hardfence autopsy --days 7
```

- **Keep compose tax off Turn 1:** Fold `taylorwilsdon/google_workspace_mcp` behind **`hardfence mcp-diet`** (or **`mcp-compressor`** / **`defer_loading`**) so `draft_gmail_message` (`3,899` tok) and `send_gmail_message` (`3,601` tok) are fetched only when actually drafting or sending mail.
- **Stop Layer 2 thread bloat:** Force `body_format="text"`, avoid `*_batch` calls on long newsletter threads, and enforce the `16KB` response rail.

---

## Frequently Asked Questions (FAQ)

### 1. Why do just two Gmail tools consume 52.9% of the server's tokens?
`draft_gmail_message` (`3,899` tok) and `send_gmail_message` (`3,601` tok) embed 7,400–7,600+ character instruction manuals in their docstrings plus 30 combined Pydantic `anyOf: [..., {"type": "null"}]` nullable wrappers. Together they account for `7,500` of the server's `14,167` raw tokens.

### 2. Why does minification cut Gmail by 72.5% while barely denting some OpenAPI servers?
Because `59.3%` (`8,401` tok) of Gmail MCP is top-level prose and `44` of its `50` `anyOf` unions are redundant `T | None` nullable wrappers—both of which `hardfence` schema minification strips cleanly (`14,167 → 3,890` tok). Lazy folding (`mcp-diet`) takes it the rest of the way to `387` tokens/turn (`-97.3%`).

### 3. Does this 14,167-token figure include Google Drive, Docs, and Calendar from `google_workspace_mcp`?
No—`14,167` tokens covers only the **14 Gmail tools** (`gmail/*.py`) in `taylorwilsdon/google_workspace_mcp`. Enabling the full multi-service Google Workspace suite multiplies upfront schema cost further, making lazy folding even more critical.

### 4. How can I stop `get_gmail_thread_content` from blowing up my context window?
Pass `body_format="text"` instead of `"html"` or `"raw"`, inspect single messages via `get_gmail_message_content(format="metadata")` first, and run behind `mcp-diet`'s `16KB` truncation guard (or Atlassian `--shrinkfit`).

---

## Related Benchmarks

- [Benchmarks Home](../index.md)
- [50 MCP Tools Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Comms & Workspace Benchmarks: [Slack MCP](./slack.md) | [Feishu / Lark MCP](./feishu-lark.md) | [Google Drive MCP](./google-drive.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md)
