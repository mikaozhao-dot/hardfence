# EditRoom MCP Token Consumption Benchmark: 44 Tools, Flat Parameter Sprawl & 95.4% Folding

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/editroom.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Video & Creative Roundup](../roundups/video-mcp-token-benchmark.md) | [Benchmark Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links; `hardfence`'s own limitations (`stdio`-only, Python 3.11+ requirement, hard `16KB` truncation instead of lossless JSON re-encoding) are stated explicitly, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

At first glance, **EditRoom MCP** looks deceptively lightweight compared to monolithic post-production bridges like DaVinci Resolve MCP. Its descriptions average just 167 characters, and its workstation definitions carry zero `$schema`, `title`, `outputSchema`, or `annotations` metadata noise. Yet probing EditRoom locally shows its **44 tools consume 8,502 tokens per turn**—and static schema minification trims only **20.1%** (`6,792` tokens).

Why does a concise NLE server resist static minification? EditRoom spreads its editing surface across 44 dedicated endpoints with wide, flat parameter lists (`set_transform` alone packs 24 properties) and runs alongside heavier creative servers in daily production. Understanding that footprint—plus Layer 2 timeline and frame-grid dumps—explains why lazy BM25 folding outperforms prose stripping on flat NLE schemas.

---

## Measurement Provenance & Headline Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source Tier** | **Local Workstation Probe** (`local_measured`) | Probed directly from local workstation MCP definitions |
| **Evidence Reference** | `Antigravity workstation MCP cache (~/.gemini/antigravity/mcp/editroom/*.json, 44 cached tool definitions)` | Formula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Exposed Tools** | **44** | Media library, timeline, transform/effects/color/captions, export |
| **Raw Schema Cost (Layer 1)** | **8,502 tokens / turn** | Injected into system prefix on every turn |
| **Average Tokens / Tool** | **193 tokens** | Moderate per-tool average, multiplied by 44-tool sprawl |
| **Minified Schema Cost** | **6,792 tokens / turn** (`-20.1%`) | Static minification saves only 1,710 tokens |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tokens / turn** (`-95.4%`) | Fixed `mcp_discover` + `mcp_invoke` micro-kernel |
| **Diagnosed Bloat Tags** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Driven by wide parameter surfaces and 44-tool sprawl |

### Multi-Server Workstation Context (The 5-Server Resident Baseline)

EditRoom rarely runs in isolation. On our daily macOS video workstation, it sits inside a 5-server resident stack:

| MCP Server | Role in Stack | Tools | Raw Tokens / Turn | Avg / Tool |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | DaVinci Resolve timeline, Color, Media Pool, Deliver | 37 | 39,780 | 1,075 |
| `libtv` | Generative storyboard, node canvas, async video/image | 70 | 38,413 | 549 |
| `chrome-devtools` | Browser inspection, DOM/CSS debugging, publishing | 33 | 9,165 | 278 |
| **`editroom`** | **Fast NLE assembly, captions, audio, export** | **44** | **8,502** | **193** |
| `gbrain` | Persistent project knowledge base & script memory | 9 | 3,471 | 386 |
| **5-Server Resident Total** | **Standard daily workstation baseline** | **193** | **99,331** | **515** |
| **Folded (`hardfence mcp-diet`)** | **2-tool micro-kernel across all 5 servers** | **2** | **387** | **-99.6%** |

Adding local `comfy-mcp` (**39 tools ≈ 19,341 tok/turn** locked baseline; local `comfy_mcp` v0.10.0 live probe yields `17,510` raw tokens) pushes the 6-server creative stack to **232 tools** and **118,672 tokens/turn (>118,000)** before Turn 1 starts.

---

## Architecture Breakdown: 44 Tools & Why Minification Only Cuts 20.1%

EditRoom partitions its 44 tools into four functional groups:

1. **Media Library, Search & AI Inspection (8):** `import_media`, `download_media`, `list_media`, `analyze_media`, `look_at_media`, `note_media`, `search_media`, `get_transcript`.
2. **Timeline & Clip Operations (13):** `add_clip`, `add_solid`, `add_title`, `add_track`, `delete_clips`, `detach_audio`, `duplicate_clip`, `freeze_frame`, `move_clip`, `reverse_clip`, `split_clip`, `trim_clip`, `auto_edit`.
3. **Transform, Effects, Color, Audio & Captions (12):** `list_looks`, `set_audio`, `set_captions`, `set_effects`, `set_grade`, `set_solid_color`, `set_speed`, `set_speed_ramp`, `set_title_style`, `set_transform`, `set_transition`, `set_track`.
4. **Project, Sequence, Markers, Playback & Export (11):** `get_project`, `save_project`, `history`, `set_sequence`, `set_in_out`, `set_marker`, `delete_markers`, `playback`, `get_frame`, `export`, `export_status`.

Unlike `davinci-resolve`—which funnels 55+ actions through `{action, params}` multiplexers and embeds 21,000-char manuals in descriptions—EditRoom assigns each action a dedicated endpoint with flat arguments. That creates a hard **static minification floor**: there is zero Pydantic metadata (`title`, `outputSchema`, `annotations`) to strip, and wide parameter lists (`set_transform` 24 props, `set_title_style` 16 props, `export` 12 props, `set_grade` 12 props) cannot be shortened without breaking the schema.

### Top 5 Token-Heavy Tools in EditRoom MCP

| Rank | Tool Name | Raw | Minified | Drop | Schema & Parameter Structure |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1,109** | **862** | -22.3% | **24 flat properties** (`clip_id`, `focus_x/y`, `from_focus_x/y`, `reset`, `scale`, `x/x_from/x_move/x_seconds/x_smooth/x_start`, `y/y_from/y_move/y_seconds/y_smooth/y_start`, `zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`) + 3 enums (`["in","in_out","out","off"]`) |
| 2 | `set_effects` | **727** | **251** | -65.5% | **6 properties** (`clip_id` + 5 untyped `object` blocks: `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`); sub-keys & ranges live in prose (`desc_len=931`) |
| 3 | `export` | **520** | **408** | -21.5% | **12 properties** (`codec`, `format`, `height`, `include_audio`, `loudness`, `name`, `quality`, `range_only`, `reframe_x/y`, `shape`, `wait`) + 4 enums + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38.0% | **7 properties** (`clip_ids`, `edit`, `hidden`, `highlight`, `position`, `remove`, `size`); `edit` is an array of `{at, text}` objects (schema depth `3`) |
| 5 | `set_title_style` | **488** | **465** | -4.7% | **16 properties** (`bold`, `clip_id`, `color`, `font`, `outline*`, `shadow*`, `size`, `text`, `x`, `y`), `desc_len=58` — pure parameter skeleton |

Notice the trap in `set_effects`: minification cuts `727 → 251` tokens *only* by stripping the prose that defines nested keys (`green_screen.threshold`, `levels.midtones`, `mask.corners`, `voice_isolation.amount`), leaving untyped `object` stubs. Lazy discovery (`mcp_discover`) keeps all 44 tools folded at **387 tokens (-95.4%)** and returns the untruncated `set_effects` or `set_transform` schema only when needed.

---

## Two-Layer Cost Analysis: Layer 1 Cache Cliffs vs. Layer 2 Media Payloads

### Layer 1: Upfront `tools/list` Tax & Cache-Collapse Dynamics
Alone, EditRoom's `8,502` tokens/turn is moderate, but in the 5-server stack it helps anchor a `99,331`-token Turn-1 floor. Meanwhile, `export(wait=true)` can block up to ~4 minutes while `analyze_media`, `get_transcript`, and `voice_isolation` run background processing on Mac. Any review pause longer than **5 minutes** expires Prompt Caching prefixes—turning the next single-line trim into a full uncached or cache-write prefix charge.

### Layer 2: `tools/call` Payload Snowball in EditRoom
Once editing starts, five EditRoom tools inflate conversation history:
- **`get_project`:** Dumps the full sequence spec, all tracks, and **every clip** (`id`, `track`, `times`, `source`, `grade`, `sound`, `transition`). Repeated checks across multi-track edits replay thousands of JSON tokens every turn.
- **`get_transcript(words=true)`:** Emits **every spoken word with start/end timestamps** for the entire file. Keep `words=false` (sentence/pause level) or filter with `search_media` first.
- **`list_media`:** Returns every asset in the library (`id`, `name`, `kind`, `folder`, `length`, `size`, `fps`, `what it shows`, `whether people talk`, saved `notes`).
- **`look_at_media` & `get_frame`:** `look_at_media` returns up to **12 frames** in a grid; `get_frame` returns a 640px image at the playhead, inflating multimodal history.
- **`set_captions` & `analyze_media`:** Return full caption arrays or scored moment and music beat/bar arrays.

---

## Fair Comparison: 6 MCP Token-Reduction Solutions

| Solution | Layer & Transport | Verified / Reported Savings | Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | **~85%** upfront reduction (Anthropic Engineering) | Zero local proxies; preserves prompt cache boundaries; improves selection accuracy | Vendor-locked to Anthropic API & Claude Code (not Cursor/Codex/Antigravity); transmits full payload for indexing; no Layer 2 cap |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70%–97%** upfront; opt-in `--shrinkfit` (>20k chars) | Rust core (`Apache-2.0`) + Python/TS bindings; supports HTTP/SSE/OAuth; recoverable `--shrinkfit` | Requires compiled Rust/PyO3/napi-rs binaries; no offline session billing or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security (`stdio`, `streamable-http`, `sse`) | High BM25 top-K reduction (bypasses 40/128 caps) | Go binary + Web UI; Tool Poisoning Attack (TPA) quarantine & SARIF scanning | Daemon lifecycle and quarantine approvals add overhead for solo editing; no lossless Layer 2 JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 Isolation (`stdio`, `streamable-http`, `sse`) | Depends on workspace split granularity | Docker/Node.js Web GUI with isolated Workspaces and per-tool toggles | Requires Docker + DB; no automatic per-turn BM25 folding inside an active workspace; upstream maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Layer 2 (`stdio`, Python) | **59.1%** GitHub payloads; **40%–80%+** JSON; **22.6%** MCP result cost | Lossless structural serialization (`__terse_dict__`, `__terse_table__`); stacks under Layer 1 folders | **No Layer 1 `tools/list` folding**; one-time primer overhead; requires a Layer 1 folder for Turn-1 savings |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(author)* | Layer 1 + `16KB` Cap + Audit (`stdio`, Python `>=3.11`) | **95.4%** EditRoom (`44` tools, `8,502 → 387`); **99.6%** 5-server (`99,331 → 387`) | Pure Python stdlib (0 deps, AST-audited 0 network); `<0.2ms` BM25 folding; offline `mcp-audit` & `token-autopsy` | **`stdio`-only** (no Web GUI, HTTP, or OAuth); Python `>=3.11`; hard `16KB` (`16,384 B`) truncation rather than lossless Terse compaction |

---

## Scenario Decision Matrix & 60-Second CLI Audit

| Scenario | Best Choice | Rationale |
| :--- | :--- | :--- |
| **Claude Code / Anthropic API only** | **Anthropic Tool Search (`defer_loading`)** | Native ~85% upfront savings with zero proxies |
| **Multi-client (Cursor + Claude + Codex), zero deps** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Cuts EditRoom (`44` tools, `8,502 → 387`, `-95.4%`) and 5-server stack `99,331 → 387` (`-99.6%`) offline |
| **Mixing local EditRoom with remote HTTP/OAuth MCPs** | **Atlassian Labs `mcp-compressor`** | Supports Streamable HTTP, SSE, OAuth, and `--shrinkfit` |
| **Untrusted third-party creative plugins** | **`mcpproxy-go`** | BM25 lazy loading plus TPA quarantine & SARIF checks |
| **Heavy `get_project` / `get_transcript` JSON replay** | **Layer 1 folder + `Terse`** | Folds schemas to ~387 tokens while compressing Layer 2 JSON 40–80%+ |

Run these three offline commands (zero network calls) to measure your local stack and enable folding:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Frequently Asked Questions (FAQ)

### 1. Why does static minification only cut EditRoom MCP by 20.1%?
EditRoom already omits metadata noise (`$schema`, `title`, `outputSchema`, `annotations`) and uses concise descriptions (`avg_desc=167.1` chars). Most of its `8,502` tokens sit inside wide flat property surfaces (`set_transform` 24 props / `862` minified; `set_title_style` 16 props / `465` minified). Only lazy BM25 folding (`8,502 → 387`, `-95.4%`) eliminates unused schemas from Turn 1.

### 2. Does `hardfence mcp-diet` drop `set_effects` sub-parameters when folding?
No. Static minification strips `set_effects` (`727 → 251`) by deleting prose that documents nested keys inside `green_screen`, `hue_saturation`, `levels`, `mask`, and `voice_isolation`. `mcp-diet`'s `mcp_discover` returns the full schema on demand when editing effects.

### 3. Which EditRoom calls cause the largest Layer 2 token spikes?
`get_project` (full clip/track array), `get_transcript(words=true)` (every word timestamp), `list_media` (all assets and notes), `look_at_media` (up to 12 frames), and `get_frame` (640px PNG). Defaulting to `words=false` and `search_media` keeps sessions lean.

### 4. How much does EditRoom add to a multi-server video workstation?
Alone it costs `8,502` tokens (`44` tools, `193` avg). Inside the 5-server workstation baseline alongside `davinci-resolve` (`39,780`), `libtv` (`38,413`), `chrome-devtools` (`9,165`), and `gbrain` (`3,471`), total upfront load hits **193 tools = 99,331 tok/turn**, folded to **387 tok/turn (-99.6%)**.

### 5. Can I stack `Terse` with `hardfence mcp-diet` on EditRoom?
Yes. `mcp-diet` folds Layer 1 (`tools/list`), while `Terse` losslessly compacts Layer 2 (`tools/call`) JSON arrays under 16KB–50KB, cutting both upfront schema tax and mid-session replay bloat.

---

## Related Benchmarks
- [50 MCP Tools Token Consumption Master Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark Roundup](../roundups/video-mcp-token-benchmark.md)
- [DaVinci Resolve MCP Token Benchmark](../tools/davinci-resolve.md)
- [Jianying / CapCut MCP Token Benchmark](../tools/jianying-capcut.md)
- [Final Cut Pro MCP Token Benchmark](../tools/final-cut-pro.md)
- [All Benchmarks Index](../index.md)
