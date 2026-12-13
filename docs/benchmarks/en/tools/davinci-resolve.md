[简体中文](../../zh-CN/tools/davinci-resolve.md)

# DaVinci Resolve MCP Token Benchmark: 37 Multiplexers, 39,780 Tokens/Turn, and Why Static Minification Breaks It

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Wiring an AI agent directly into Blackmagic Design's DaVinci Resolve changes post-production automation: you can query clip properties across 32 tracks, verify FCPXML imports, copy Color page grades, or inspect Fairlight audio mappings without writing throwaway `DaVinciResolveScript` boilerplate. Then you check your token meter. On a real macOS editing workstation, **`davinci-resolve` alone consumes 39,780 input tokens on Turn 1 across just 37 tools**—an average of **1,075 tokens per tool**, making it one of the highest per-tool schema densities in the entire 50-tool MCP benchmark.

More importantly, `davinci-resolve` exposes a trap that breaks naive token-saving advice: **its schema bloat lives inside giant English action catalogs stuffed into prose descriptions**, not inside JSON Schema `$defs` or structural nesting. Stripping descriptions down blindly removes the very action names and parameter rules the model needs to operate Resolve safely.

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links; `hardfence`'s own limitations (`stdio`-only, Python `>=3.11` requirement, hard `16KB` response truncation rather than lossless JSON re-encoding) are stated explicitly, and all local measurements can be reproduced offline via `uvx hardfence mcp-audit`.

---

## Measurement Provenance & Headline Metrics

- **Data Source Tier:** **Local Workstation Probe** (`local_measured`)
- **Evidence Reference:** Antigravity workstation MCP cache (`~/.gemini/antigravity/mcp/davinci-resolve/*.json`, 37 cached tool definitions), scored deterministically using `hardfence`'s token estimator (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Bloat Diagnosis Tags:** `Verbose prose`, `Metadata noise`, `Tool sprawl`

| Metric | Measured Value | Notes |
| :--- | :---: | :--- |
| **Exposed Tools (`tool_count`)** | **37** | 37 domain action-multiplexer endpoints |
| **Raw Upfront Tokens (`raw_tokens`)** | **39,780 tok/turn** | Injected into system context on every uncached/cold turn |
| **Average Tokens / Tool (`avg_tokens_per_tool`)** | **1,075 tok** | Highest per-tool average in the 5-server daily stack |
| **Static Minified Schema (`minified_tokens`)** | **3,411 tok/turn** | `-91.4%` raw size, *but strips inline action docs* (see below) |
| **Folded via `hardfence mcp-diet` (`folded_tokens`)** | **387 tok/turn** | Fixed `mcp_discover` + `mcp_invoke` micro-kernel (`-99.0%`) |

In practice, Resolve rarely runs alone on a post-production workstation. On the 5-server resident workstation baseline measured offline (`193` tools total = **`99,331` tok/turn** → **`387` tok/turn**, `-99.6%` folded), `davinci-resolve` (`37` / `39,780`) and `libtv` (`70` / `38,413`) together generate nearly 79% of cold-start schema overhead alongside `chrome-devtools` (`33` / `9,165`), `editroom` (`44` / `8,502`), and `gbrain` (`9` / `3,471`). Adding local `comfy-mcp` (`39` tools ≈ `19,341` tok/turn) pushes Turn 1 past `118,000` tokens before a single clip is inspected.

---

## Architecture Deep Dive: The Prose-Stuffed Action Multiplexer

Unlike fine-grained CRUD MCP servers that register one endpoint per operation, `davinci-resolve` consolidates hundreds of Resolve Scripting API calls into **37 domain multiplexers** (`timeline`, `resolve_control`, `media_analysis`, `media_pool`, `timeline_item_color`, `fusion_comp`, `render`, `gallery_stills`, and 29 more). Almost every tool shares the identical two-field parameter signature:

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

Because `params` is an untyped `object | null` wrapper, JSON Schema properties carry almost zero structural detail. Instead, the server author embeds the entire action catalog, return-object shapes, Resolve 19.x vs. 21.x behavior warnings, and safety rails directly inside each tool's `description` string.

