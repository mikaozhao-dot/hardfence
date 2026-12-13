**Languages:** English | [简体中文](../../zh-CN/tools/filesystem.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# Filesystem MCP Token Cost Benchmark: 5,769 Schema Tokens (and Why Layer 2 File Replay Still Blows Up Sessions)

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

At first glance, the official [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) reference server looks like the poster child for lean MCP design. In a live `stdio` probe, its **`16` tools consume `5,769` tokens per turn (`361` tokens/tool)**—far smaller than `sentry` (`90,743` tok) or `github` (`48,589` tok).

Yet `@modelcontextprotocol/server-filesystem` exposes **two critical lessons** that catch AI engineering teams off guard. First, on **Layer 1 (`tools/list`)**, more than half of those `5,769` tokens are not input parameters at all: prose `description` blocks (`1,503` tok), `outputSchema` (`1,024` tok), `annotations` (`437` tok), and `title` (`71` tok) outweigh `inputSchema` (`2,259` tok), allowing deterministic minification (`minify_tool_schema()`) to slash **-67.7%** down to `1,863` tokens—and `hardfence mcp-diet` to fold all 16 tools to **`387` tokens (`-93.3%`)**. Second, `filesystem` is the canonical **"low Layer 1, explosive Layer 2"** server: a single careless `read_text_file`, `read_media_file`, or unguarded `directory_tree` call can inject tens of kilobytes to megabytes of sticky payload that replays on every subsequent turn.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Local Workstation Probe` (`local_measured`)
- **Evidence Reference:** `Local stdio probe (mcp_probe.probe_server): npx -y @modelcontextprotocol/server-filesystem /tmp`
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` on compact UTF-8 JSON (identical across all 50 tools in this matrix)
- **Catalog Artifact Note:** Even though `@modelcontextprotocol/server-filesystem` only registers `16` tools, it still retains a deprecated duplicate: `read_file` (`302` raw / `150` minified tokens) carries the description *"Read the complete contents of a file as text. DEPRECATED: Use read_text_file instead."* alongside `read_text_file` (`401` raw / `157` minified tokens).

| Metric | Value | Engineering Impact |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **16** | Fits comfortably inside Cursor (`40`) and OpenAI (`128`) caps on its own |
| **Raw Schema Weight (`raw_tokens`)** | **5,769** tok/turn | `19,634` compact JSON bytes sent on Turn 1 before any file is opened |
| **Average Weight (`avg_tokens_per_tool`)** | **361** tok/tool | Higher per-tool average than `github` (`308`) due to prose + `outputSchema` |
| **Minified Weight (`minified_tokens`)** | **1,863** tok/turn | **-67.7%** via `minify_tool_schema()`—one of the highest minification drops in the benchmark |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-93.3%** | `5,769 -> 387` tokens/turn |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | Non-input metadata (`3,035` tok) outweighs `inputSchema` (`2,259` tok) |

Against our reference 5-server workstation baseline (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193 tools, 99,331 tok/turn → 387 folded, `-99.6%`**), `filesystem` is only `5.8%` of that Turn-1 footprint (and less than a third of `comfy-mcp`'s `39` tools ≈ `19,341` tok/turn). However, when paired with heavy coding servers like `github` or `sentry`, eliminating `filesystem`'s `5,769` tokens still helps keep multi-server cold starts lean—and its Layer 2 protection matters far more.

---

## Why Filesystem MCP Burns Sessions: Metadata Weight vs. Layer 2 Snowball

### Layer 1: Why Schema Minification Slashes `-67.7%` (`5,769 -> 1,863` Tokens)

Inspecting the raw `tools/list` payload from `@modelcontextprotocol/server-filesystem` explains why its `361` tok/tool average is deceptively inflated:

- **`inputSchema`: `2,259` tokens (`39.2%`)** across `16` tools — compact argument contracts (`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description`: `1,503` tokens (`26.1%`)** — multi-sentence behavioral instructions and deprecation notices (`~94` tokens/tool).
- **`outputSchema`: `1,024` tokens (`17.8%`)** — structured return contracts that inflate tools like `read_media_file` without aiding parameter filling.
- **`annotations`: `437` tokens (`7.6%`)** + **`title`: `71` tokens (`1.2%`)** + **`name`: `68` tokens (`1.2%`)**.

Together, **`description` + `outputSchema` + `annotations` + `title` total `3,035` tokens (`52.6%`)**—more than the entire `inputSchema` surface (`2,259` tokens). That is why `minify_tool_schema()` achieves a **-67.7% reduction** (`5,769 -> 1,863` tokens) before BM25 folding even runs, and `mcp-diet` cuts `-93.3%` down to `387` tokens/turn.

#### Top 5 Heaviest Tools in `@modelcontextprotocol/server-filesystem`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Structural Bloat Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | Depth-3 schema (`path`, `edits` array of `{oldText, newText}`, `dryRun`) wrapped in lengthy behavioral guidance + `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | Depth-2 schema (`path`, `excludePatterns`, `depth`) + verbose JSON output contract |
| 3 | `search_files` | **499** | **170** | Depth-2 glob search parameters (`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | `outputSchema` alone consumes **`229` tokens (>51%)** vs. just `88` tokens of `inputSchema`; returns base64 image/audio blocks |
| 5 | `read_text_file` | **401** | **157** | `path`, `head`, and `tail` arguments alongside `outputSchema` and prose instructions (coexists with deprecated `read_file` at `302` / `150`) |

### Layer 2: The Context Replay Snowball (`read_text_file`, `directory_tree`, `read_media_file`)

On `@modelcontextprotocol/server-filesystem`, **Layer 2 (`tools/call` responses) is the primary billing and context-window killer**:

1. **Unbounded file reads (`read_text_file`, `read_file`, `read_multiple_files`):** Calling `read_text_file` without `head`/`tail` on a `package-lock.json`, `.map` sourcemap, bundled `.min.js`, or 4,000-line generated module dumps tens of thousands of tokens into the transcript.
2. **Base64 media blobs (`read_media_file`):** Reading an image or audio asset returns base64-encoded binary content blocks directly inside MCP tool output.
3. **Unfiltered directory trees (`directory_tree`, `search_files`):** Omitting `excludePatterns` (such as `node_modules`, `.git`, `dist`) or `depth` on a monorepo floods the context with thousands of JSON tree nodes.

Unlike terminal scrollback, every `tools/call` output remains inside the session history and is **replayed on every subsequent turn**—amplifying total input bills (snowball replay) and pushing sessions into premature compaction or Prompt Cache collapse.

This is where **`hardfence`'s two-part defense + `Terse`** fit together cleanly:
- **`mcp-diet` (`16KB` response rail):** Every MCP tool response returned through `mcp_invoke` is capped at **`16KB` (`16,384 B`)**, automatically emitting truncation metadata and pagination/slicing hints (`limit`, `page`, `cursor`, `offset` / `head` & `tail` / `depth`).
- **`token-autopsy` (`autopsy --days 7`, `--fix`, and `32KB` Read-Guard):** Audits historical Claude Code / Cursor / Codex session logs for read-snowball files (`lockfile`, `sourcemap`, `minified`, `large_file`), patches `.claudeignore`/`.cursorignore` (`--fix`), and ships a deterministic PreToolUse `read_guard_hook` (`32KB` / `32,768 B` threshold returning `<500`-token AST symbol skeletons up to `1,650` chars) for native client read tools (`read`, `read_file`, `view_file`, `fileread`, `cat`). Note the exact boundary: native client reads and `read_file` hit the `32KB` AST Read-Guard hook, while MCP calls via `mcp__filesystem__read_text_file` or `mcp_invoke` rely on `mcp-diet`'s `16KB` cap and explicit `head`/`tail`/`depth` slicing.
- **`Terse`:** Losslessly compresses structured JSON outputs under the ceiling—such as `directory_tree` or `list_directory_with_sizes` arrays—by `40%–80%+`, though it cannot shrink raw prose/code files or base64 media blobs.

---

## Fair Comparison: 6 MCP Token-Reduction Tools on Filesystem MCP

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Anthropic/Claude Code only; **does nothing for Layer 2 oversized file/tree reads** |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade; multi-level compression + `--shrinkfit` (>20,000 chars) | **70%–97%** upfront reduction | Compiled native bindings; includes no offline session replay autopsy or `.claudeignore` patching |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA quarantine & SARIF | High BM25 reduction (bypasses 40/128 caps) | Persistent daemon is heavy if `filesystem` (`5,769` tok) is your main server; no Layer 2 JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces with per-tool toggles (e.g., disabling deprecated `read_file` or `read_media_file`) | Depends on manual toggles/splits | Requires Docker/Node.js + DB; no per-turn BM25 folding or Layer 2 file-read truncation |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`, round-trip verified) + deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | Helps structured `directory_tree` / `list_directory_with_sizes` JSON, **not** raw text files, base64 media, or Layer 1 schemas |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) + `16KB` cap + `token-autopsy` + `32KB` Read-Guard & `.claudeignore` patcher | **93.3%** on Filesystem (`5,769 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (no Web GUI or HTTP/OAuth); requires **Python >=3.11**; hard **`16KB` (`16,384 B`) truncation** drops tail lines unless paginated via `head`/`tail` |

### When Folding `filesystem` Alone Is Overkill vs. Essential

Be honest with your setup: if `@modelcontextprotocol/server-filesystem` (`16` tools, `5,769` tok) is the **only** MCP server in your client—and your client is Claude Code or Cursor, which already provides built-in file tools—folding `5,769` tokens into `387` tokens saves `5,382` tokens/turn (`-93.3%`) at the cost of one `mcp_discover` round-trip. In that single-server case, `token-autopsy` (`autopsy --days 7` + `.claudeignore` + `32KB` Read-Guard) and `--shrinkfit` / `16KB` response caps deliver far more dollar savings than Layer 1 folding alone. Once `filesystem` sits alongside heavy servers (`github`, `sentry`, `docker`, `linear`), bundling it inside `mcp-diet` eliminates both its `5,769`-token schema overhead and runaway Layer 2 reads in one pass.

---

## 60-Second CLI Self-Audit & Decision Matrix

Before modifying configs, verify whether your file-related token burn is coming from `tools/list` schemas or Layer 2 file-read replay:

```bash
# 1. Measure active stdio MCP schemas (0 network calls)
uvx hardfence mcp-audit

# 2. Scan the last 7 days of session logs for lockfile/sourcemap/large-file replay snowballs
uvx hardfence autopsy --days 7
```

**Practical Filesystem Decision Playbook:**
1. **Using Claude Code or Cursor alongside native built-in Read/Edit tools?** Check if you even need `@modelcontextprotocol/server-filesystem` mounted; if you do, run `uvx hardfence autopsy --days 7` to catch oversized `lockfile`/`sourcemap`/`large_file` reads and patch `.claudeignore`/`.cursorignore`.
2. **Running `filesystem` inside a multi-server `stdio` stack (`github` + `sentry` + `filesystem`)?** Fold all `stdio` servers under **`hardfence mcp-diet`** (`387` tok/turn total, `16KB` response safety rail).
3. **Pulling massive monorepo `directory_tree` or `list_directory_with_sizes` JSON without truncation?** Combine **`Terse`** (lossless JSON compression) with explicit `depth` and `excludePatterns` arguments, or use **`mcp-compressor --shrinkfit`** for recoverable >20k-char outputs.

---

## Frequently Asked Questions (FAQ)

### 1. Why is `@modelcontextprotocol/server-filesystem` only 5,769 tokens across 16 tools (`387` folded, `-93.3%`) yet still a top token-burn culprit?
Because its primary cost sits in **Layer 2 (`tools/call` response snowball)** rather than Layer 1 (`tools/list`). One unguarded `read_text_file` call on a lockfile or generated bundle, a `read_media_file` call returning base64 blobs, or a recursive `directory_tree` without `excludePatterns` injects tens of KB to MBs into conversation history, where it is replayed on every subsequent turn.

### 2. Why does schema minification alone cut `filesystem` by `-67.7%` (`5,769 -> 1,863` tokens)?
In `@modelcontextprotocol/server-filesystem`, prose `description` blocks (`1,503` tok), `outputSchema` (`1,024` tok), `annotations` (`437` tok), and `title` (`71` tok) add up to `3,035` tokens—outweighing `inputSchema` (`2,259` tok). `minify_tool_schema()` strips that non-input metadata while keeping argument contracts intact, cutting `-67.7%`, while `mcp-diet` folds all 16 tools (including the deprecated `read_file` at `302` tok) down to `387` tokens (`-93.3%`).

### 3. How do `mcp-diet`'s `16KB` cap, `token-autopsy`'s `32KB` Read-Guard & `.claudeignore` patcher, and `Terse` work together?
They cover complementary boundaries. **`mcp-diet`** enforces a hard `16KB` (`16,384 B`) limit on `mcp_invoke` results with pagination hints (`head`/`tail`/`depth`). **`token-autopsy`** diagnoses historical session replay waste (`--days 7`), patches `.claudeignore`/`.cursorignore`, and applies a `32KB` AST-skeleton Read-Guard hook on native file-read tools (`read`, `read_file`, `view_file`, `fileread`, `cat`). **`Terse`** losslessly compresses structured JSON payloads (such as `directory_tree` or `list_directory_with_sizes`) by `40%–80%+` without truncation, though it does not compress raw text files or base64 blobs.

### 4. When is folding a `5,769`-token server into `387` tokens (`-93.3%`) worthwhile vs. overkill?
If `filesystem` is your **only** MCP server in a short session, saving `5,382` tokens/turn may be outweighed by the extra `mcp_discover` step—prioritize `token-autopsy` and `.claudeignore` hygiene first. As soon as you combine `filesystem` with heavier servers (`github`, `sentry`, `docker`, `linear`) or spawn subagents frequently, folding everything behind `mcp-diet` (`387` tok/turn) or `defer_loading` pays off immediately and adds the `16KB` runaway-read safety rail.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [GitHub MCP (`48,589` tok)](../tools/github.md) · [Docker MCP (`3,232` tok)](../tools/docker.md) · [Chrome DevTools MCP (`9,165` tok)](../tools/chrome-devtools.md)
