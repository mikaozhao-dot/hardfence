[简体中文](../../zh-CN/tools/libtv.md)

# LibTV MCP Token Benchmark: 70 Canvas Tools, 38,413 Tokens/Turn, and Why `$defs`/`oneOf` Schemas Resist Static Minification

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Connecting an AI agent to LibTV turns multi-shot video production—screenwriting, voice synthesis, storyboard node wiring, video generation, and timeline export—into a single programmatic canvas. On a real creative workstation, however, **`libtv` exposes 70 distinct tools totaling 38,413 input tokens on every Turn 1** (`549` tokens/tool on average).

What makes `libtv` architecturally distinct from `davinci-resolve` (`39,780` raw tokens) is **how badly static schema minification fails on it**. While `davinci-resolve` shrinks by `91.4%` when docstrings are stripped, **`libtv` stays stubbornly heavy at 23,787 minified tokens—only a `-38.1%` reduction, and still `61×` larger than `hardfence`'s `387`-token folding micro-kernel**. Its bloat is structural: strict Pydantic-generated `$defs` blocks, `oneOf` operation discriminators, `sha256` revision regexes, and multi-option form contracts embedded directly in JSON Schema.

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links; `hardfence`'s own limitations (`stdio`-only, Python `>=3.11` requirement, hard `16KB` response truncation rather than lossless JSON re-encoding) are stated explicitly, and all local measurements can be reproduced offline via `uvx hardfence mcp-audit`.

---

## Measurement Provenance & Headline Metrics

- **Data Source Tier:** **Local Workstation Probe** (`local_measured`)
- **Evidence Reference:** Antigravity workstation MCP cache (`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`, 70 cached tool definitions), scored deterministically using `hardfence`'s token estimator (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Bloat Diagnosis Tags:** `Verbose prose`, `Deep schemas`, `Redundant enums`

| Metric | Measured Value | Notes |
| :--- | :---: | :--- |
| **Exposed Tools (`tool_count`)** | **70** | Full storyboard, node graph, voice, agent, and export surface |
| **Raw Upfront Tokens (`raw_tokens`)** | **38,413 tok/turn** | 2nd heaviest server in the 5-server daily workstation stack |
| **Average Tokens / Tool (`avg_tokens_per_tool`)** | **549 tok** | Driven by nested `$defs` and graph-mutation contracts |
| **Static Minified Schema (`minified_tokens`)** | **23,787 tok/turn** | Only **`-38.1%`** saved—structural JSON Schema resists minification |
| **Folded via `hardfence mcp-diet` (`folded_tokens`)** | **387 tok/turn** | Fixed `mcp_discover` + `mcp_invoke` micro-kernel (**`-99.0%`**) |

On the 5-server resident workstation baseline measured offline (`193` tools total = **`99,331` tok/turn** → **`387` tok/turn**, `-99.6%` folded), `libtv` (`70` / `38,413`) and `davinci-resolve` (`37` / `39,780`) account for nearly four-fifths of the cold-start budget alongside `chrome-devtools` (`33` / `9,165`), `editroom` (`44` / `8,502`), and `gbrain` (`9` / `3,471`). Adding local `comfy-mcp` (`39` tools ≈ `19,341` tok/turn) lifts the 6-server stack past `118,000` tokens per turn (`232` tools).

---

## Architecture Deep Dive: Canvas Graph, `$defs`, and Durable Async Orchestration

Unlike action-multiplexer servers that hide logic in prose, `libtv` exposes **70 strongly typed, Pydantic-style JSON Schema tools** spanning five functional layers:

1. **Project, Script & Continuity (`create_project`, `create_script_v2`, `write_screenplay`, `check_continuity`, `read_project_context`)**
2. **Canvas Node Graph & Edge Wiring (`create_node`, `update_node`, `delete_node`, `read_node`, `manage_group`, `apply_asset_to_canvas`)**
3. **Model Discovery, Voice & Generation (`search_models`, `get_model`, `generate_video`, `generation_submit`, `design_voice`, `synthesize_speech`)**
4. **Headless Agent Supervision & Interactive Cards (`run_agent`, `get_agent_status`, `steer_agent_run`, `ask_followup_questions`, `answer_agent_questions`)**
5. **Timeline Assembly & Durable Delivery (`apply_timeline_edit`, `export_readiness`, `export_video`, `prepare_project_delivery`)**

Because `libtv` validates graph mutations and media jobs strictly inside the schema—using `$defs`, `oneOf` variants, `minLength`/`maxLength` constraints, and regexes like `sha256-[a-f0-9]{64}` for `expectedRevision` and `idempotencyKey`—removing descriptions barely touches its core weight.

