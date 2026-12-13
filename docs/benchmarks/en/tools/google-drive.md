# Google Drive MCP Token Benchmark: 42,764 Tokens, 131-Tool Bundle Sprawl & Duplicate Alias Schemas

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/google-drive.md) | [Benchmarks Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

Installing `piotr-agier/google-drive-mcp` (`@piotr-agier/google-drive-mcp@2.14.1`) expecting a lightweight file browser delivers an immediate shock: it registers **131 tools** consuming **42,764 tokens/turn** on Turn 1. Extracting and analyzing its complete `createMcpServer()` schema uncovers **three compounding anti-patterns**—a 5-surface Google Workspace bundle disguised as Drive, literal duplicate alias schemas, and a tool count that silently breaks both Cursor's 40-tool ceiling and OpenAI's 128-function limit.

---

## Measurement Provenance & Baseline Metrics

| Metric | Extracted Value | Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Public Repo Schema Extraction** | `piotr-agier/google-drive-mcp` (commit `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`, npm `@piotr-agier/google-drive-mcp@2.14.1`, `createMcpServer()` via `InMemoryTransport`) |
| **Exposed Tools** | **131** | Exceeds Cursor's 40-tool cap (3.3×) and OpenAI's 128-function hard limit |
| **Raw Schema Footprint (Layer 1)** | **42,764 tokens / turn** | Averaging **326 tokens / tool** (`34,754` in `inputSchema`, `5,597` in `description`) |
| **Minified Schema Footprint** | **29,624 tokens / turn** | Minification saves `-30.7%` but still leaves ~30k tokens upfront |
| **Folded Footprint (`mcp-diet`)** | **387 tokens / turn** | **99.1%** Layer 1 reduction (saves `42,377` tokens/turn) |
| **Primary Bloat Tags** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Max nesting depth `9`; `75` enums (`294` enum values) |

---

## Layer 1 Schema Diagnosis: 3 Compounding Anti-Patterns

Inspecting all 131 extracted tool definitions in `piotr-agier/google-drive-mcp` explains why `google-drive` is one of the heaviest single servers in the entire office/SaaS category:

1. **Five Workspace products bundled into one server (131 tools):** Under the `google-drive` server name, the package mounts **Google Drive (30 tools)**, **Google Docs (36 tools)**, **Google Sheets (34 tools)**, **Google Slides (25 tools)**, and **Google Calendar (6 tools)**. Asking an agent to find a PDF in Drive simultaneously injects 34 spreadsheet formatting schemas and 25 slide-deck layout schemas into Turn 1.
2. **Literal duplicate alias schemas (`~3,656` tokens for one operation):** Several convenience aliases re-register the exact same giant schema instead of sharing or hiding deprecated names:
   - `formatGoogleDocParagraph` (**1,793** tokens) is explicitly documented as `"Alias for applyParagraphStyle"` (**1,863** tokens)—both duplicate the exact same 28-property, 8-enum (`34` values) paragraph-styling `inputSchema`!
   - `formatGoogleDocText` (**648** tokens) duplicates `applyTextStyle`, and `addSheet` (**160** tokens) explicitly aliases `addSpreadsheetSheet`.
3. **Silent client-cap overflow (40-tool & 128-function limits):** At **131 tools**, connecting `piotr-agier/google-drive-mcp` natively breaches OpenAI's 128-function API cap even before adding a second server, and leaves Cursor's 40-tool recommendation over 3× behind.

### Top 5 Heaviest Tools in `piotr-agier/google-drive-mcp`

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1,863** | 1,412 | 28-property Docs paragraph alignment, borders, shading, and 8 enums (34 values) |
| `formatGoogleDocParagraph` | **1,793** | 1,412 | Exact duplicate alias of `applyParagraphStyle` carrying identical `inputSchema` |
| `styleDocTable` | **1,433** | 1,061 | Nested Google Docs cell-padding, border RGB color, and table range structs |
| `updateGoogleSheetIfUnchanged` | **1,083** | 414 | Conditional range-check instructions plus A1 cell grid update matrices |
| `getGoogleSheetCells` | **756** | 407 | Multi-range A1 notation specs, value-render modes, and grid metadata toggles |

---

## Layer 2 Response Bloat Risks (`tools/call`)

Once an agent begins reading Workspace documents or spreadsheets, Layer 2 payloads escalate rapidly:

- **Per-cell spreadsheet explosions (`getGoogleSheetCells`):** Returning formatted cell grids includes A1 coordinates, formulas, `formattedValue`, and cell styling structs for every cell in wide ranges—quickly crossing `20KB–80KB` on operational sheets.
- **Full document & presentation JSON trees (`getGoogleDocContent`, `getGoogleSlidesContent`):** Pulling unpaginated Docs or Slides payloads dumps structural element trees, inline style runs, and speaker notes into the transcript.
- **Unbounded Drive traversals (`listFolder`, `search`):** Broad queries without tight `pageSize` / `query` filters return hundreds of file metadata records with owner/permission arrays.

**Practical Layer 2 mitigations:**
- Use paginated document readers (`readGoogleDocPaginated` / `getGoogleDocContentPaginated`) and tight A1 ranges (`Sheet1!A1:F50`) on Sheets.
- Pass narrow `q` queries and small `pageSize` bounds on `listFolder` and `search`.
- Keep `mcp-diet`'s `>16KB` truncation rail active (or stack **Terse** when processing repetitive Sheets row arrays).

---

## 6 MCP Token-Reduction Solutions Compared

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Native Anthropic lazy loading across huge catalogs |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70–97% upfront schema reduction | Rust core; Python / TS / Rust packages + CLI | Multi-client compression + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local proxy daemon + Web UI | Bypasses 40/128 tool caps + TPA quarantine |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on per-tool toggles/split | Docker / Node.js gateway + backing DB + Web GUI | Per-tool toggles can disable unused Docs/Slides tools manually |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40–80%+ on verbose JSON outputs | Python `terse-mcp` transparent stdio proxy | Lossless `__terse_table__` compression on `getGoogleSheetCells` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **99.1%** on Google Drive (`42,764 → 387` tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | Collapses 131 tools to 2 meta-tools (`387` tok) + `16KB` cap + audit |

### Tradeoffs When Deploying with Google Drive MCP

- **Anthropic Tool Search (`defer_loading`):** Cuts upfront clutter inside Claude Code, though it leaves Cursor and OpenAI-compatible 128-tool clients unprotected.
- **Atlassian `mcp-compressor`:** Great cross-client drop-in proxy; collapses the 131-tool surface behind `get_tool_schema` + `invoke_tool` and adds `--shrinkfit` (>20k chars) for big Sheets reads.
- **`mcpproxy-go`:** Explicitly solves both the Cursor 40-tool and OpenAI 128-function hard limits via BM25 retrieval while quarantining untrusted third-party tool descriptions.
- **MetaMCP:** Its per-tool toggle UI is uniquely handy if you want to permanently switch off all 25 Slides and 6 Calendar tools at the gateway—though for the remaining 100 Drive/Docs/Sheets tools, you still want lazy BM25 folding.
- **Terse:** Valuable downstream when `getGoogleSheetCells` or `listFolder` returns repetitive tabular JSON arrays, but useless alone against the `42,764`-token Turn-1 cap breach.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Collapses all 131 tools into `mcp_discover` + `mcp_invoke` (**387 tokens/turn, -99.1%**), fixing both token bloat and the 40/128-tool client cap in one zero-dependency `stdio` wrapper. **Honest tradeoffs:** `stdio`-only today (no Web GUI, no remote Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and enforces a hard `>16KB` response cap with pagination hints rather than Terse-style lossless encoding.

---

## 60-Second CLI Self-Audit & Playbook

Measure whether your Google Drive server is already blowing past 40k tokens or breaking client tool limits:

```bash
uvx hardfence mcp-audit
```

Check historical sessions to separate Turn-1 `42,764`-token cache misses from oversized `getGoogleSheetCells` / `getGoogleDocContent` payloads:

```bash
uvx hardfence autopsy --days 7
```

1. **Mandatory Layer 1 fix:** Fold `piotr-agier/google-drive-mcp` behind `mcp-diet` (`387` tok/turn), `mcp-compressor`, `mcpproxy-go`, or Claude `defer_loading`.
2. **Layer 2 hygiene:** Always paginate Docs reads and constrain Sheets A1 ranges; stack **Terse** if pulling wide lossless spreadsheet grids.

---

## Frequently Asked Questions (FAQ)

### 1. Why does Google Drive MCP register 131 tools and 42,764 tokens?
`piotr-agier/google-drive-mcp` is actually a 5-product Workspace suite: it bundles Drive (30), Docs (36), Sheets (34), Slides (25), and Calendar (6) into a single server, and even duplicates giant schemas under alias names like `formatGoogleDocParagraph` (`1,793` tok) vs `applyParagraphStyle` (`1,863` tok).

### 2. Why does `piotr-agier/google-drive-mcp` fail or drop tools in OpenAI and Cursor?
With **131 tools**, it silently exceeds OpenAI's 128-function hard API limit and overwhelms Cursor's 40-tool ceiling. Folding it behind a 2-tool proxy like `hardfence mcp-diet` (`387` tok/turn) or `mcpproxy-go` makes all 131 capabilities discoverable via BM25 while exposing only 2–5 tools to the model.

### 3. Does schema minification fix Google Drive MCP?
Minification trims **-30.7%** (`42,764 → 29,624` tokens), but **all 131 tools still remain registered**, leaving ~30k tokens upfront and still breaking the 128-function cap. Lazy Layer 1 folding (**-99.1%** to `387` tokens) is required.

### 4. How does Google Drive MCP compare to Gmail MCP?
Notice how `piotr-agier/google-drive-mcp` explodes via 131-tool multi-surface sprawl (`42,764` tokens, avg `326`/tool), whereas [Gmail MCP](../tools/gmail.md) (`14` tools = `14,167` tokens, avg `1,012`/tool) explodes from 7,500-character docstrings and Pydantic `anyOf` unions. Both achieve >97%–99% savings when folded behind `mcp-diet`.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Database, Knowledge & Office/SaaS MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Peer Workspace & Docs Benchmarks:** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **Directory:** [Benchmarks Index](../index.md)
