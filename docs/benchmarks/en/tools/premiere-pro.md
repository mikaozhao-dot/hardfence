[简体中文](../../zh-CN/tools/premiere-pro.md) | [Video & Creative Roundup](../roundups/video-mcp-token-benchmark.md) | [50-MCP Benchmark](../roundups/50-mcp-token-benchmark.md) | [Benchmark Index](../index.md)

# Adobe Premiere Pro MCP Token Benchmark: 283 Tools, 38,042 Tokens, and the Search-Mode Trap

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). All numbers below come from reproducible local `tools/list` probing. `hardfence` has real tradeoffs (`stdio`-only, Python >=3.11 required, no Web GUI or HTTP/OAuth proxy, and `16KB` hard response truncation rather than lossless JSON compression), and every alternative is evaluated fairly on verified engineering merits.

Connecting an AI agent to **Adobe Premiere Pro** via the Model Context Protocol (MCP) turns timeline assembly, clip trimming, audio ducking, and `.mogrt` text overlays into deterministic tool calls. Yet switching `hetpatel-11/Adobe_Premiere_Pro_MCP` to full toolset mode inside a real post-production stack consumes Turn-1 context budgets almost instantly.

**Measurement Provenance:** `Local Workstation Probe` — captured via live local stdio probing (`mcp_probe.probe_server` running `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`) using `hardfence`'s deterministic token estimator (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Executive Metrics & Workstation Context

| Metric | Value | Notes |
| :--- | :---: | :--- |
| **Measurement Source** | **Local Workstation Probe** | Live local stdio `tools/list` capture |
| **Evidence Reference** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP` (`full` mode) |
| **Exposed Tools (`full` mode)** | **283** | Default search mode exposes **5** meta-tools (**839** raw tokens) |
| **Raw Schema Tokens / Turn** | **38,042** | Injected into system context every turn in `full` mode |
| **Average Tokens / Tool** | **134** | Pulled down by 168 minimal operation stubs |
| **Minified Schema Tokens** | **29,280** (−23.0%) | Structural arrays and enums survive prose stripping |
| **Folded Tokens (`hardfence mcp-diet`)** | **387** | Fixed 2-tool microkernel (`mcp_discover` + `mcp_invoke`) |
| **Upfront Schema Reduction** | **99.0%** | `38,042 → 387` tokens/turn |
| **Bloat Diagnosis Tags** | `Deep schemas`, `Redundant enums`, `Metadata noise` | Composite ad builders + transition/MOGRT options |

Premiere Pro rarely runs in isolation. Across our reference 5-server production workstation—`davinci-resolve` (`37` tools / `39,780` tok/turn), `libtv` (`70` tools / `38,413` tok/turn), `chrome-devtools` (`33` tools / `9,165` tok/turn), `editroom` (`44` tools / `8,502` tok/turn), and `gbrain` (`9` tools / `3,471` tok/turn)—those **193 tools consume 99,331 tok/turn**, folded by `hardfence mcp-diet` to **387 tok/turn (-99.6%)**. Adding `comfy-mcp` (**39 tools ≈ 19,341 tok/turn**, or `17,510` on a local `v0.10.0` probe) and Premiere Pro in `full` mode (`+38,042` tok/turn) pushes Turn-1 schema overhead past **156,000 tokens**.

---

## Architecture & Schema Audit: 283 Tools, 168 Stubs, and CEP IPC

At `134` tokens per tool, `adobe-premiere-pro-mcp` appears lean beside `davinci-resolve` (`37` tools, `39,780` tok, `1,075` avg) or `after-effects` (`390` avg).
The 5,924-line `tools/list` schema snapshot reveals why that average misleads:

1. **CEP Panel Heartbeat + File-Based ExtendScript IPC:** `verify_premiere_connection` launches or detects Premiere Pro and waits for the **CEP panel** MCP Bridge heartbeat. Individual mutations cross a file-based IPC round-trip into ExtendScript—which is why `add_to_timeline_batch` (`578` raw / `232` minified) explicitly notes it is *~50x faster because it loops inside one ExtendScript pass instead of one file round-trip per clip*, and why `apply_audio_effect_to_all_clips` applies one audio effect across all active sequence clips in a single ExtendScript call.
2. **Built-In Search Facade vs. `full` Mode Cap Breach:** Even in `PREMIERE_MCP_TOOLSET=full` (`283` tools, `38,042` tokens), tools #1–#3 are a self-built lazy-discovery layer: `search_tools` (BM25 + case-insensitive regex over tool name, description, category, and arg names), `get_tool_schema`, and `invoke_tool`. Default search mode exposes **5 meta-tools (`839` raw tokens)** to stay under Cursor's 40-tool ceiling and OpenAI's 128-function limit. Enabling `full` mode exposes **283 tools**, exceeding Cursor's cap by **>7×** and OpenAI's by **>2.2×**.
3. **168 Minimal Stubs Masking Heavy Spot Builders:** Exactly **168 of the 283 tools** are minimal stubs prefixed `"Premiere Pro expanded operation: ..."` with `"additionalProperties": {}` (e.g., `set_uniform_scale`, `freeze_frame`, `nest_clips`, `consolidate_and_transfer`), dragging down the mean while composite builders swell.
4. **ExtendScript Workarounds in the Schema:**
   - **`detect_silence` `ffmpeg` workaround:** Premiere's ExtendScript API has no audio-level or RMS reading capability (audio tools only write gain, never read meters). Thus `detect_silence` shells out locally via `child_process` to `ffmpeg` (`silencedetect`), then cuts with `split_clip`, `ripple_delete`, or `razor_timeline_at_time`.
   - **Mandatory `.mogrt` overlays:** `add_text_overlay` (`601` raw / `422` minified) notes Premiere cannot create titles from raw text alone—a `.mogrt` (`mogrtPath`) is mandatory, driving `AE.ADBE Text` slots (`text`–`text4`).

### Top 5 Heaviest Tools (`PREMIERE_MCP_TOOLSET=full`)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Why It Is Heavy |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1,272** | **873** | Nested `clipPlan` arrays, MOGRT slots, transition enums, `applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1,140** | **732** | Multi-asset timeline plan, pacing, audio & title configuration |
| 3 | `add_text_overlay` | **601** | **422** | Required `mogrtPath`, 4 text slots, placement & timing parameters |
| 4 | `add_to_timeline_batch` | **578** | **232** | Batch clip array for single-pass ExtendScript execution |
| 5 | `setup_ducking` | **500** | **334** | Wraps `add_audio_keyframes` with 4 keyframes per `duckingWindows` entry |