### Top 5 Heaviest Tools in `libtv`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Role & Structural Bloat Drivers |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2,049** | **1,466** | Renders interactive structured form cards (up to 3 questions, visual previews, voice samples, skip/refresh secondary actions, `skill_template_selection` with 12 candidates). Defines **6 nested `$defs`** (`FollowupAction`, `FollowupContext`, `FollowupFieldInput`, `FollowupOption`, `SecondaryAction`, `SkillTemplateIdentity`) with strict length bounds, staying at `1,466` tokens after minification. |
| 2 | `export_video` | **1,994** | **1,306** | Submits idempotent durable composition/export jobs (`clips`, `audio_tracks`, `subtitles`, `reuse_clip_node_key`, `resume_task_id`) using **5 nested `$defs`** (`ExportAudioTrack`, `ExportClip`, `ExportTransition`, `SubtitleCue`, `SubtitleTrack`), millisecond normalization, `>=0.2s` transition minimums, and `0.01s` ASS subtitle cue checks. |
| 3 | `update_node` | **1,740** | **693** | Atomically mutates node params, display name, content, and **directional canvas graph edges** (`leftAdd`, `leftEnsure`, `leftRemove`, `rightAdd`, `rightEnsure`, `rightRemove`) guarded by `expectedRevision`, `idempotencyKey`, and `run=true` durable execution. |
| 4 | `create_node` | **1,609** | **618** | Creates a canvas node, directional `left`/`right` reference edges, and parent group coordinates (`x`/`y`, `nodeType`, `model`, `params`, `idempotencyKey`, `run`), requiring prior `search_models` + `get_model` calls to satisfy `inputContract`. |
| 5 | `generate_video` | **1,385** | **689** | Validates (`run=false`) or launches (`run=true`) durable video generation with `startFrameNode`, `endFrameNode`, `referenceAudioNodes`, `referenceImageNodes`, `referenceVideoNodes`, and `{{Node <nodeId>}}` prompt interpolation. |

*(Just behind the top 5: `prepare_project_delivery` at `1,343` raw / `950` min; `run_agent` at `1,318` / `881`; `export_readiness` at `1,187` / `866`; and `apply_timeline_edit` at `1,166` / `1,046`—packing 10 distinct `oneOf` clip-edit schemas so minification trims only 120 tokens!)*

---

## Two-Layer Cost Breakdown: Why `libtv` Bleeds Both Before and During Generation

### Layer 1: Why Structural `$defs` Require Folding, Not Minification

Even after running `minify_tool_schema()`, `libtv`'s 70 tools still occupy **23,787 tokens** (`~12%` of a 200k context window) on every single turn. That happens because `ask_followup_questions` (`1,466` min), `export_video` (`1,306` min), `apply_timeline_edit` (`1,046` min), and `prepare_project_delivery` (`950` min) keep their deep `$defs` and `oneOf` validation trees intact. Only lazy BM25 folding (`hardfence mcp-diet`, top-k=4 schemas per intent) collapses Turn 1 from `38,413` down to **`387` tokens (`-99.0%`)** while still returning the complete `$defs` structure on demand via `mcp_discover` so `expectedRevision` and `ExportClip` validation never break.

And just like desktop NLEs, **5-minute Prompt Caching TTLs collapse during AIGC waits**: waiting 5–8 minutes for a multi-shot `generate_video` batch or `run_agent` execution expires the prefix cache, forcing the next status check to re-write `38,413` (or `99,331` multi-server) schema tokens.

### Layer 2: Single-Writer Canvas Lock Polling & Graph Projection Snowball

`libtv`'s runtime architecture amplifies Layer 2 `tools/call` history growth across three loops:

1. **Single-writer lock & durable task polling:** `run_agent` runs headlessly and holds a single-writer lock on the canvas, requiring callers to poll `get_agent_status`, `task_status`, or `get_web_operation_status` (reconciling `cop_` canvas write receipts against durable task IDs). Every poll payload appends to transcript history.
2. **Full canvas projection dumps:** Calling `read_project` or `get_project_snapshot` returns node graphs, directional edge lists, group layouts, revision hashes, and persisted media URLs. Re-reading snapshots after graph edits replays kilobytes of repetitive node JSON across all remaining turns.
3. **Contract lookups & delivery bundles:** Mandatory `search_models` + `get_model` (`inputContract` discovery) before `create_node`, `ask_followup_questions` (up to 12 template candidates), and `prepare_project_delivery` (up to 100 items and a `1 MiB` UTF-8 text budget) accumulate large structured responses mid-session.

---

## 6 MCP Token-Reduction Solutions Compared

