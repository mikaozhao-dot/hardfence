# Blender MCP (`blender-mcp`) Token Consumption Benchmark: 26 Official Tools, RST Docs Bloat & 93.0% Folding

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/blender.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md) | [Video & Creative Roundup](../roundups/video-mcp-token-benchmark.md) | [Benchmark Index](../index.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links; `hardfence`'s own limitations (`stdio`-only, Python 3.11+ requirement, hard `16KB` truncation instead of lossless JSON re-encoding) are stated explicitly, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

When creative engineers hear "Blender MCP," many think of third-party marketplace plugins for Polyhaven textures or Sketchfab models. Probing **Blender Lab's official `blender-mcp`** extension (`ant.dir.gh.blender.blender-mcp`) reveals a completely different, engineering-focused **26-tool architecture** consuming **5,551 raw tokens per turn** (**214 tokens/tool**).

Surprisingly, Blender's biggest upfront token hog is not 3D geometry parameters at all: **31.8% (`1,767` tokens)** comes from just **three bundled RST documentation tools** (`get_python_api_docs`, `search_manual_docs`, `search_api_docs`), compounded by Pydantic `title`/`outputSchema`/`annotations` metadata noise and interactive-vs-CLI dual tool pairs. Folding those 26 tools via `hardfence mcp-diet` drops Turn-1 load to **387 tokens/turn (-93.0%)**.

---

## Measurement Provenance & Headline Metrics

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Data Source Tier** | **Local Workstation Probe** (`local_measured`) | Live `stdio` `tools/list` probe via `mcp_probe.probe_server` |
| **Evidence Reference** | Claude Desktop Extension `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), ext `v1.0.1` / pkg `v1.0.0`, `GPL-3.0-or-later`) | Formula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Exposed Tools** | **26** | Interactive + `--background` CLI `bpy`, RST docs, `.blend` diagnostics, scene/viewport |
| **Raw Schema Cost (Layer 1)** | **5,551 tokens / turn** | `1,767` tokens (`31.8%`) from 3 RST doc tools alone |
| **Average Tokens / Tool** | **214 tokens** | Skewed by `get_python_api_docs` (806) and FastMCP metadata |
| **Minified Schema Cost** | **1,982 tokens / turn** (`-64.3%`) | Strips `title`, `outputSchema`, `annotations`, and long RST prose |
| **Folded Cost (`hardfence mcp-diet`)** | **387 tokens / turn** (`-93.0%`) | Fixed `mcp_discover` + `mcp_invoke` micro-kernel |
| **Diagnosed Bloat Tags** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `56` `title` fields; `24/26` `outputSchema`; `26/26` `annotations`; 22-item `area_ui_type` enum |

> **Ecosystem Scope Note:** This benchmark measures **Blender Lab's official `blender-mcp`** (`https://projects.blender.org/lab/blender_mcp`), whose 26 verified tools contain **zero** Polyhaven, Sketchfab, Hyper3D Rodin, or Hunyuan3D integrations. The separate community fork `ahujasid/blender-mcp` exposes marketplace asset tools on a different schema surface and is not conflated with this 26-tool official measurement.

---

## Architecture Breakdown: 26 Tools, Dual CLI Pairs & Metadata Bloat

Blender Lab's `blender-mcp` organizes 26 tools across six groups:

1. **Python Execution (2):** `execute_blender_code` (live interactive Blender addon `bpy` with `result` dict) and `execute_blender_code_for_cli` (`blender --background <blend_file>`).
2. **Bundled RST Docs (3):** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Blend-File Diagnostics — Interactive + `*_for_cli` Dual Pairs (10):** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 `*_for_cli` mirrors.
4. **Scene Graph Inspection (2):** `get_objects_summary`, `get_object_detail_summary`.
5. **Viewport Screenshots, Layout & Renders (5):** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **Workspace Navigation (4):** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### Top 5 Token-Heavy Tools in Blender Lab `blender-mcp`

| Rank | Tool Name | Raw | Minified | Drop | Why It Bloats |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90.1% | `2,459`-char docstring covering `*` / `X.*` discovery and 6 response `kind` variants (`exact` 32 KB cutoff, `namespace`, `definition`, `partial`, `suggestions`, `missing`) + `outputSchema` & `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76.5% | `1,065`-char docstring covering whitespace tokenization, stop-word dropping, `context`, and `index` widening over bundled manual RSTs + `outputSchema` & `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76.3% | `1,074`-char docstring mirroring `search_manual_docs` over bundled Python API RSTs + `outputSchema` & `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33.9% | **22-item `area_ui_type` enum** (`VIEW_3D` through `PREFERENCES`) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71.0% | `345`-char docstring for `bpy`, `result` dict, and background rejection + `outputSchema` + `annotations` (`destructiveHint: true`) |

Together, three structural drivers explain the `5,551 → 1,982` (`-64.3%`) minification drop: RST search guides (`1,767` tokens = `31.8%`), FastMCP metadata (`56` `title` keys, `24/26` `outputSchema`, `26/26` `annotations`), and six interactive/`*_for_cli` dual pairs.

---

## Two-Layer Cost Analysis: Multi-Server Stacking & Layer 2 Scene/Image Dumps

### Layer 1: Multi-Server Context Pressure & Render Cache Collapses
Pairing Blender (`5,551`) with [`comfy-mcp`](../tools/comfy-mcp.md) (`39` tools ≈ `19,341` tok/turn locked baseline; `17,510` live v0.10.0) already tops `24,800` tokens/turn; alongside our 5-server workstation baseline (**193 tools = 99,331 → 387 tok/turn, `-99.6%`**: `davinci-resolve` 37/39,780; `libtv` 70/38,413; `chrome-devtools` 33/9,165; `editroom` 44/8,502; `gbrain` 9/3,471), upfront schemas exceed `104,000` tokens. Cycles/EEVEE viewport renders (`render_viewport_to_path`) and background `.blend` runs routinely exceed the **5-minute Prompt Cache TTL**, triggering full cache-write reloads.

### Layer 2: `tools/call` Payload Snowball in `blender-mcp`
- **`get_objects_summary` & `get_object_detail_summary`:** Large scenes dump full collection trees, transforms, modifiers, constraints, and material/data-block references.
- **`get_screenshot_of_area_as_image` & `get_screenshot_of_window_as_image`:** Both default `size_limit_in_bytes=0`, injecting full base64 PNG payloads into history. Prefer `render_thumbnail_to_path` or `get_screenshot_of_window_as_json` between lookdev iterations.
- **`get_python_api_docs` & `search_*_docs`:** Return up to **32 KB** RST text + `examples` (`{path, content}`), or `max_results=20` widened via `index`.
- **`execute_blender_code`:** Unbounded `result` dicts from `bpy` queries replay on every subsequent turn.

---

## Fair Comparison: 6 MCP Token-Reduction Solutions

| Solution | Layer & Transport | Verified / Reported Savings | Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | **~85%** upfront reduction (Anthropic Engineering) | Zero local proxies; preserves prompt cache boundaries; improves selection accuracy | Vendor-locked to Anthropic API & Claude Code (not Cursor/Codex/Antigravity); transmits full payload for indexing; no Layer 2 cap |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70%–97%** upfront; opt-in `--shrinkfit` (>20k chars) | Rust core (`Apache-2.0`) + Python/TS bindings; supports HTTP/SSE/OAuth; recoverable `--shrinkfit` | Requires compiled Rust/PyO3/napi-rs binaries; no offline session billing or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security (`stdio`, `streamable-http`, `sse`) | High BM25 top-K reduction (bypasses 40/128 caps) | Go binary + Web UI; Tool Poisoning Attack (TPA) quarantine & SARIF scanning | Daemon lifecycle and quarantine approvals add overhead for solo Blender scripting; no lossless Layer 2 JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 Isolation (`stdio`, `streamable-http`, `sse`) | Depends on workspace split granularity | Docker/Node.js Web GUI with isolated Workspaces and per-tool toggles | Requires Docker + DB; no automatic per-turn BM25 folding inside an active workspace; upstream maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Layer 2 (`stdio`, Python) | **59.1%** GitHub payloads; **40%–80%+** JSON; **22.6%** MCP result cost | Lossless structural serialization (`__terse_dict__`, `__terse_table__`); stacks under Layer 1 folders | **No Layer 1 `tools/list` folding**; one-time primer overhead; requires a Layer 1 folder for Turn-1 savings |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(author)* | Layer 1 + `16KB` Cap + Audit (`stdio`, Python `>=3.11`) | **93.0%** Blender (`5,551 → 387`); **99.6%** 5-server (`99,331 → 387`) | Pure Python stdlib (0 deps, AST-audited 0 network); `<0.2ms` BM25 folding; `16KB` cap guards 32 KB RST/scene dumps; offline forensics | **`stdio`-only** (no Web GUI, HTTP, or OAuth); Python `>=3.11`; hard `16KB` (`16,384 B`) truncation rather than lossless Terse compaction |

---

## Scenario Decision Matrix & 60-Second CLI Audit

| Scenario | Best Choice | Rationale |
| :--- | :--- | :--- |
| **Claude Desktop / Claude Code only** | **Anthropic Tool Search (`defer_loading`)** | Native ~85% upfront savings with zero local proxies |
| **Multi-client 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Cuts `blender-mcp` `5,551 → 387` (`-93.0%`), pairs with `comfy-mcp` (`39` tools, `19,341 → 387`), caps giant RST/scene dumps at `16KB` |
| **Hybrid Blender + remote HTTP/OAuth APIs** | **Atlassian Labs `mcp-compressor`** | Supports Streamable HTTP, SSE, OAuth, and `--shrinkfit` |
| **Untrusted community 3D/engine MCPs** | **`mcpproxy-go`** | BM25 lazy loading plus TPA quarantine & SARIF checks |
| **Inspecting large `get_objects_summary` JSON losslessly** | **Layer 1 folder + `Terse`** | Folds schemas while compressing collection/object JSON 40–80%+ |

Run these three offline commands (zero network calls) to audit your Blender stack and enable folding:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Frequently Asked Questions (FAQ)

### 1. Why didn't this benchmark measure Polyhaven, Sketchfab, or Hyper3D Rodin tools in Blender MCP?
Because the locally probed official **Blender Lab `blender-mcp`** extension (`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`) exposes **26 tools** for `bpy` execution, bundled RST docs, `.blend` diagnostics, scene summaries, screenshots/renders, and workspace jumps—with **zero** marketplace tools. Those integrations belong to the separate community fork `ahujasid/blender-mcp`.

### 2. Why do three documentation tools consume 31.8% of Blender MCP's upfront tokens?
`get_python_api_docs` (`806`), `search_manual_docs` (`481`), and `search_api_docs` (`480`) embed search-syntax guides, stop-word lists, and six-way response schemas (`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) inside docstrings alongside `outputSchema` and `annotations` (`1,767 / 5,551 = 31.8%`).

