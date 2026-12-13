[简体中文](../../zh-CN/tools/after-effects.md) | [Video & Creative Roundup](../roundups/video-mcp-token-benchmark.md) | [50-MCP Benchmark](../roundups/50-mcp-token-benchmark.md) | [Benchmark Index](../index.md)

# Adobe After Effects MCP Token Benchmark: 57 Tools, 22,250 Tokens, and Why Keyframe Schemas Resist Minification

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). All numbers below come from reproducible local `tools/list` probing. `hardfence` has real tradeoffs (`stdio`-only, Python >=3.11 required, no Web GUI or HTTP/OAuth proxy, and hard `16KB` output truncation rather than lossless JSON serialization), and all six alternatives are evaluated fairly.

Automating **Adobe After Effects** via the Model Context Protocol (MCP) lets an AI agent build compositions, bind data-driven templates, sculpt Bezier easing curves, and launch headless `aerender` jobs. Yet After Effects exposes one of the densest structural schemas in creative tooling: across 57 tools, `after-effects-mcp@1.13.0` burns **22,250 tokens per turn**—and stripping prose barely shrinks it.

**Measurement Provenance:** `Local Workstation Probe` — captured via live stdio probing (`mcp_probe.probe_server` running `npx -y after-effects-mcp@1.13.0`) using `hardfence`'s deterministic token estimator (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Executive Metrics & Workstation Context

| Metric | Value | Notes |
| :--- | :---: | :--- |
| **Measurement Source** | **Local Workstation Probe** | Live local stdio `tools/list` capture |
| **Evidence Reference** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) |
| **Exposed Tools** | **57** | Compare `Dakkshin/after-effects-mcp` (1,003★): 13 `server.tool()` defs in `src/index.ts` |
| **Raw Schema Tokens / Turn** | **22,250** | Exceeds Cursor's 40-tool ceiling |
| **Average Tokens / Tool** | **390** | Driven by Bezier easing, audio, and template schemas |
| **Minified Schema Tokens** | **16,355** (−26.5%) | `keyframeOptions` schemas resist description stripping |
| **Folded Tokens (`hardfence mcp-diet`)** | **387** | Consolidated into `mcp_discover` + `mcp_invoke` |
| **Upfront Schema Reduction** | **98.3%** | `22,250 → 387` tokens/turn |
| **Bloat Diagnosis Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Replicated `keyframeOptions` unions & template binding specs |

On our reference 5-server production workstation—`davinci-resolve` (`37` tools / `39,780` tok/turn), `libtv` (`70` tools / `38,413` tok/turn), `chrome-devtools` (`33` tools / `9,165` tok/turn), `editroom` (`44` tools / `8,502` tok/turn), and `gbrain` (`9` tools / `3,471` tok/turn)—those **193 tools consume 99,331 tok/turn**, folded by `hardfence mcp-diet` to **387 tok/turn (-99.6%)**. Layering `comfy-mcp` (**39 tools ≈ 19,341 tok/turn**, or `17,510` on a local `v0.10.0` probe) and `after-effects` (`+22,250` tok/turn) drives Turn-1 overhead past **140,000 tokens**.

---

## Architecture & Why `22,250 → 16,355` Hits a Minification Wall

Inspecting the 3,024-line `after-effects-mcp@1.13.0` schema snapshot reveals its IPC architecture and why prose minification stalls:

1. **CEP Bridge Panel + Shared Bridge Folder + `aerender` Queue:** `check-bridge` verifies the AE MCP Bridge CEP panel and a *shared bridge folder* for file-based ExtendScript IPC. `execute-script` wraps arbitrary ExtendScript (`app`, `app.project`) in `app.beginUndoGroup`, while `run-script` and `get-results` handle read-only inspection. For rendering, `start-render` blocks the After Effects UI, whereas `render-aerender` saves the `.aep` (`saveFirst: true`) and spawns a headless `aerender` worker tracked by PID via `render-status`.
2. **Why `keyframeOptions` Resists Minification (−26.5% Total, <15% on Keyframe Tools):** `set-effect-property` (`1,303 → 1,115`, **−14.4%**) and `set-effect-keyframe` (`1,261 → 1,074`, **−14.8%**) embed nested temporal and spatial Bezier **`keyframeOptions`** schemas: `easyEase`, `easyEaseInfluence` (`0.1–100`), `interpolationIn`/`interpolationOut` (`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier`, and `easeIn`/`easeOut` **`anyOf`** unions (single `{speed, influence}` object or per-dimension array `[{speed, influence}]`). Structural JSON Schema keywords and numeric bounds cannot be stripped by description minifiers. `animate-to-audio` (`1,634` / `1,108`) and `animate-from-data` (`1,592` / `1,114`) replicate `keyframeOptions` alongside normalization options (`outputMin`, `outputMax`, `curve`, `smoothingWindow`, `peakDecaySeconds`). Like [Premiere Pro MCP](../tools/premiere-pro.md), `analyze-audio-waveform` and `animate-to-audio` read WAV natively and shell out to `ffmpeg` (`AE_FFMPEG_PATH`) for MP3/M4A/AAC or video tracks.
3. **500-Row Data Binding & Package Divergence:** `populate-template` (`1,355` / `582`) binds up to `500` `rows` across nested precompositions via recursive `path` arrays and shares Arabic/RTL auto-detection (`direction: auto|rtl|ltr`) with `create-text-layer` and `localize-comp` (`819` raw). Note the ecosystem split: `Dakkshin/after-effects-mcp` (1,003★ on GitHub) defines **13** `server.tool()` entries in `src/index.ts`, whereas npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) exposes **57** tools.

### Top 5 Heaviest Tools (`after-effects-mcp@1.13.0`)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Drop | Structural Driver |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1,634** | **1,108** | −32.2% | Audio band/smoothing params + replicated `keyframeOptions` |
| 2 | `animate-from-data` | **1,592** | **1,114** | −30.0% | Data-array normalization + `keyframeOptions` `anyOf` union |
| 3 | `populate-template` | **1,355** | **582** | −57.0% | Recursive precomp `path` bindings, 500-row batching, RTL options |
| 4 | `set-effect-property` | **1,303** | **1,115** | **−14.4%** | Temporal & spatial Bezier `keyframeOptions` tree |
| 5 | `set-effect-keyframe` | **1,261** | **1,074** | **−14.8%** | Identical `keyframeOptions` + effect matchName specs |

---

## Layer 1 (`tools/list`) vs. Layer 2 (`tools/call`) Cost Analysis

- **Layer 1 (`22,250 → 16,355` minified):** Because minification hits a `16,355`-token floor, only lazy discovery eliminates Turn-1 waste. `hardfence mcp-diet` folds all 57 tools into **`387` tokens/turn (−98.3%)**, loading `set-effect-property` (`1,115` minified) only when `mcp_discover` requests it—preventing `22,250`-token (or `100k+`) cache-write penalties whenever RAM previews or `aerender` runs exceed 5-minute prompt-cache TTLs.
- **Layer 2 (`tools/call`):** AE suffers dual runtime bloat: huge DOM/effect JSON (`list-available-effects` defaults to `maxResults: 5000`, ceiling `20000`; `list-project-items` up to `2000`; `list-layer-effects` `maxDepth: 8`; `inspect-layer` up to `500` keyframes/property) plus multimodal image injections (`see-frame` up to `4096px`, `contact-sheet` up to `64` frames, `match-reference` diff maps).

---

## 6 MCP Token-Reduction Solutions Compared