---

## Layer 1 (`tools/list`) vs. Layer 2 (`tools/call`) Cost Analysis

- **Layer 1 (`38,042` raw / `29,280` minified):** Prose minification trims only **−23.0%**. While Premiere's default 5-tool search mode drops Premiere alone to `839` tokens, multi-server workstations running Resolve (`39,780`), After Effects (`22,250`), or LibTV (`38,413`) stack separate discovery facades unless unified. `hardfence mcp-diet` collapses **all** configured local `stdio` servers into a single **387-token** microkernel (`mcp_discover` + `mcp_invoke`), eliminating `100k+`-token cache-miss penalties when Media Encoder renders exceed 5-minute prompt-cache TTLs or a CEP panel restarts.
- **Layer 2 (`tools/call`):** `list_project_items` (`includeBins: true, includeMetadata: true`), `list_sequence_tracks` (every clip GUID and effect property), and per-clip return arrays from `apply_audio_effect_to_all_clips` replay every subsequent turn in transcript history.

---

## 6 MCP Token-Reduction Solutions Compared

| Solution | Primary Layer | Transports / Clients | Mechanism & Savings | Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 | Claude API & Claude Code only | Server-side regex/BM25; **~85%** upfront savings | Zero local middleware; preserves Claude prompt cache | Vendor-locked to Anthropic; no Cursor/Codex/Antigravity support; no Layer 2 compression |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 | Any MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust core (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70%–97%** savings | Handles remote HTTP/SSE/OAuth + `stdio`; tunable compression | Compiled Rust/PyO3/napi-rs native binaries; no offline session billing autopsy |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security | Any MCP (`stdio`, HTTP, SSE) | Go daemon + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Tool Poisoning Attack (TPA) quarantine & SARIF scans; bypasses 40/128 caps | Heavy daemon/Web UI lifecycle for solo editors; no lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 Isolation | Any MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI namespace/workspace split | Clean GUI split between `"Video"` and `"Coding"` profiles | No automatic per-turn folding inside an active workspace; upstream maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** | Any `stdio` client | Lossless structural JSON (`__terse_dict__` + `__terse_table__`); **59.1%** GitHub / **40%–80%+** verbose JSON | Losslessly shrinks `list_project_items` & track arrays; stacks cleanly | **0%** Layer 1 schema reduction; adds primer overhead; needs a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *author*) | Layer 1 + `16KB` Cap + Audit | Any `stdio` client | Pure Python >=3.11 stdlib `<0.2ms` BM25 (`387` tok/turn) + `16KB` (`16,384 B`) rail + `token-autopsy`; **99.0%** on PR (**99.6%** 5-server) | Zero external deps; AST-verified 0 network calls; pairs folding with cache forensics | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires **Python >=3.11**; hard `16KB` truncation rather than lossless JSON compression |

