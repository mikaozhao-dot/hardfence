# Confluence MCP Token Benchmark: 13,784 Tokens, FastMCP Metadata Noise & `mcp-compressor` vs `mcp-diet`

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/confluence.md) | [Benchmarks Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Mounting `sooperset/mcp-atlassian` with Confluence credentials registers **35 `confluence_*` tools** that consume **13,784 tokens/turn** on Turn 1—and if you enable Jira alongside Confluence in the same server, the combined footprint jumps to **98 tools (36,274 tokens/turn)**. Dissecting the live `tools/list` output exposes a striking FastMCP culprit: nearly **20% (`2,737` tokens)** of the entire Confluence payload is pure wrapper and protocol metadata (`outputSchema`, `_meta`, `annotations`, `title`) before parameters even begin.

---

## Measurement Provenance & Baseline Metrics

| Metric | Measured Value | Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** | `mcp_probe.probe_server`: `CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **Exposed Tools** | **35** | Confluence-only credential mode (`confluence_*`); combined Jira + Confluence reaches 98 tools (`36,274` tok) |
| **Raw Schema Footprint (Layer 1)** | **13,784 tokens / turn** | Averaging **394 tokens / tool** |
| **Minified Schema Footprint** | **6,345 tokens / turn** | **-54.0%** reduction by stripping metadata noise and verbose prose |
| **Folded Footprint (`mcp-diet`)** | **387 tokens / turn** | **97.2%** Layer 1 reduction (saves `13,397` tokens/turn) |
| **Primary Bloat Tags** | `Verbose prose`, `Tool sprawl` | Plus `2,737` tokens (**19.9%**) in FastMCP `outputSchema`/`_meta`/`annotations`/`title` |

---

## Layer 1 Schema Diagnosis: 19.9% FastMCP Metadata Overhead + 35-Tool Sprawl

Unlike OpenAPI-bound [Notion MCP](../tools/notion.md) (`93.8%` inside `inputSchema`), Confluence's `sooperset/mcp-atlassian` server loses **54.0% of its bulk (`13,784 → 6,345` tokens)** to schema minification alone—because nearly half of its Turn-1 weight is non-structural metadata and multi-paragraph docstrings:

1. **`2,737` tokens (19.9%) of FastMCP wrapper noise:** Across all 35 tools, FastMCP injects four non-input fields into every tool definition:
   - `outputSchema` (`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`): **`1,152` tokens** just to state that every tool returns a wrapped string!
   - `_meta.fastmcp.tags`: **`855` tokens** of internal tag arrays.
   - `annotations`: **`556` tokens** of hint booleans.
   - `title`: **`174` tokens** of duplicated display titles.
2. **`2,109` tokens of prose + 35-tool sprawl:** Top-level descriptions consume `2,109` tokens while `inputSchema` takes `7,679` tokens (max depth 4, 1 enum / 5 values). Attachment, page restriction, comment, inline comment, template, history, and label tools all load upfront even when you only want to read a single design doc.
3. **The Jira + Confluence multiplier:** Running `mcp-atlassian` with both Jira and Confluence enabled mounts `63 + 35 = 98` tools (`36,274` tokens/turn)—approaching Cursor's 40-tool ceiling by nearly 2.5×.

### Top 5 Heaviest Tools in `sooperset/mcp-atlassian` (Confluence Mode)

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | Content-format guidance, parent/space rules, plus FastMCP `outputSchema`/`_meta` wrapper |
| `confluence_update_page` | **818** | 474 | Version-increment warnings, minor-edit flags, and storage-format notes |
| `confluence_upload_attachment` | **785** | 277 | Multipart/file-path instructions and metadata overhead (`-64.7%` on minification) |
| `confluence_get_attachments` | **699** | 244 | Pagination/filter descriptions plus `outputSchema` and `_meta` wrapper bloat |
| `confluence_search` | **644** | 165 | CQL syntax examples in prose (`-74.4%` when docstrings & metadata are stripped) |

---

## Layer 2 Response Bloat Risks (`tools/call`)

Confluence enterprise wikis carry severe Layer 2 response risks once tools are invoked:

1. **XHTML Storage Format & macro inflation (`confluence_get_page`):** Confluence pages store rich layouts, Jira issue-list macros, status lozenges, wide HTML tables, and inline comment markers in verbose XHTML Storage Format. A single architecture RFC page routinely exceeds `25KB–60KB`.
2. **Recursive tree & diff dumps (`confluence_get_space_page_tree`, `confluence_get_page_history`, `confluence_get_page_diff`):** Fetching an entire space page tree or multi-revision diff floods conversation history with hundreds of page IDs, ancestor chains, and raw HTML diff chunks.

**Practical Layer 2 mitigations:**
- Pass `include_content=false` on tree or search calls while identifying target page IDs.
- Paginate `confluence_get_attachments` and `confluence_get_comments` strictly, and inspect `confluence_get_page_children` incrementally rather than dumping full space trees.
- Enforce `mcp-diet`'s `>16KB` truncation rail (or Atlassian `mcp-compressor --shrinkfit` at >20k chars) so macro-heavy XHTML pages do not silently blow up context history.

---

## 6 MCP Token-Reduction Solutions Compared

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local middleware; preserves Claude prompt cache |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70–97% upfront schema reduction | Rust core; Python / TS / Rust packages + CLI | Native Streamable HTTP/OAuth support + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local proxy daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & SARIF scanning |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Docker / Node.js gateway + backing DB + Web GUI | Isolates Atlassian wiki servers from coding workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40–80%+ on verbose JSON outputs | Python `terse-mcp` transparent stdio proxy | Lossless structural compression on search/attachment JSON lists |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **97.2%** on Confluence (`13,784 → 387` tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep `<0.2ms` BM25 folding + `16KB` cap + `token-autopsy` |

### `mcp-compressor` vs `hardfence mcp-diet` for Confluence

Atlassian Labs actually built `mcp-compressor` specifically for sprawling enterprise catalogs like Confluence and Jira—making this comparison especially clear-cut:

- **Pick Atlassian `mcp-compressor`** if you connect to **Atlassian Cloud / Rovo via remote Streamable HTTP, SSE, or OAuth**, or want Rust-backed multi-level description compression plus `--shrinkfit` recoverable truncation (>20,000 chars) across both local and remote endpoints.
- **Pick `hardfence` (`mcp-diet` + `token-autopsy`)** if you run `sooperset/mcp-atlassian` locally over `stdio`, want zero external binaries/dependencies (pure Python 3.11+ stdlib), need **97.2%** folding (`13,784 → 387` tok/turn) alongside your other local MCPs, and want offline `token-autopsy` forensics to spot prompt-cache collapses. **Honest tradeoffs:** `mcp-diet` is `stdio`-only today (no Web GUI, no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and enforces a hard `>16KB` truncation rail rather than Terse-style lossless encoding.
- **Other 4 options:** **Anthropic Tool Search (`defer_loading`)** suits Claude-only users; **`mcpproxy-go`** adds TPA quarantine for mixed third-party catalogs; **MetaMCP** keeps Confluence out of pure coding profiles via Web GUI workspaces; **Terse** pairs downstream if you query large structured CQL result arrays (note it shrinks JSON structures more effectively than raw XHTML body blobs, and leaves all `13,784` Layer 1 tokens intact on its own).

---

## 60-Second CLI Self-Audit & Playbook

Measure your local `mcp-atlassian` schema weight (Confluence-only or combined Jira + Confluence) offline:

```bash
uvx hardfence mcp-audit
```

Check historical session transcripts for Turn-1 schema bloat versus `confluence_get_page` XHTML replay spikes:

```bash
uvx hardfence autopsy --days 7
```

1. **Layer 1 action:** Fold `mcp-atlassian` via `mcp-diet` (`387` tok/turn), `mcp-compressor` (for Streamable HTTP/OAuth), or Claude `defer_loading`.
2. **Layer 2 action:** Use `include_content=false` on searches/trees and keep response caps (`16KB` or `--shrinkfit`) enabled when opening macro-heavy pages.

---

## Frequently Asked Questions (FAQ)

### 1. Why does minifying Confluence MCP cut 54.0% (13,784 → 6,345) before folding even runs?
`sooperset/mcp-atlassian` is built with FastMCP, which attaches `outputSchema` (`1,152` tokens), `_meta.fastmcp.tags` (`855` tokens), `annotations` (`556` tokens), and `title` (`174` tokens) to all 35 tools—totaling **2,737 tokens (19.9%)** of pure wrapper noise—plus `2,109` tokens of instructional prose. Folding via `mcp-diet` goes even further, cutting **97.2%** down to **387 tokens/turn**.

### 2. What happens if I enable both Confluence and Jira in `mcp-atlassian`?
Tool count jumps from 35 (`13,784` tokens) to **98 tools (`36,274` tokens/turn)**, breaching Cursor's 40-tool ceiling unless routed through a BM25 folding proxy like `mcp-diet`, `mcp-compressor`, or `mcpproxy-go`.

### 3. Should I use Atlassian `mcp-compressor` or `hardfence mcp-diet` for Confluence?
Use **`mcp-compressor`** if you connect to remote Atlassian Streamable HTTP/OAuth servers or need recoverable `--shrinkfit` (>20k chars). Use **`hardfence mcp-diet`** if you run `uvx mcp-atlassian` locally over `stdio`, prefer zero external dependencies on Python 3.11+, and want unified `token-autopsy` session diagnostics.

### 4. Why do single `confluence_get_page` calls consume so many tokens even after folding schemas?
Confluence returns raw XHTML Storage Format containing layout tags, embedded Jira/status macros, and large HTML tables. Always narrow CQL searches first (`include_content=false`) and keep `16KB` truncation enabled to block giant macro dumps.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Database, Knowledge & Office/SaaS MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Peer Knowledge & Workspace Benchmarks:** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **Directory:** [Benchmarks Index](../index.md)