| Solution | Primary Layer | Transports / Clients | Mechanism & Savings | Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 | Claude API & Claude Code only | Server-side regex/BM25; **~85%** upfront savings | Zero local proxy; preserves Claude cache prefix | Locked to Anthropic; unavailable in Cursor/Codex/Antigravity; no Layer 2 compression |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 | Any MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust core (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70%–97%** savings | Remote HTTP/SSE/OAuth + `stdio`; tunable compression | Compiled Rust/PyO3/napi-rs native binaries; no offline session billing forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security | Any MCP (`stdio`, HTTP, SSE) | Go daemon + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Tool Poisoning Attack (TPA) quarantine & SARIF scans; clears 40/128 limits | Heavier daemon/Web UI setup for solo motion designers; no lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 Isolation | Any MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI namespace/workspace split | Visual separation of `"Motion"` vs. `"Dev"` stacks | No automatic per-turn folding inside an active workspace; upstream maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** | Any `stdio` client | Lossless structural JSON (`__terse_dict__` + `__terse_table__`); **59.1%** GitHub / **40%–80%+** verbose JSON | Losslessly shrinks `list-available-effects` & `inspect-comp` JSON arrays | **0%** Layer 1 schema reduction; adds small primer; requires Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *author*) | Layer 1 + `16KB` Cap + Audit | Any `stdio` client | Pure Python >=3.11 stdlib `<0.2ms` BM25 (`387` tok/turn) + `16KB` (`16,384 B`) rail + `token-autopsy`; **98.3%** on AE (**99.6%** 5-server) | Zero external deps; AST-verified 0 network imports; pairs folding with cache forensics | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires **Python >=3.11**; hard `16KB` truncation rather than lossless JSON serialization |

---

## 60-Second Self-Audit & Decision Matrix

```bash
# 1. Audit live stdio schemas offline (keep After Effects + Bridge panel open)
uvx hardfence mcp-audit

# 2. Check 7 days of agent logs for cache collapses and oversized tool replies
uvx hardfence autopsy --days 7
```

| After Effects Workflow | Recommended Setup | Why |
| :--- | :--- | :--- |
| **Claude Code only + light `Dakkshin` 13-tool server** | Anthropic `defer_loading: true` | Zero local middleware needed |
| **Multi-client motion workstation (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/turn) | Zero-dep `stdio` folding across all creative servers + `16KB` cap |
| **Heavy `populate-template` / `inspect-comp` JSON inspection** | Layer 1 folder + **Terse** stacked | Cuts Turn-1 `keyframeOptions` tax and shrinks JSON arrays losslessly |
| **Remote HTTP/OAuth or untrusted community plugins** | `mcp-compressor` or `mcpproxy-go` | Remote auth transport or TPA quarantine |

---

## Frequently Asked Questions (FAQ)

### 1. Why does minification cut `after-effects-mcp@1.13.0` by only 26.5% (22,250 → 16,355)?
Tools like `set-effect-property` (`1,303 → 1,115`, −14.4%) and `set-effect-keyframe` (`1,261 → 1,074`, −14.8%) carry dense structural `keyframeOptions` JSON Schemas (`anyOf` scalar vs. array easing, spatial tangents, numeric bounds) that prose strippers cannot remove.

### 2. Why do some benchmarks cite 13 tools for After Effects MCP instead of 57?
`Dakkshin/after-effects-mcp` (1,003★ on GitHub) defines **13** `server.tool()` entries in `src/index.ts`, whereas the published npm package `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) probed here exposes **57** tools (`22,250` raw tokens).

### 3. Does `hardfence`'s `16KB` truncation break `list-available-effects`?
Outputs exceeding `16,384` bytes are truncated cleanly with pagination hints so an unguarded `maxResults: 5000` call cannot crash context. Keep `maxResults` conservative (`50`–`100`) or stack **Terse** for lossless compact JSON.

### 4. Should agents call `start-render` or `render-aerender`?
Prefer `render-aerender`: it spawns a headless background `aerender` process against the saved `.aep` and lets `render-status` poll progress without blocking the After Effects UI or CEP Bridge panel.

---

## Related Benchmarks & Navigation

- **Flagship Benchmark:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Peer Post-Production Tools:** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Full Directory:** [English Benchmark Index](../index.md)