---

## 60-Second Self-Audit & Decision Matrix

```bash
# 1. Measure cold-start schemas offline (keep Premiere Pro + CEP panel open)
uvx hardfence mcp-audit

# 2. Check 7 days of agent logs for cache collapses and giant tool replies
uvx hardfence autopsy --days 7
```

| Premiere Pro Workflow | Recommended Setup | Why |
| :--- | :--- | :--- |
| **Claude Code only, solo Premiere server** | Premiere search mode (`839` tok) or Anthropic `defer_loading` | Zero extra proxies; well below tool limits |
| **Multi-server NLE stack (`PR` + `AE` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/turn) or `mcp-compressor` | Collapses all local `stdio` servers into one microkernel |
| **Heavy bin & track JSON dumps on long edits** | Layer 1 folder + **Terse** stacked | Cuts Turn-1 schemas and losslessly shrinks clip/track arrays |
| **Remote HTTP/OAuth MCPs or untrusted plugins** | `mcp-compressor` or `mcpproxy-go` | Native HTTP/OAuth transport or TPA quarantine |

---

## Frequently Asked Questions (FAQ)

### 1. Why does Premiere Pro MCP average 134 tokens/tool yet still cost 38,042 tokens?
Because **168 of the 283 tools** in `full` mode are minimal `"Premiere Pro expanded operation: ..."` stubs with empty `additionalProperties: {}` schemas. They lower the mean while composite builders (`build_brand_spot_from_mogrt_and_assets` at `1,272` tok, `assemble_product_spot` at `1,140` tok) push the catalog to `38,042` tokens and exceed Cursor (40) and OpenAI (128) limits.

### 2. Why use `mcp-diet` (387 tokens) if Premiere Pro already has a 5-tool search mode (839 tokens)?
Built-in search mode helps when Premiere runs alone. Across multi-server workstations running `davinci-resolve` (`39,780`), `after-effects` (`22,250`), and `libtv` (`38,413`), separate per-server search facades multiply meta-tools. `mcp-diet` unifies all local `stdio` servers behind one shared `387`-token interface.

### 3. Why does `detect_silence` invoke `ffmpeg` instead of reading Premiere audio meters?
Premiere Pro's ExtendScript API only writes audio levels (`adjust_audio_levels`, `setup_ducking`) and exposes no RMS/level reading API. `detect_silence` therefore runs local `ffmpeg` (`silencedetect`) and cuts via ExtendScript timeline commands.

### 4. Can `mcp-audit` measure Premiere Pro MCP without uploading project data?
Yes. Keep Premiere Pro and its CEP panel open so the local stdio server exposes its full catalog, then run `uvx hardfence mcp-audit`—pure Python stdlib, zero external dependencies, zero network calls.

---

## Related Benchmarks & Navigation

- **Flagship Benchmark:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Peer Post-Production Tools:** [Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Full Directory:** [English Benchmark Index](../index.md)
