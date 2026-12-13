# Jianying / CapCut MCP (`jianying-mcp`) Token Consumption Benchmark: 20 Tools, Docstring Dict Traps & 94.2% Folding

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/jianying-capcut.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Video & Creative Roundup](../roundups/video-mcp-token-benchmark.md) | [Benchmark Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links; `hardfence`'s own limitations (`stdio`-only, Python 3.11+ requirement, hard `16KB` truncation instead of lossless JSON re-encoding) are stated explicitly, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

In Chinese short-video automation, **Jianying / CapCut MCP** ([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)) bridges natural-language scripting and local Jianying draft JSON generation. Deterministic Python AST extraction from the public repository confirms **20 registered tools consuming 6,718 raw tokens per turn** (an average of **336 tokens/tool**).

That `6,718`-token headline hides a classic FastMCP anti-pattern: `add_text_segment` alone burns **1,434 tokens** (`21.3%` of the server) because its Chinese docstring embeds 30 nested dictionary keys inside prose while leaving its JSON Schema parameters as untyped `object` blocks. Aggressively minifying docstrings down to `2,347` tokens (`-65.1%`) breaks parameter correctness unless you use on-demand schema recall (`mcp_discover`), which collapses upfront load to **387 tokens/turn (-94.2%)** while returning full specs when needed.

---

## Measurement Provenance & Headline Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source Tier** | **Public Repo Schema Extraction** (`public_repo_extracted`) | Deterministic AST extraction of FastMCP `@mcp.tool()` definitions |
| **Evidence Reference** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (commit `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | Formula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Exposed Tools** | **20** | Across 6 modules (`draft`, `track`, `video`, `text`, `audio`, `utility`) |
| **Raw Schema Cost (Layer 1)** | **6,718 tokens / turn** | Multi-byte UTF-8 Chinese docstrings raise byte-weighted token count |
| **Average Tokens / Tool** | **336 tokens** | Skewed by `add_text_segment` (1,434) and `add_video_segment` (937) |
| **Minified Schema Cost** | **2,347 tokens / turn** (`-65.1%`) | **Unsafe alone**: strips prose-embedded nested dict contracts |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tokens / turn** (`-94.2%`) | `mcp_discover` + `mcp_invoke` returns full schema on demand |
| **Diagnosed Bloat Tags** | `Verbose prose`, `Deep schemas` | `avg_desc=518.3` chars (18/20 multi-paragraph); max schema depth `4` |

> **Factual Scope Verification:** Direct inspection of `jianyingdraft/server.py` and `jianyingdraft/tool/*.py` at commit `f312beac6091c9580e85edb4094878916b7b983d` confirms **20 implemented tools** and **zero sticker tools**. Although the upstream `README.md` lists `add_text_bubble` and `add_text_effect`, neither function exists in `jianyingdraft/tool/text_tool.py` or is registered by the server.

---

## Architecture Breakdown: 20 Verified Tools & The Minification Trap

Across `jianyingdraft/tool/*.py`, the server implements a sequential draft-assembly API:

- **`draft_tool.py` (3):** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1):** `create_track`
- **`video_tool.py` (8):** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2):** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4):** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2):** `find_effects_by_type`, `parse_media_info`

### Top 5 Token-Heavy Tools in `jianying-mcp`

| Rank | Tool Name | Raw | Minified | Drop | Schema & Docstring Bloat Mechanism |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1,434** | **182** | -87.3% | `2,984`-char Chinese docstring embedding 4 Python dict defaults (`style` 12 keys, `clip_settings` 7 keys, `border`/`stroke_style` 3 keys, `background` 8 keys = **30 nested keys**) + 4 `Examples:`; schema types all 4 dicts only as `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79.3% | `1,815`-char docstring documenting `target_start_end` vs `source_start_end` overlap rules, `clip_settings` dict, `ToolResponse` shape, and 4 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80.5% | `975`-char docstring listing 11 `property_name` options (`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`) + mutex rules while schema `property_name` is plain `string` |
| 4 | `add_audio_segment` | **463** | **174** | -62.4% | `599`-char docstring covering `target_start_end`, `source_start_end`, `speed`, `volume`, and `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55.1% | `469`-char docstring + 10 parameters (`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### Why Static Minification Breaks `jianying-mcp`
1. **The `Dict[str, Any]` docstring trap (`add_text_segment`: `1,434 → 182`):** Because `font`, `style`, `clip_settings`, `border`, and `background` use `Optional[Dict[str, Any]]`, FastMCP emits `{"anyOf": [{"type": "object"}, {"type": "null"}]}` with **no nested property schemas**. All 30 keys (`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, RGB `[0,1]` vs `#RRGGBB`) exist *only* inside the 2,984-char docstring. Truncating descriptions removes `-87.3%` of tokens at the cost of broken styling calls.
2. **Depth-4 `anyOf` nesting:** `add_audio_effect` (`334 → 126`) and `add_video_effect` (`208 → 111`) use `Optional[List[Optional[float]]]`, expanding to depth-4 JSON Schemas (`anyOf → array → items → anyOf[number, null]`).

Lazy BM25 folding solves both cleanly: `hardfence mcp-diet` holds all 20 tools at **387 tokens/turn (-94.2%)**, and `mcp_discover("text segment")` returns the **complete, untruncated `add_text_segment` docstring** only when placing text.

---

## Two-Layer Cost Analysis: ID Chaining & Unbounded Catalogs

### Layer 1: Multi-Server Stacking & UTF-8 Density
Alone, `jianying-mcp` uses `6,718` raw tokens (`336` avg/tool due to ~3-byte UTF-8 Chinese prose). Inside a multi-server creative stack—for instance, alongside our 5-server workstation baseline (**193 tools = 99,331 → 387 tok/turn, `-99.6%`**: `davinci-resolve` 37/39,780; `libtv` 70/38,413; `chrome-devtools` 33/9,165; `editroom` 44/8,502; `gbrain` 9/3,471) or `comfy-mcp` (**39 tools ≈ 19,341 tok/turn**)—unfolded schemas quickly trigger Turn-1 bloat and 5-minute Prompt Cache TTL expirations.

### Layer 2: `tools/call` Payload Snowball & `limit=None` Traps
Draft assembly chains sequentially across turns:
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
Each step appends a `ToolResponse` JSON (`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`) to history. Worse, **`find_effects_by_type(limit=None)`** (`381 → 117`) covers 15 categories (`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type`, etc.) and defaults `limit=None` (*"None表示返回全部"*), risking massive catalog dumps, while `add_text_animation` returns `suggestions: all_suggestions` on mismatch.

---

## Fair Comparison: 6 MCP Token-Reduction Solutions

| Solution | Layer & Transport | Verified / Reported Savings | Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | **~85%** upfront reduction (Anthropic Engineering) | Zero local proxies; preserves prompt cache boundaries; expands full dict prose on demand | Vendor-locked to Anthropic API & Claude Code (not Cursor/Codex/Antigravity); transmits full payload for indexing; no Layer 2 cap |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70%–97%** upfront; opt-in `--shrinkfit` (>20k chars) | Rust core (`Apache-2.0`) + Python/TS bindings; supports HTTP/SSE/OAuth; recoverable `--shrinkfit` | Requires compiled Rust/PyO3/napi-rs binaries; no offline session billing or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security (`stdio`, `streamable-http`, `sse`) | High BM25 top-K reduction (bypasses 40/128 caps) | Go binary + Web UI; Tool Poisoning Attack (TPA) quarantine & SARIF scanning | Daemon lifecycle and quarantine approvals add overhead for solo draft scripting; no lossless Layer 2 JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 Isolation (`stdio`, `streamable-http`, `sse`) | Depends on workspace split granularity | Docker/Node.js Web GUI with isolated Workspaces and per-tool toggles | Requires Docker + DB; no automatic per-turn BM25 folding inside an active workspace; upstream maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Layer 2 (`stdio`, Python) | **59.1%** GitHub payloads; **40%–80%+** JSON; **22.6%** MCP result cost | Lossless structural serialization (`__terse_dict__`, `__terse_table__`); stacks under Layer 1 folders | **No Layer 1 `tools/list` folding**; one-time primer overhead; requires a Layer 1 folder for Turn-1 savings |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(author)* | Layer 1 + `16KB` Cap + Audit (`stdio`, Python `>=3.11`) | **94.2%** Jianying (`6,718 → 387`); **99.6%** 5-server (`99,331 → 387`) | Pure Python stdlib (0 deps, AST-audited 0 network); `<0.2ms` BM25 folding; `16KB` cap guards `limit=None` dumps; offline forensics | **`stdio`-only** (no Web GUI, HTTP, or OAuth); Python `>=3.11`; hard `16KB` (`16,384 B`) truncation rather than lossless Terse compaction |

---

## Scenario Decision Matrix & 60-Second CLI Audit

| Scenario | Best Choice | Rationale |
| :--- | :--- | :--- |
| **Claude Code only**, zero middleware | **Anthropic Tool Search (`defer_loading`)** | Native ~85% upfront savings with full dict expansion |
| **Local Jianying drafting in Cursor / Codex / Claude Code** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Cuts `6,718 → 387` (`-94.2%`), preserves full `style` dict docs on `mcp_discover`, caps `limit=None` dumps at `16KB` |
| **Mixing `jianying-mcp` with remote HTTP/OAuth MCPs** | **Atlassian Labs `mcp-compressor`** | Supports Streamable HTTP, SSE, OAuth, and `--shrinkfit` |
| **Untrusted third-party creative MCPs** | **`mcpproxy-go`** | BM25 lazy loading plus TPA quarantine & SARIF checks |
| **Browsing full `find_effects_by_type` lists without truncation** | **Layer 1 folder + `Terse`** | Folds schemas while losslessly compressing JSON effect arrays |

Run these three offline commands (zero network calls) and pass explicit `keyword` + `limit` args to `find_effects_by_type`:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Frequently Asked Questions (FAQ)

### 1. Does `hey-jian-wei/jianying-mcp` include sticker tools or `add_text_bubble` / `add_text_effect`?
No. Auditing `jianyingdraft/server.py` and `jianyingdraft/tool/*.py` at commit `f312beac6091c9580e85edb4094878916b7b983d` confirms **20 implemented tools** and **zero sticker tools**. Although `README.md` mentions `add_text_bubble` and `add_text_effect`, neither exists in `text_tool.py`.

### 2. Why shouldn't I use aggressive static docstring minification alone on `jianying-mcp`?
`add_text_segment` (`1,434` raw tokens) types `style`, `clip_settings`, `border`, and `background` as untyped `Optional[Dict[str, Any]]`, documenting all 30 nested keys exclusively in prose. Static truncation (`→ 182`) deletes those contracts; `mcp_discover` saves **94.2%** (`6,718 → 387`) upfront while returning full dict documentation on demand.

### 3. What causes Layer 2 response bloat in `jianying-mcp`?
Sequential ID chaining across `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` replays `ToolResponse` JSON across turns, while `find_effects_by_type` defaults `limit=None` (*"None表示返回全部"*), risking giant catalog dumps.

### 4. Why does `jianying-mcp` trigger `Deep schemas` with only 20 tools?
FastMCP turns `Optional[List[Optional[float]]]` (`add_video_effect.params`, `add_audio_effect.params`) into depth-4 JSON Schemas (`anyOf → array → items → anyOf[number, null]`).

### 5. Is `jianying-mcp` measured locally or extracted from the public repository?
It is explicitly labeled **Public Repo Schema Extraction** (`public_repo_extracted`), extracted deterministically from `hey-jian-wei/jianying-mcp` commit `f312beac6091c9580e85edb4094878916b7b983d` using the same `schema_minifier.py` formula as our local probes (`193` tools = `99,331 → 387` tok/turn).

---

## Related Benchmarks
- [50 MCP Tools Token Consumption Master Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark Roundup](../roundups/video-mcp-token-benchmark.md)
- [EditRoom MCP Token Benchmark](../tools/editroom.md)
- [Adobe Premiere Pro MCP Token Benchmark](../tools/premiere-pro.md)
- [DaVinci Resolve MCP Token Benchmark](../tools/davinci-resolve.md)
- [All Benchmarks Index](../index.md)
