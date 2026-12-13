[简体中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [Index](../index.md)

# Video & Creative MCP Token Benchmark (12 Servers): 686 Tools, 233,353 Tokens/Turn, and 6 Optimization Tools Compared

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Wiring an AI coding agent directly into a non-linear editor (NLE), motion-graphics compositor, 3D scene graph, or node-based AI generator via the Model Context Protocol (MCP) changes how creative automation pipelines work. Instead of copy-pasting ExtendScript snippets or Python console commands by hand, an agent in Claude Code, Cursor, Codex CLI, or Antigravity can inspect timelines, conform clips, adjust DaVinci Resolve color nodes, trigger ComfyUI workflows, manipulate Blender/Unity/Unreal scenes, and export deliverables inside a single loop.

Then you inspect your API usage dashboard. On a real macOS video production workstation running five resident MCP servers, every new session consumes **99,331 input tokens on Turn 1**—before you even type `"hi"`. Add a local ComfyUI bridge (`comfy-mcp`, `39` tools ≈ `19,341` tokens/turn), and the cold-start baseline climbs to **118,672 tokens (>118,000 tokens/turn)**. Scaling out across all **12 Video & Creative MCP servers** audited in our [50-Server Master Benchmark](./50-mcp-token-benchmark.md), the combined catalog spans **686 upstream tools** and **233,353 raw schema tokens per turn** (**123,668 tokens** even after JSON minification).

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its verified strengths, honest tradeoffs, and primary repository or documentation links. `hardfence`'s own limitations—`stdio`-only transport, no Web GUI or remote HTTP/OAuth proxy, Python `>=3.11` requirement, and hard `16KB` response truncation—are documented equally transparently, and all local benchmark figures can be reproduced offline via `uvx hardfence mcp-audit`.

---

## Methodology & Data Provenance

All token metrics in this roundup are computed deterministically with `hardfence`'s `estimate_tokens()` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Of the 12 Video & Creative MCP servers audited here:

- **9 servers (Local Workstation Probe / `local_measured`)** were captured directly via live local `stdio` probes (`mcp_probe.probe_server`) or Antigravity workstation MCP schema caches (local filesystem prefixes redacted).
- **3 servers (Public Repo Schema Extraction / `public_repo_extracted`)**—[`unity`](../tools/unity.md), [`unreal-engine`](../tools/unreal-engine.md), and [`jianying-capcut`](../tools/jianying-capcut.md)—were extracted directly from pinned upstream GitHub commits.

---

## The Real Workstation Baseline: 5 Resident Servers (99,331 → 387 Tokens/Turn)

In real production, a creative workstation rarely mounts an NLE bridge alone. It runs alongside a generative storyboard canvas, a timeline helper, browser inspection for publishing checks, and a persistent project knowledge base:

| MCP Server | Source Tier | Role in Creative Pipeline | Tools | Raw Tokens / Turn | Avg / Tool | Minified | Folded (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Local Probe | NLE timeline, Color page, Media Pool, Deliver | 37 | 39,780 | 1,075 | 3,411 | 387 (-99.0%) |
| [`libtv`](../tools/libtv.md) | Local Probe | Generative video/image canvas & storyboards | 70 | 38,413 | 549 | 23,787 | 387 (-99.0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Local Probe | Browser inspection & publishing verification | 33 | 9,165 | 278 | 6,073 | 387 (-95.8%) |
| [`editroom`](../tools/editroom.md) | Local Probe | Timeline cut assembly, captions & audio helpers | 44 | 8,502 | 193 | 6,792 | 387 (-95.4%) |
| [`gbrain`](../tools/gbrain.md) | Local Probe | Project knowledge base & script memory | 9 | 3,471 | 386 | 3,095 | 387 (-88.9%) |
| **5-Server Resident Subtotal** | **Local Probe** | **Standard production stack** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** |
| *(Optional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Local Probe | Local ComfyUI node workflow execution | +39 | ≈ +19,341 | 496 | +3,909 | Included in 387 |
| **6-Server Expanded Total** | **Local Probe** | **Full local NLE + node generation stack** | **232** | **118,672 (>118k)** | **512** | **47,067** | **387 (-99.7%)** |

*(Telemetry note on [`comfy-mcp`](../tools/comfy-mcp.md): the canonical baseline is `39` tools ≈ `19,341` tok/turn; a live stdio probe against local `comfy_mcp` v0.10.0 yields `39` tools = `17,510` raw tokens.)*

---

## Complete 12-Server Video & Creative MCP Benchmark

Extending from that 5-server workstation to all **12 Video, NLE, 3D, Game Engine & Design MCP servers** yields **686 tools** and **233,353 raw tokens/turn**:

| Rank | Server (`slug`) | Source Tier | Tools | Raw Tokens | Avg / Tool | Minified | Folded | Reduction | Top Heavy Tools (Raw Tokens) & Mode Caveats |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | Local Probe | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | `timeline` (6,142); `resolve_control` (3,342); `media_analysis` (3,036) |
| 2 | [`libtv`](../tools/libtv.md) | Local Probe | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | `ask_followup_questions` (2,049); `export_video` (1,994); `update_node` (1,740) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | Local Probe | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | `build_brand_spot_from_mogrt_and_assets` (1,272); `assemble_product_spot` (1,140). *`PREMIERE_MCP_TOOLSET=full` (283) vs default 5-tool search mode (839 raw tok).* |
| 4 | [`unity`](../tools/unity.md) | Repo Extract | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | `manage_physics` (2,332); `manage_ui` (2,081); `manage_graphics` (1,928) |
| 5 | [`after-effects`](../tools/after-effects.md) | Local Probe | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | `animate-to-audio` (1,634); `animate-from-data` (1,592); `populate-template` (1,355). *Measured `a-y-ibrahim/after-effects-mcp@1.13.0` (57 tools); `Dakkshin/after-effects-mcp` registers 13 tools.* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | Local Probe | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Canonical 19,341 tok; local v0.10.0 live probe 17,510 tok.* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | Repo Extract | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | `set_blueprint_variable_properties` (1,888); `add_node` (1,277); `set_node_property` (1,209) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | Local Probe | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | `edit` (4,798); `inspect` (587); `gen` (386) |
| 9 | [`editroom`](../tools/editroom.md) | Local Probe | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | `set_transform` (1,109); `set_effects` (727); `export` (520) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | Repo Extract | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | `add_text_segment` (1,434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 11 | [`blender`](../tools/blender.md) | Local Probe | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 12 | [`figma`](../tools/figma.md) | Local Probe | 2 | 1,141 | 570 | 541 | 387 | 66.1% | `download_figma_images` (803); `get_figma_data` (338) |
| **—** | **Total (12 Servers)** | **9 Local / 3 Repo** | **686** | **233,353** | **340** | **123,668** | **387 / proxy** | **—** | **Top 3 alone (`davinci-resolve`, `libtv`, `premiere-pro`) = 116,235 tok (49.8%)** |

### Four Architectural Patterns Revealed by the Creative Data

1. **Monolithic mega-tools hide inside compact server counts:** [`final-cut-pro`](../tools/final-cut-pro.md) exposes only 15 tools, yet its single `edit` tool swallows **4,798 tokens** (`52.3%` of the server's entire budget). Similarly, [`davinci-resolve`](../tools/davinci-resolve.md) (`37` tools, `39,780` tok/turn)'s `timeline` tool weighs **6,142 tokens**—the single heaviest tool definition across all 50 audited servers—driven by verbose SMPTE safety warnings and nested sub-command documentation (which shrinks to `96` tokens when minified).
2. **Full-toolset vs. search-facade divergence:** [`premiere-pro`](../tools/premiere-pro.md) (`hetpatel-11/Adobe_Premiere_Pro_MCP`) explodes to **283 tools (`38,042` tokens)** in `PREMIERE_MCP_TOOLSET=full` mode—7× Cursor's 40-tool limit—whereas its default search facade exposes 5 meta-tools (`839` tokens). [`after-effects`](../tools/after-effects.md) shows a parallel split between the feature-rich npm package `after-effects-mcp@1.13.0` (`57` tools, `22,250` tokens) and the leaner 13-tool `Dakkshin/after-effects-mcp` server.
3. **Engine bridges replicate editor inspectors in JSON:** [`unity`](../tools/unity.md) (`32,856` tokens) and [`unreal-engine`](../tools/unreal-engine.md) (`11,588` tokens) expose physics, UI, graphics, camera, and Blueprint property schemas that resist minification (`unity` retains `22,309` tokens even after stripping prose).
4. **Even lightweight bridges belong in a multiplexed stack:** [`figma`](../tools/figma.md) (`2` tools, `1,141` tokens) and [`blender`](../tools/blender.md) (`26` tools, `5,551` tokens) look modest alone, yet once you connect Resolve + LibTV + EditRoom + Blender + Figma together, raw Turn-1 overhead exceeds `93,000+` tokens unless folded behind a single discovery microkernel.

---

## Why Video & Creative MCP Bills Explode: Layer 1 vs. Layer 2

### Layer 1: Upfront Schema Tax & Cache-Miss Cliffs

Standard MCP clients inject the entire `tools/list` array into the system prefix. Teams often assume **Prompt Caching** neutralizes this tax, yet video and 3D pipelines invalidate prompt caches continuously:

- **5-minute TTL expirations during renders and RAM previews:** Pausing for 6 minutes to watch a DaVinci Resolve ProRes export, inspect color scopes, or wait for a ComfyUI sampler or Blender Cycles render expires the prompt cache—turning your next one-line prompt into another full **99,331-token cache write**.
- **Parallel subagents and host restarts:** Spawning a review subagent or restarting an NLE bridge re-pays cold-start input rates on every upstream tool schema.
- **Attention dilution and client caps:** Mounting `premiere-pro` (`283` tools) or `libtv` (`70` tools) breaches Cursor's 40-tool ceiling and dilutes tool selection across dozens of unused animation or physics parameters.

### Layer 2: Runtime Response Snowball (`tools/call`)

Once editing starts, **Layer 2** compounds the bill. Video timelines and 3D scene graphs are deeply nested arrays of objects:
- Calling timeline inspection tools returns hundreds of clip structs with source file paths, frame offsets, track indices, and transition metadata.
- Inspecting an After Effects comp dumps layer trees, transform matrices, expressions, and keyframe arrays.
- Listing Unity/Unreal scene hierarchies or ComfyUI node graphs appends tens of kilobytes of repetitive JSON keys that are **replayed on every subsequent turn** until compaction runs.

---

## 6 MCP Token-Reduction Tools Compared

| Solution | Primary Target | Client Support | Verified Savings | Runtime & Setup | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | **~85%** upfront ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Built-in (`defer_loading: true`), 0 extra processes (Proprietary) | Locked to Claude API & Claude Code; does not transfer to Cursor, Codex CLI, or Antigravity; no Layer 2 response compression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in `--shrinkfit` | Any MCP client (`stdio`, `streamable-http`, `sse`, OAuth) | **70%–97%** upfront schema reduction | Compiled Rust core + Python (`mcp-compressor==0.40.3`) / TS bindings (Apache-2.0) | Relies on native Rust/PyO3/napi-rs binaries; no offline non-MCP session billing autopsy or cache-collapse forensics. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client (`stdio`, HTTP/SSE) | High upfront reduction via BM25; bypasses 40/128 caps | Compiled Go daemon + Web UI + macOS tray (MIT) | Daemon + TPA quarantine approval adds operational weight for single-user creative workstations; no lossless Layer 2 JSON compression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Workspace Isolation | Any MCP client (`stdio`, HTTP/SSE) | Depends on manual workspace split | Docker Compose + Node.js + DB + Web GUI (MIT) | Tools inside an active `"Video Production"` workspace still load in full unless paired with lazy search; upstream README notes maintenance delays. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any `stdio` MCP client | **59.1%** on GitHub payloads; **40%–80%+** verbose JSON; **22.6%** MCP result cost (0.71% full session bill) | Python `terse-mcp==0.52.2` transparent proxy via lossless `__terse_dict__` + `__terse_table__` (MIT) | Does not fold `tools/list` schemas (99,331-token baseline stays intact alone); adds a one-time format primer; requires stacking with a Layer 1 folder. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `16KB` cap + Audit | Any `stdio` MCP client | **99.6%** on 5-server stack (`99,331 → 387`); **98.62%** on 93-tool demo | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turn) + `token-autopsy`; pure Python `>=3.11` stdlib, 0 deps, AST zero-network (MIT; PyPI `hardfence v1.1.3`) | `stdio`-only today (no Web GUI, no remote HTTP/OAuth proxy); requires Python `>=3.11`; hard `16KB` (`16,384 B`) truncation rather than lossless JSON re-encoding. |

Documentation references: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-Second CLI Audit & Decision Matrix

Measure your creative workstation offline with zero network calls before modifying configs:

```bash
# Inspect live Turn-1 schema overhead per NLE/3D/AIGC server
uvx hardfence mcp-audit

# Attribute 7 days of historical session burn (cache collapses vs Layer 2 timeline dumps)
uvx hardfence autopsy --days 7
```

- **Use Anthropic Tool Search (`defer_loading: true`)** if you stay 100% inside Claude Code / Anthropic Messages API and want zero local processes.
- **Use Atlassian Labs `mcp-compressor`** if you bridge both local `stdio` NLE tools and remote Streamable HTTP / OAuth creative gateways across multiple IDEs.
- **Use `mcpproxy-go`** if you install unvetted community creative MCPs and want BM25 discovery plus Tool Poisoning Attack (TPA) quarantine.
- **Use MetaMCP** if you want a visual Web UI to separate `"Video Editing"` from `"Backend Coding"` workspaces.
- **Add Terse** underneath a Layer 1 folder when long edits return multi-kilobyte JSON arrays of clips, keyframes, or scene objects under `16KB–50KB` that you cannot afford to truncate.
- **Use `hardfence` (`mcp-diet` + `token-autopsy`)** if you run a local `stdio` creative stack (`davinci-resolve`, `libtv`, `comfy-mcp`, `editroom`, `premiere-pro`, `blender`) and want a zero-dependency Python stdlib proxy collapsing `99,331 → 387` tokens/turn plus offline cache-collapse diagnostics.

---

## Frequently Asked Questions (FAQ)

### 1. Why do DaVinci Resolve, Premiere Pro, and After Effects MCP servers consume so many tokens?
Video and 3D servers expose large API surfaces (`37–283` tools) with deeply nested JSON Schemas for SMPTE timecodes, track indices, LUT/CDL color parameters, keyframes, and render codecs. Single monolithic tools like [`davinci-resolve`](../tools/davinci-resolve.md) (`37` tools, `39,780` tok/turn; `timeline` `6,142` tokens) and [`final-cut-pro`](../tools/final-cut-pro.md)'s `edit` (`4,798` tokens) carry thousands of tokens of safety instructions and enum values on Turn 1.

### 2. Why did `premiere-pro` hit 283 tools when its README mentions 5 tools?
`hetpatel-11/Adobe_Premiere_Pro_MCP` ships two modes: a default search facade exposing `5` meta-tools (`839` raw tokens), and `PREMIERE_MCP_TOOLSET=full` exposing all **283 concrete tools (`38,042` tokens)**. Always check which mode your `.mcp.json` passes before assuming low schema overhead.

### 3. Does Prompt Caching eliminate the 99,331-token workstation cost?
No. Waiting 6 minutes for a Resolve export, ComfyUI sampler, or Cycles render crosses the standard 5-minute cache TTL, forcing a full uncached write on the next prompt. Parallel subagents and host restarts trigger the same cold-start penalty.

### 4. Can I combine `hardfence mcp-diet` with `Terse` on video MCPs?
Yes, when needed for Layer 2. `mcp-diet` eliminates Layer 1 schema bloat (`99,331 → 387` tokens/turn) and caps runaway responses at `16KB` (`16,384 B`) with pagination hints, while `Terse` losslessly compresses repetitive JSON object arrays (`40%–80%+`) inside `tools/call` payloads.

### 5. Where can I inspect the single-tool breakdowns and full 50-server data?
Follow the individual links in the table above—such as [`davinci-resolve`](../tools/davinci-resolve.md), [`libtv`](../tools/libtv.md), [`premiere-pro`](../tools/premiere-pro.md), [`unity`](../tools/unity.md), and [`comfy-mcp`](../tools/comfy-mcp.md)—or return to the [50-Server Master Benchmark](./50-mcp-token-benchmark.md) and [English Benchmark Index](../index.md).