| Solution | Primary Target | Transports & Runtime | Measured / Reported Impact | Core Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Managed API / `mcp_toolset` (0 local proxy) | **~85%** upfront reduction ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zero local proxy setup; preserves server-side prompt cache boundaries | Locked to Anthropic API & Claude Code (unsupported in Cursor, Codex CLI, Antigravity); does not shrink Layer 2 canvas/poll dumps |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + optional Layer 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70%–97%** upfront schema reduction; `--shrinkfit` caps `>20,000` chars | Ideal if your remote MCP endpoint runs over Streamable HTTP/SSE + OAuth; recoverable `--shrinkfit` | Requires compiled Rust/PyO3/napi-rs native binaries; no offline session billing or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security | `stdio`, `streamable-http`, `sse` (Go daemon + Web UI) | High upfront reduction via BM25; bypasses Cursor 40-tool & OpenAI 128-tool caps | Bypasses Cursor's 40-tool ceiling (`libtv` alone has **70** tools!); TPA quarantine + SARIF scanning | Daemon + Web UI + quarantine approval adds operational weight for solo creators; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (Workspace Isolation) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | Depends on manual workspace split granularity | Clean Web GUI separating Storyboard/AIGC workspaces from Coding workspaces | Heavy Docker/Node.js + DB stack; inside an active workspace all **70** `libtv` tools (`38,413` tok) still load in full; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`tools/call`) | `stdio` only (Python `terse-mcp`) | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON; **22.6%** on MCP result costs | Lossless `__terse_dict__` + `__terse_table__` serialization shrinks repetitive `get_project_snapshot` / `search_models` node arrays | Does **not** fold upfront `tools/list` schemas (`38,413` tok/turn stays intact unless stacked under a Layer 1 folder) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(author)* | Layer 1 + `16KB` cap + Audit | `stdio` only (Pure Python `>=3.11` stdlib, 0 deps) | **99.0%** on LibTV (`70` tools, `38,413 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | 0 external deps & AST-audited 0 network imports; `<0.2ms` BM25 folding + `token-autopsy` cache forensics | **`stdio`-only** (if connecting to LibTV via remote HTTP/SSE without a stdio bridge, use `mcp-compressor` or `mcpproxy-go`); Python `>=3.11`; hard `16KB` truncation rather than lossless Terse re-encoding |

*Note on Cursor's 40-tool cap:* Because `libtv` exposes **70 tools** on its own, mounting it directly alongside any other server easily exceeds client-side tool-count limits (such as Cursor's 40-tool threshold). Wrapping `libtv` behind a folding proxy (`mcp-diet`, `mcp-compressor`, or `mcpproxy-go`) drops exposed tools to 2–5 meta-tools.

---

## 60-Second Self-Audit & Scenario Decision Guide

### Measure Your LibTV & Multi-Server Footprint Offline

```bash
# 1. Inspect tools/list overhead per server and top heavy schemas
uvx hardfence mcp-audit

# 2. Check whether 5-min cache TTL collapses during video generation or snapshot dumps hurt more
uvx hardfence autopsy --days 7

# 3. Fold local stdio servers in .mcp.json down to 387 tok/turn
uvx hardfence mcp-diet enable --config .mcp.json
```

### Decision Guide

- **LibTV connected via remote Streamable HTTP / SSE / OAuth:** Choose **Atlassian Labs `mcp-compressor`** or **`mcpproxy-go`** (`hardfence` only proxies `stdio` transports today).
- **Pure Claude Code / Anthropic API workflow:** Enable `defer_loading: true` on `libtv` to avoid local proxy processes.
- **Frequent `get_project_snapshot` / `search_models` JSON arrays over long storyboard sessions:** Stack **`Terse`** underneath your Layer 1 folding proxy so node-graph lists compress losslessly.
- **Local `stdio` creative stack (LibTV + DaVinci Resolve + EditRoom) across Cursor / Claude Code / Codex:** Use **`hardfence`** to collapse all 193 resident tools from `99,331` to `387` tokens/turn (`-99.6%`) with zero external dependencies.

---

## Frequently Asked Questions (FAQ)

### 1. Why does static schema minification only cut `libtv` from 38,413 to 23,787 tokens (-38.1%)?
Because `libtv` encodes its domain rules structurally inside JSON Schema `$defs` (`FollowupFieldInput`, `ExportClip`, `SubtitleCue`), `oneOf` discriminators (`apply_timeline_edit`), enum lists, and `sha256` revision regexes rather than prose alone. Minification preserves structural schema fields, cutting `38,413` raw tokens to `23,787` minified tokens—requiring BM25 lazy folding (`387` tokens/turn) to achieve `-99.0%` reduction.

### 2. Does folding `libtv` into `mcp_discover` + `mcp_invoke` break `$defs` validation like `expectedRevision` or `ExportClip`?
No. When the agent queries `mcp_discover` for `"export video"` or `"update canvas node"`, `mcp-diet` returns the complete schema (including nested `$defs` and `idempotencyKey` regexes) for only the top matching tools instead of pre-loading all 70 tools on every turn.

### 3. Why do multi-shot LibTV sessions burn tokens even when the model only calls `get_agent_status`?
Two mechanisms compound: each `run_agent` or `generate_video` render wait exceeding 5 minutes expires the upstream Prompt Cache, re-billing `38,413` schema tokens (or `99,331` in a 5-server stack); meanwhile, repeated `read_project` / `get_project_snapshot` and status-poll JSON payloads replay across every subsequent turn.

### 4. What happens if `read_project` or `prepare_project_delivery` exceeds `hardfence`'s `16KB` limit?
`hardfence mcp-diet` truncates tool output deterministically at `16KB` (`16,384 B`) with pagination/narrowing guidance (e.g., inspecting a single node via `read_node` instead of dumping the full canvas). If you explicitly need lossless full-canvas JSON compression above `16KB`, combine a Layer 1 folder with **Terse** or Atlassian `mcp-compressor --shrinkfit`.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Peer Creative & AIGC Benchmarks:** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Locale Index:** [English Benchmarks Index](../index.md)