### Top 5 Heaviest Tools in `davinci-resolve`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Role & Root Cause of Bloat |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6,142** | **96** | **21,677-character docstring** spanning ~55+ timeline actions: track add/delete/lock, `clip_where`, non-destructive `create_variant_from_ranges` / `ripple_insert`, transcript cutting (`get_transcript`, `propose_cuts`, `apply_cuts`), XML/AAF/FCPXML/DRP import (`import_timeline_checked`), Fairlight audio probes (`safe_set_audio_properties`), and SMPTE frame-rate warnings. |
| 2 | `resolve_control` | **3,342** | **88** | App lifecycle (`launch(headless?)`, `runtime_mode`, `get_version`), background `job_status` polling, `api_truth` version-behavior lookups, and UI page switching. |
| 3 | `media_analysis` | **3,036** | **94** | Project-scoped media analysis, vision/transcript caps (`get_caps`, `set_caps_preset`, `get_ai_governance`), durable batch slice jobs (`start_batch_job`, `run_batch_job_slice`), `commit_vision`, perception strata (`strata_run`, `take_diff`, `cut_candidates`), and story beats (`plan_story_beats`). |
| 4 | `media_pool` | **2,605** | **94** | Media Pool folder hierarchy, Resolve 21.1 native multicam creation (`create_multicam_clip`), `create_timeline_from_clips` (up to 32 tracks), folder deletion, and guarded `safe_*` / `*_checked` wrappers. |
| 5 | `timeline_item_color` | **2,242** | **98** | Color page grading (`grade_evidence_base`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`), Magic Mask v2 HITL (`create_magic_mask`), color groups, and 1-based `NodeIndex` / 0-based `item_index` indexing warnings. |

*(The next tier remains heavy: `fusion_comp` at `1,899` raw / `88` min, `render` at `1,838` / `93`, `timeline_frame` at `1,649` / `99`, `timeline_item` at `1,623` / `98`, and `media_pool_item` at `1,510` / `86`.)*

### The Minification Paradox: Why `39,780 → 3,411` Breaks Usability

Static minifiers crush `davinci-resolve` by **91.4%** (`39,780 → 3,411` tokens; `timeline` shrinks from `6,142` to `96` tokens). **Do not trust that number blindly.** When a static minifier truncates `description` strings to ~120 characters, `timeline` becomes `{action: string, params: object}` with zero list of valid `action` names! The agent is forced to guess action strings or burn extra turns probing errors.

By contrast, lazy BM25 folding (`hardfence mcp-diet`) keeps all 37 tools behind a **387-token** two-tool micro-kernel (`mcp_discover` + `mcp_invoke`). When the agent actually needs to cut a timeline, `mcp_discover` retrieves the **untruncated** `timeline` schema on demand—and the server itself exposes `timeline(action="action_help", params={"name": "<action>"})` for long-form parameter help and worked examples—so you pay near-zero upfront cost without blinding the model.

---

## Two-Layer Cost Breakdown & Real Resolve Workflow Failure Modes

### Layer 1: Upfront Schema Bloat & 5-Minute Prompt Cache Collapses

Even with Anthropic or OpenAI Prompt Caching enabled, interactive DaVinci Resolve sessions break cache locality routinely:

1. **TTL expiry during Deliver renders & AI jobs:** Standard prompt caches expire after **5 minutes** of inactivity. Watching a ProRes Deliver export, running `transcribe_audio`, or letting `detect_scene_cuts` finish regularly exceeds 5 minutes—invalidating the cached `39,780`-token (or `99,331`-token multi-server) prefix and triggering a full cache-write bill on your next one-line prompt.
2. **Host restarts & headless mode toggles:** Restarting Resolve after a freeze or switching `resolve_control` modes re-initializes the bridge; any minor shift in tool registration breaks prefix hashing.
3. **Subagent spawns:** Spawning a worker subagent to inspect transcripts or render presets repeats the `39,780`-token cold start per subagent.

### Layer 2: Runtime `tools/call` Payload Snowball & API Quirks

Once the agent starts calling tools, Resolve's state dumps and API limitations compound conversation history:

- **Base64 & DRX response inlining:** `gallery_stills.grab_and_export` documents directly in its schema that file data can be inlined in the response (`DRX` as text and images as `base64`) and refuses execution with `PLAYBACK_ACTIVE` if the transport is rolling.
- **Heavy timeline & transcript arrays:** `timeline.get_items`, `timeline.probe_timeline_structure`, `timeline.get_transcript`, and `folder.get_clips` return large arrays of clip bounds, marker metadata, and word-level transcripts that replay on every subsequent turn.
- **Silent Resolve API quirks causing retry loops:** `timeline.safe_set_audio_properties` warns that Resolve's scripting API silently ignores Volume, Pan, and EQ writes (returning `known_limitation`), while `timeline.probe_timeline_structure` warns that importing WAV audio can freeze project import frame rates away from timeline fps, and `timeline_item_color.create_magic_mask` returns `needs_hitl` requiring manual UI clicks. Each misunderstood quirk spawns multi-turn debugging loops while carrying heavy schema/history baggage.

---

## 6 MCP Token-Reduction Solutions Compared

No single tool solves every constraint across local NLE bridges and remote SaaS workflows. Here is how the six real, actively documented approaches compare:

| Solution | Primary Target | Transports & Runtime | Measured / Reported Impact | Core Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Managed API / `mcp_toolset` (0 local proxy) | **~85%** upfront reduction ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zero local proxy processes; preserves server-side prompt cache prefix boundaries | Vendor-locked to Anthropic API & Claude Code (unavailable in Cursor, Codex CLI, Antigravity); no Layer 2 payload compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + optional Layer 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70%–97%** upfront schema reduction; `--shrinkfit` caps `>20,000` chars | Remote HTTP/SSE/OAuth support; tunable `low`/`medium`/`high`/`max` compression + recoverable `--shrinkfit` | Requires compiled Rust/PyO3/napi-rs native binaries; no offline session billing or prompt-cache collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security | `stdio`, `streamable-http`, `sse` (Go daemon + Web UI) | High upfront reduction via BM25; bypasses 40/128-tool client caps | Tool Poisoning Attack (TPA) quarantine + Snyk/Semgrep/Trivy SARIF scanning; aggregates stdio + HTTP/SSE | Daemon lifecycle, Web UI, and quarantine approvals add operational overhead for solo editors; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (Workspace Isolation) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | Depends on manual workspace split granularity | Clean Web GUI with RBAC-friendly isolated workspaces (e.g., Resolve Video vs. Coding) & per-tool toggles | Heavy Docker/Node.js + DB stack; no automatic per-turn BM25 folding inside an active workspace; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`tools/call`) | `stdio` only (Python `terse-mcp`) | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON; **22.6%** on MCP result costs | Lossless round-trip `__terse_dict__` + `__terse_table__` serialization preserving 100% of clip/marker fields | Does **not** fold upfront `tools/list` schemas (`39,780` tok/turn stays intact unless stacked with a Layer 1 folder) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(author)* | Layer 1 + `16KB` cap + Audit | `stdio` only (Pure Python `>=3.11` stdlib, 0 deps) | **99.0%** on Resolve (`39,780 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | 0 external deps & AST-audited 0 network imports; `<0.2ms` BM25 folding + `token-autopsy` cache forensics | **`stdio`-only** (no Web GUI, Streamable HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` truncation rather than Terse-style lossless serialization |

*Engineering tip:* Because `davinci-resolve`'s `timeline.get_items` and `media_analysis` return dense repetitive arrays, stacking **`Terse` underneath a Layer 1 folder** (`mcp-diet` or `mcp-compressor`) lets you pay `387` tokens upfront while keeping large timeline JSON replies lossless and compact.

---

## 60-Second Self-Audit & Scenario Decision Guide

### Measure Your Resolve Setup Offline in 60 Seconds

With DaVinci Resolve running locally (so the MCP bridge answers `tools/list`), run these read-only commands (`0` outbound network calls):

```bash
# 1. Measure cold-start tools/list token overhead per server and per tool
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of session burn (cache collapses vs. Layer 2 dumps)
uvx hardfence autopsy --days 7

# 3. Optional: fold local stdio servers in .mcp.json down to 387 tok/turn
uvx hardfence mcp-diet enable --config .mcp.json
```

### Decision Guide

- **Claude Code / Anthropic API only, zero middleware wanted:** Enable `defer_loading: true` on `davinci-resolve` and secondary creative servers.
- **Mixed local Resolve + remote HTTP/OAuth team servers:** Use **Atlassian Labs `mcp-compressor`** (`--shrinkfit` enabled for large timeline queries).
- **Mixing Resolve with untrusted community MCP plugins:** Use **`mcpproxy-go`** for BM25 folding plus TPA quarantine.
- **Heavy `timeline.get_items` / transcript loops across 30+ turns:** Pair a Layer 1 folder with **`Terse`**, or request filtered ranges via `clip_where` instead of full-timeline dumps.
- **Local multi-client workstation (Cursor + Claude Code + Codex) needing zero-dep `stdio` folding + cache-collapse diagnostics:** Use **`hardfence` (`mcp-diet` + `token-autopsy`)**.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `davinci-resolve` consume 39,780 tokens (1,075 avg) across only 37 tools?
Because all 37 tools are action multiplexers (`{action, params}`) that pack ~55+ sub-commands, parameter contracts, version notes, and safety guardrails into long prose `description` strings. `timeline` alone spans `21,677` characters (`6,142` tokens), and the top 5 tools account for `17,367` of the server's `39,780` raw tokens.

### 2. If static minification shrinks `davinci-resolve` from 39,780 to 3,411 tokens (-91.4%), why not just minify?
Because static minification strips the prose `description` blocks where `davinci-resolve` documents valid `action` names and `params` keys. Lazy BM25 discovery (`mcp_discover` or `get_tool_schema`) keeps upfront cost at `387` tokens while loading the complete, untruncated docstring for `timeline` or `timeline_item_color` only when you actually edit or grade.

### 3. Why do DaVinci Resolve sessions still blow through token limits even with Prompt Caching enabled?
Long Deliver renders, `transcribe_audio` batches, or manual Color page grading routinely exceed the 5-minute Prompt Cache TTL. Once the cache expires—or Resolve restarts and shifts tool state—your next prompt re-pays cache-write rates on `39,780` tokens (or `99,331` tokens across the 5-server workstation stack).

### 4. Can `hardfence mcp-diet` prevent base64 still exports or massive `get_transcript` dumps from flooding context?
Yes, via a hard ceiling: `mcp-diet` enforces a deterministic `16KB` (`16,384 B`) truncation rail with pagination hints on oversized `tools/call` results. However, if you need 100% lossless full JSON retention for medium-sized timeline arrays (`16KB–50KB`), stack **Terse** or pass `folder_path` file exports instead of inline base64 stills.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Peer NLE & Creative Benchmarks:** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **Locale Index:** [English Benchmarks Index](../index.md)