### 3. Why does `blender-mcp` have `*_for_cli` duplicates for six tools?
Interactive tools (`execute_blender_code` and five `get_blendfile_summary_*` tools) talk to a running Blender addon, while `*_for_cli` mirrors take `blend_file` and run `blender --background`. Duplicating them lifts the catalog to 26 tools and repeats Pydantic metadata across every pair.

### 4. Which Blender MCP calls cause the biggest Layer 2 runtime token bloat?
`get_objects_summary` (collection tree), `get_object_detail_summary` (modifiers/constraints/materials), `get_python_api_docs` (up to `32 KB` RST + examples), `search_*_docs` (`max_results=20`, `index` widening), and `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` with `size_limit_in_bytes=0`.

### 5. Can `hardfence mcp-diet` preserve Blender's 22-item `area_ui_type` enum?
Yes. At rest, `mcp-diet` folds all 26 tools from `5,551` to `387` tokens/turn (`-93.0%`). Querying `mcp_discover("screenshot area")` returns `get_screenshot_of_area_as_image` with all 22 `area_ui_type` enum values (`VIEW_3D` through `PREFERENCES`) on demand.

---

## Related Benchmarks
- [50 MCP Tools Token Consumption Master Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark Roundup](../roundups/video-mcp-token-benchmark.md)
- [ComfyUI MCP (`comfy-mcp`) Token Benchmark](../tools/comfy-mcp.md)
- [Unity MCP Token Benchmark](../tools/unity.md)
- [Unreal Engine MCP Token Benchmark](../tools/unreal-engine.md)
- [All Benchmarks Index](../index.md)
