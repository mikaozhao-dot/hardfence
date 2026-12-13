# Obsidian MCP Token Benchmark: 2,714 Raw Tokens, JsonLogic Prose Bloat & Vault Guardrails

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/obsidian.md) | [Benchmarks Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

`mcp-obsidian` is the leanest dedicated knowledge-base server in this benchmark: **15 tools** totaling **2,714 tokens/turn**, averaging just **181 tokens per tool**. Yet its internal breakdown reveals a classic MCP anti-pattern—nearly **one-third (30.7%)** of its schema consists of instructional prose, including a single JsonLogic + `glob` tutorial docstring that balloons `obsidian_complex_search` to **575 tokens** before minification collapses it to **73**. Meanwhile, vault-wide file dumps pose a far larger Layer 2 risk than the Turn-1 schema itself.

---

## Measurement Provenance & Baseline Metrics

| Metric | Measured Value | Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** | `mcp_probe.probe_server`: `OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **Exposed Tools** | **15** | Full `obsidian_*` Local REST API toolset |
| **Raw Schema Footprint (Layer 1)** | **2,714 tokens / turn** | Averaging **181 tokens / tool** (leanest KB server tested) |
| **Minified Schema Footprint** | **1,789 tokens / turn** | **-34.1%** drop mainly from stripping verbose docstrings |
| **Folded Footprint (`mcp-diet`)** | **387 tokens / turn** | **85.7%** Layer 1 reduction (saves `2,327` tokens/turn) |
| **Primary Bloat Tag** | `Verbose prose` | `832` of `2,714` tokens (`30.7%`) sit in `description` text |

---

## Layer 1 Schema Diagnosis: Why `obsidian_complex_search` Drops 87.3% on Minification

Comparing `mcp-obsidian` against OpenAPI-heavy adapters like [Notion MCP](../tools/notion.md) (`23,921` tokens, 93.8% in `inputSchema`) highlights why schema bloat varies radically across knowledge servers:

- **Prose dominates the top heavy tools:** Across all 15 tools, `inputSchema` consumes `1,552` tokens (max depth 4, just 5 enum blocks / 18 values) with zero `outputSchema` or `_meta` wrapper noise. Instead, `832` tokens (**30.7%**) live inside `description` strings.
- **The `obsidian_complex_search` outlier:** `obsidian_complex_search` accounts for **575 raw tokens** (21.2% of the entire server) solely because its description embeds a ~301-token manual explaining JsonLogic `var`/`glob` operators and examples. When `hardfence`'s schema minifier strips non-essential prose, `obsidian_complex_search` plummets from **575 → 73 tokens (-87.3%)**.

### Top 5 Heaviest Tools in `mcp-obsidian`

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Driver |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | Long JsonLogic + `glob` syntax instructions embedded in `description` |
| `obsidian_patch_content` | **352** | 228 | Heading/block/frontmatter insertion target enums and operation flags |
| `obsidian_search_by_tag` | **215** | 111 | Tag query syntax explanation plus optional limit/format hints |
| `obsidian_put_content` | **200** | 118 | File overwrite semantics and path normalization rules in docstring |
| `obsidian_get_periodic_note` | **184** | 147 | Period enum (`daily`, `weekly`, `monthly`, `quarterly`, `yearly`) and metadata toggle |

*(Compact read tools like `obsidian_list_files_in_vault` at `59` tokens and `obsidian_get_file_contents` at `89` tokens stay clean and small.)*

---

## Layer 2 Response Bloat Risks (`tools/call`)

For Obsidian users, **Layer 2 runtime responses are the real context killer**—often orders of magnitude larger than the `2,714`-token Turn-1 schema:

1. **Unbounded vault listings (`obsidian_list_files_in_vault`):** Personal or team vaults routinely hold **2,000–10,000+ Markdown notes**, Excalidraw canvases, and attachments. Calling `obsidian_list_files_in_vault` dumps the entire file path array into conversation history on Turn 2 and replays it on every subsequent turn.
2. **Multi-note concatenation (`obsidian_batch_get_file_contents`):** Fetching a batch of 10–20 notes concatenates full Markdown bodies plus YAML frontmatter, embedded base64/wikilink blocks, and dataview tables into a single `30KB–100KB+` payload.

**Practical Layer 2 mitigations:**
- Use `obsidian_list_files_in_dir` scoped to a specific folder (`dirpath`) instead of `obsidian_list_files_in_vault`.
- Check `obsidian_get_frontmatter` or `obsidian_simple_search` snippets *before* calling `obsidian_batch_get_file_contents`.
- Rely on `mcp-diet`'s deterministic **`>16KB` truncation rail** so an accidental full-vault listing never crashes your session context window.

---

## 6 MCP Token-Reduction Solutions Compared

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Anthropic API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local middleware inside Claude ecosystem |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70–97% upfront schema reduction | Rust core; Python / TS / Rust packages + CLI | Multi-level compression + `--shrinkfit` (>20k chars) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local proxy daemon + Web UI | Tool Poisoning Attack (TPA) quarantine & SARIF checks |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Docker / Node.js gateway + backing DB + Web GUI | Separates PKM/writing servers from coding stacks visually |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40–80%+ on verbose JSON outputs | Python `terse-mcp` transparent stdio proxy | Lossless structural serialization on JSON/search arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **85.7%** on Obsidian (`2,714 → 387` tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep `<0.2ms` BM25 folding + `16KB` vault-dump rail + `token-autopsy` |

### Tradeoffs When Deploying with `mcp-obsidian`

- **Anthropic Tool Search (`defer_loading`):** Works seamlessly if you only run Claude Code on your vault, though you lose cross-client portability with Cursor or Codex CLI and get no `16KB` cap on giant vault listings.
- **Atlassian `mcp-compressor`:** Great cross-client choice, and its `--shrinkfit` flag complements `mcp-obsidian` well by catching >20k-character note dumps (especially if you bridge remote HTTP servers too).
- **`mcpproxy-go`:** Useful if `mcp-obsidian` sits in a large untrusted `.mcp.json` catalog where you want TPA quarantine, though a Go daemon may feel heavy for a lightweight local vault workflow.
- **MetaMCP:** Clean way to toggle an `"Obsidian Writing"` workspace off while coding—though inside that workspace all `2,714` tokens stay loaded without lazy discovery.
- **Terse:** Modest help on raw Markdown note text (`obsidian_get_file_contents`), stronger on structured `obsidian_simple_search` / `obsidian_list_files_in_vault` JSON arrays; leaves all `2,714` Layer 1 schema tokens untouched unless stacked under a Layer 1 folder.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Folds `mcp-obsidian` (`2,714 → 387`, **85.7%**) into the shared micro-kernel alongside heavier servers and guards against runaway vault listings via its `>16KB` truncation rail. **Honest tradeoffs:** `stdio`-only today (no Web GUI or HTTP/OAuth proxy), requires **Python 3.11+**, and truncates `>16KB` responses with pagination hints rather than Terse-style lossless encoding.

---

## 60-Second CLI Self-Audit & Playbook

Measure your actual Obsidian + multi-server Turn-1 schema weight offline:

```bash
uvx hardfence mcp-audit
```

Check whether past sessions burned more tokens on upfront schemas or full-note `obsidian_batch_get_file_contents` replays:

```bash
uvx hardfence autopsy --days 7
```

- **Running `mcp-obsidian` alone?** `2,714` tokens is relatively light; prioritize Layer 2 discipline (`dirpath` scoping, `obsidian_get_frontmatter` previews, and `>16KB` caps).
- **Running alongside coding, browser, or NLE servers?** Fold the full `.mcp.json` stack with `mcp-diet` (`387` tok/turn) or `defer_loading` so idle Obsidian tools cost zero marginal Turn-1 tokens.

---

## Frequently Asked Questions (FAQ)

### 1. At only 2,714 tokens, should I bother folding `mcp-obsidian`?
In complete isolation, 2,714 tokens is manageable compared to [Notion MCP](../tools/notion.md) (`23,921` tokens) or [Google Drive MCP](../tools/google-drive.md) (`42,764` tokens). However, most PKM users keep Obsidian mounted alongside coding, browser, and memory servers—folding it into a shared **387-token** `mcp-diet` proxy eliminates 100% of its marginal Turn-1 cost and adds a vital `16KB` guardrail against giant vault dumps.

### 2. Why does `obsidian_complex_search` shrink from 575 to 73 tokens when minified?
Almost its entire footprint comes from a ~301-token prose explanation of JsonLogic and `glob` operators inside `description`. Once `hardfence` strips verbose examples and trims `description`, only the compact 73-token structural signature remains.

### 3. Which Obsidian MCP tool causes the worst mid-session context spikes?
`obsidian_list_files_in_vault` on large vaults (thousands of paths) and `obsidian_batch_get_file_contents` when pulling dozens of full Markdown notes at once. Always scope to subdirectories (`obsidian_list_files_in_dir`) and inspect frontmatter first.

### 4. How does `mcp-obsidian` compare to `gbrain` in token efficiency?
`mcp-obsidian` uses fewer Turn-1 tokens (`2,714` across 15 tools vs. [GBrain MCP](../tools/gbrain.md)'s `3,471` across 9 tools), mainly because Obsidian passes simple Markdown paths and text rather than deeply nested entity/claim `parameters` trees (`85.4%` of GBrain's footprint).

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Database, Knowledge & Office/SaaS MCP Token Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Peer Knowledge Benchmarks:** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **Directory:** [Benchmarks Index](../index.md)
