# GBrain MCP Token Benchmark: 3,471 Raw Tokens, `parameters` Schema Mechanics & the 5-Server Baseline

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/gbrain.md) | [Benchmarks Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

GBrain MCP serves as the persistent project-knowledge and episodic memory layer in a multi-server AI workstation. Compared to giant SaaS OpenAPI adapters, its surface looks modest on paper: just **9 tools** totaling **3,471 tokens/turn**. Yet in real production stacks, GBrain rarely runs alone—it sits alongside video editors, browser inspectors, and timeline helpers, forming part of a **193-tool, 99,331 tokens/turn** resident workstation baseline that `hardfence mcp-diet` folds down to **387 tokens/turn (-99.6%)**.

---

## Measurement Provenance & Baseline Metrics

| Metric | Measured Value | Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** | Antigravity workstation MCP cache (9 cached tool JSON definitions) |
| **Exposed Tools** | **9** | `context_pack`, `correct`, `delta`, `entity`, `forget`, `recall`, `remember`, `request_tools`, `synthesize` |
| **Raw Schema Footprint (Layer 1)** | **3,471 tokens / turn** | Averaging **386 tokens / tool** |
| **Minified Schema Footprint** | **3,095 tokens / turn** | Only **-10.8%** reduction via schema minification alone |
| **Folded Footprint (`mcp-diet`)** | **387 tokens / turn** | **88.9%** Layer 1 reduction (and **-99.6%** across the 5-server stack) |
| **Primary Bloat Tag** | `Deep schemas` | 85.4% (`2,963` tok) resides inside structured `parameters` schemas |

### Position in the Immutable 5-Server Workstation Baseline

Because knowledge-base servers stay mounted across every coding, writing, and editing session, GBrain's schema sits permanently in the Turn-1 prefix alongside heavier workstation bridges:

| MCP Server | Role in Workstation Stack | Tools | Raw Schema Tokens / Turn | Avg Tokens / Tool |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | NLE timeline, Color, Media Pool, Deliver | 37 | 39,780 | 1,075 |
| `libtv` | Generative video/image canvas & storyboards | 70 | 38,413 | 549 |
| `chrome-devtools` | Browser inspection & publishing verification | 33 | 9,165 | 278 |
| `editroom` | Timeline cut assembly & audio/caption helpers | 44 | 8,502 | 193 |
| `gbrain` | Project knowledge base & script memory | 9 | 3,471 | 386 |
| **Subtotal (5 active servers)** | **Immutable resident workstation baseline** | **193** | **99,331** | **515** |

Folding all five servers behind `hardfence mcp-diet` collapses the combined 193-tool catalog from **99,331** down to **387 tokens/turn (-99.6%)**.

---

## Layer 1 Schema Diagnosis: Why Minification Barely Dents GBrain

Inspecting the raw JSON definitions across all 9 GBrain tools reveals two structural quirks that distinguish GBrain from verbose prose servers like [Obsidian MCP](../tools/obsidian.md):

1. **Ultra-terse prose, dense `parameters` key (85.4% schema payload):** Unlike standard MCP servers that place parameter schemas under `inputSchema`, GBrain's workstation cache uses the `parameters` key (`2,963` tokens out of `3,471`, or **85.4%**), while top-level tool `description` strings consume only **369 tokens** across all 9 tools (~41 tokens per tool). Across the catalog, schemas reach **nesting depth 7** with **12 enum blocks (45 enum values)**. Because there is almost no prose bloat to strip, normalizing and minifying the schemas only trims **-10.8%** (`3,471 → 3,095` tokens)—making lazy proxy folding (`3,471 → 387`, **88.9%**) the only meaningful Layer 1 lever.
2. **Built-in `request_tools` progressive disclosure:** GBrain itself exposes a dedicated `request_tools` tool (`142` tokens) accepting `{tools: [...]}` or `{surface}` to widen beyond its 9 core memory verbs on demand. Even a 9-tool knowledge engine acknowledges that exposing every specialized surface upfront hurts context efficiency and selection precision.

### Top 5 Heaviest Tools in GBrain MCP

| Tool Name | Raw Tokens | Minified Tokens (Normalized) | Primary Schema Driver |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | Nested entity/claim write parameters and type/scope enums |
| `context_pack` | **632** | 576 | Multi-slot retrieval controls (entity budget, open threads, hot facts) |
| `recall` | **613** | 587 | Query mode, temporal/entity filters, and structured enum selectors |
| `correct` | **474** | 435 | Revision target references, superseding claims, and confidence fields |
| `delta` | **337** | 310 | Cursor/timestamp diff bounds and change-type parameters |

*(The remaining four tools—`entity` at `258`, `forget` at `155`, `request_tools` at `142`, and `synthesize` at `124`—account for the rest of the `3,471`-token footprint.)*

---

## Layer 2 Response Bloat Risks (`tools/call`)

For a 9-tool memory server, Layer 2 runtime responses quickly outweigh the `3,471`-token schema during multi-turn research or editing sessions:

- **`context_pack` entity explosions:** Calling `context_pack` early in a session can bundle multiple entity cards, open threads, and hot facts into a single dense JSON/Markdown payload that replays on every subsequent turn.
- **Unscoped `recall` sweeps:** Broad `recall` queries without tight entity IDs or topic filters return redundant historical snippets across dozens of past sessions.
- **Multi-page `synthesize` outputs:** `synthesize` aggregates cited cross-page knowledge summaries that easily cross `8KB–20KB` when pulling long project histories.

**Practical Layer 2 mitigations:** Query `entity` or cursor-bounded `delta` before invoking broad `context_pack` or `synthesize` sweeps, keep `mcp-diet`'s deterministic `>16KB` truncation rail active as a hard safety ceiling, and avoid repeating `recall` calls when earlier entity cards are already pinned in the active transcript.

---

## 6 MCP Token-Reduction Solutions Compared

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero middleware; native prompt-cache alignment |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70–97% upfront schema reduction | Rust core; Python / TS / Rust packages + CLI | Mature compression modes + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local proxy daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & SARIF scanning |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Docker / Node.js gateway + backing DB + Web GUI | Visual workspace boundaries (e.g., Video vs. Coding) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40–80%+ on verbose JSON outputs | Python `terse-mcp` transparent stdio proxy | Lossless `__terse_dict__` / `__terse_table__` serialization |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **88.9%** on GBrain (`3,471 → 387`); **99.6%** on 5-server stack | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep `<0.2ms` BM25 folding + `token-autopsy` forensics |

### Evaluating Tradeoffs for GBrain & Multi-Server Stacks

- **Anthropic Tool Search (`defer_loading`):** Ideal if you run GBrain solely inside Claude Code or the Anthropic Messages API and want zero local processes. However, `defer_loading` does not carry over to Cursor, Codex CLI, or Antigravity, and offers no Layer 2 response guard.
- **Atlassian Labs `mcp-compressor`:** Strong cross-client option when you mix local `stdio` servers like GBrain with remote Streamable HTTP/OAuth gateways (such as [Confluence MCP](../tools/confluence.md)). Its opt-in `--shrinkfit` flag also truncates responses over 20,000 characters, though it lacks offline session billing forensics.
- **`mcpproxy-go`:** Worth the Go daemon lifecycle if your GBrain stack coexists with untrusted community MCP servers where TPA quarantine and execution approval gates matter.
- **MetaMCP:** Useful for separating GBrain's knowledge workspace from heavy coding or infrastructure servers via a Web GUI, though inside an active workspace it does not perform automatic per-turn BM25 folding.
- **Terse:** Complementary rather than a standalone fix for GBrain—Terse leaves all `3,471` (or `99,331` stack-wide) Layer 1 schema tokens intact, so stack it behind a Layer 1 folder only if `recall` or `context_pack` produces large repetitive JSON arrays.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Collapses GBrain and its co-mounted workstation servers down to **387 tokens/turn** using zero external dependencies. **Honest tradeoffs:** `mcp-diet` is `stdio`-only today (no Web GUI, no Streamable HTTP or OAuth proxy), requires **Python 3.11+**, and enforces a hard `>16KB` truncation rail rather than Terse-style lossless structural serialization.

---

## 60-Second CLI Self-Audit & Decision Guide

Measure how much Turn-1 budget GBrain and its neighboring servers actually consume in your environment (read-only, zero network calls):

```bash
uvx hardfence mcp-audit
```

Then inspect historical sessions to verify whether Turn-1 schema prefixes or multi-page `synthesize` / `context_pack` responses drive your token spend:

```bash
uvx hardfence autopsy --days 7
```

- **If GBrain runs standalone (`9` tools, `3,471` tok/turn):** Folding alone saves **88.9%** (`3,084` tokens/turn), worthwhile on high-turn or subagent-heavy pipelines, though secondary compared to trimming `synthesize` payloads.
- **If the full 5-server stack runs together (`193` tools = `99,331` tok/turn):** Fold the entire `.mcp.json` stack with `mcp-diet` (`387` tok/turn, **-99.6%**), `mcp-compressor`, or `defer_loading` immediately—eliminating nearly 100k cold-start tokens per turn.

---

## Frequently Asked Questions (FAQ)

### 1. Is it worth folding GBrain MCP when it only has 9 tools (3,471 tokens)?
Standing completely alone, 3,471 tokens is moderate—yet across its 9 tools, it averages **386 tokens per tool**, more than double [Obsidian MCP](../tools/obsidian.md) (181 tok/tool). Because it is designed as an always-on memory companion alongside larger servers (the 5-server workstation baseline totals **193 tools = 99,331 tokens/turn**), folding it into the shared **387-token** `mcp-diet` micro-kernel (`-99.6%` across the stack) eliminates 100% of its marginal Turn-1 cost at zero extra overhead.

### 2. Why does schema minification only cut GBrain by 10.8% (3,471 → 3,095)?
Across its 9 tools (`3,471` tokens total), descriptions are already terse (`369` tokens total), while **85.4% (`2,963` of `3,471` tokens)** lives in structured `parameters` trees and 12 enum definitions across `remember`, `context_pack`, and `recall`. Stripping comments and whitespace cannot delete required parameter structure—only lazy discovery (`mcp-diet`, `mcp-compressor`, or `defer_loading`) drops the idle schema cost down to `387` tokens/turn.

### 3. Does GBrain's built-in `request_tools` replace a folding proxy?
`request_tools` solves progressive disclosure *inside* GBrain when expanding beyond its 9 core tools, but all 9 core schemas (`3,471` tokens) still load on Turn 1, and `request_tools` cannot fold co-mounted servers like [Notion MCP](../tools/notion.md) (`23,921` tok) or DaVinci Resolve (`39,780` tok). An external proxy handles cross-server folding uniformly.

### 4. How do I prevent `context_pack` and `synthesize` from blowing up mid-session context?
Scope queries with `delta` or single-`entity` lookups before requesting full `context_pack` bundles, and keep `hardfence mcp-diet`'s `16KB` response cap enabled so oversized multi-page `synthesize` outputs truncate cleanly instead of poisoning subsequent turns.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Database, Knowledge & Office/SaaS MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Peer Knowledge Benchmarks:** [Obsidian MCP](../tools/obsidian.md) · [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md)
- **Directory:** [Benchmarks Index](../index.md)
