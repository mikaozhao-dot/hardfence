[简体中文](../../zh-CN/tools/final-cut-pro.md) | [Video & Creative Roundup](../roundups/video-mcp-token-benchmark.md) | [50-MCP Benchmark](../roundups/50-mcp-token-benchmark.md) | [Benchmark Index](../index.md)

# Final Cut Pro MCP (`fcp-mcp-server`) Token Benchmark: Why 15 Multiplexed Tools Burn 9,171 Tokens

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). All numbers below come from reproducible local `tools/list` probing. `hardfence` has real tradeoffs (`stdio`-only, Python >=3.11 required, no Web GUI or HTTP/OAuth proxy, and `16KB` hard response truncation rather than lossless JSON serialization), and all six alternatives are evaluated fairly.

On macOS, **Final Cut Pro MCP (`fcp-mcp-server`)** avoids fragile CEP panel bridges by editing FCPXML and `.fcpxmld` bundles directly on disk, and consolidates dozens of operations into **15 action-routed tools**. Despite that compact surface, a live local probe measures **9,171 raw tokens per turn** (**611 tokens/tool**)—over half inside a single tool.

**Measurement Provenance:** `Local Workstation Probe` — captured via live local stdio probing (`mcp_probe.probe_server` running `uvx fcp-mcp-server`) using `hardfence`'s deterministic token estimator (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Executive Metrics & Workstation Context

| Metric | Value | Notes |
| :--- | :---: | :--- |
| **Measurement Source** | **Local Workstation Probe** | Live local stdio `tools/list` capture |
| **Evidence Reference** | `uvx fcp-mcp-server` | `fcp-mcp-server` PyPI stdio server |
| **Exposed Tools** | **15** | Coarse-grained action-routed multiplexer |
| **Raw Schema Tokens / Turn** | **9,171** | Driven overwhelmingly by `edit` (`4,798` tokens) |
| **Average Tokens / Tool** | **611** | Higher per-tool mean than `libtv` (`549`) or `after-effects` (`390`) |
| **Minified Schema Tokens** | **6,762** (−26.3%) | `edit` shrinks only from `4,798 → 4,596` (−4.2%) |
| **Folded Tokens (`hardfence mcp-diet`)** | **387** | Idle Turn-1 schema folded into `mcp_discover` + `mcp_invoke` |
| **Upfront Schema Reduction** | **95.8%** | `9,171 → 387` tokens/turn |
| **Bloat Diagnosis Tags** | `Verbose prose`, `Redundant enums` | Conditional `allOf` / `if-then` schema duplication inside `edit` |

Alone, `9,171` tokens looks modest beside [Premiere Pro MCP](../tools/premiere-pro.md) (`38,042`) or [DaVinci Resolve MCP](../tools/davinci-resolve.md) (`39,780`). On our 5-server production workstation—`davinci-resolve` (`37` / `39,780`), `libtv` (`70` / `38,413`), `chrome-devtools` (`33` / `9,165`), `editroom` (`44` / `8,502`), and `gbrain` (`9` / `3,471`)—**193 tools consume 99,331 tok/turn**, folded by `hardfence mcp-diet` to **387 tok/turn (-99.6%)**. Adding `comfy-mcp` (**39 tools ≈ 19,341 tok/turn**, or `17,510` on a local `v0.10.0` probe) and `fcp-mcp-server` (`+9,171` tok/turn) drives Turn-1 overhead past **127,800 tokens**.

---

## Architecture: FCPXML File-First Safety & Why Multiplexing Failed on `edit`

Reading the 1,609-line `fcp-mcp-server` schema snapshot reveals two major architectural lessons:

1. **FCPXML / `.fcpxmld` File-First Engine + `expected_sha256` Locking:** Unlike [Premiere Pro MCP](../tools/premiere-pro.md) and [After Effects MCP](../tools/after-effects.md), `fcp-mcp-server` does not inject ExtendScript into a live desktop UI. Every write outputs a **new numbered sibling file** (never mutating in place), backed by `organize.undo` (`undone/` journal) and a local SQLite analysis cache (`index.db`, toggleable via `FCP_MCP_INDEX=off`). Almost every `filepath` operation accepts **`expected_sha256`**, matching the hash reported by writes and `inspect.analyze_timeline` to reject stale-file edits. Round-trip delivery uses `deliver.push_to_fcp` (requiring preview review unless `confirm_unreviewed=true`) and `watch` (`watch_start`/`watch_pull` for `Cmd-E` XML drops).
2. **Why 15 Router Tools Still Burn `9,171` Tokens (`edit` = 52.3%):** `fcp-mcp-server` groups everything into 15 routers (`inspect`, `diagnose`, `edit`, `mark`, `generate`, `transcript`, `deliver`, `preview`, `watch`, `index`, `scenes`, `organize`, `find`, `view`, `gen`), yet **`edit` alone burns `4,798` raw tokens (`4,596` minified)—52.3% of the server**, shrinking only **4.2%** on minification. `edit` multiplexes **27 actions** in `action.enum` and embeds a Draft-07/2020-12 **`allOf` / `if-then`** tree for 6 keyframe/speed actions (`set_animation_curve`, `set_keyframes`, `delete_keyframes`, `batch_keyframes`, `set_speed_curve`, `reset_speed`). Worse, inside both `set_keyframes` and `batch_keyframes`, a nested `allOf` repeats 5 separate `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` branches with identical `interp`/`curve` (`["linear"]`) and `not` rules, alongside Bezier `control_in`/`control_out`, rational-time regexes (`^\d+(?:/[1-9]\d*)?s$`), and `tolerance`. Description minifiers cannot strip structural `allOf`/`if`/`then`/`not` keywords.
3. **Multimodal Views, Transcription & Generative Fill:** `view` exposes MCP Apps UI `_meta.ui.resourceUri: "ui://fcp/timeline"`; `preview` renders 720p `burn_in` proxies, `phone` contact sheets, and `look` cut frames; `transcript` runs local speech-to-text for text-based cutting; `scenes` uses `PySceneDetect` or `ffmpeg`; and `gen` implements quote-then-confirm generative fill (`fal`: `kling-2.5`/`wan-2.5`; `gemini`: `veo-3.1`) gated by `quote_id + confirm=true`, `FCP_MCP_GEN_MAX_USD` (`$5` default), and `ffprobe`.

### Top 5 Heaviest Tools (`fcp-mcp-server`)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Share | Primary Schema Driver |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4,798** | **4,596** | **52.3%** | 27-action enum + nested `allOf`/`if-then` keyframe & speed-curve trees |
| 2 | `inspect` | **587** | **442** | 6.4% | 15 read actions + `allOf` branches on `list_keyframes` & `list_speed_points` |
| 3 | `gen` | **386** | **114** | 4.2% | Quote-then-confirm options & `fal`/`gemini` model descriptions |
| 4 | `organize` | **363** | **124** | 4.0% | Bundle management, `undo`, and sibling cleanup descriptions |
| 5 | `find` | **331** | **113** | 3.6% | Cross-clip and transcript search parameters |

---

## Layer 1 (`tools/list`) vs. Layer 2 (`tools/call`) Cost Analysis

- **Layer 1 (`9,171 → 387` folded, −95.8%):** `fcp-mcp-server` proves fewer tools alone do not prevent Layer 1 bloat if one multiplexer embeds conditional `allOf`/`if-then` trees. `hardfence mcp-diet` drops idle Turn-1 cost from `9,171 → 387` tokens. **Honest runtime caveat:** once an agent calls `mcp_discover("edit")`, that turn receives `edit`'s **`4,596`-token minified schema** on demand because its conditional schema cannot be compressed further.
- **Layer 2 (`tools/call`):** `view.view_timeline` (lanes, markers, cached words, filmstrips), `inspect` (`list_clips`, `list_keyframes`), `preview` inline images, and `transcript` arrays grow transcript history quickly. Stacking **Terse** compresses repetitive `list_clips` JSON losslessly, complementing `hardfence`'s `16KB` truncation safety rail.

---

## 6 MCP Token-Reduction Solutions Compared

| Solution | Primary Layer | Transports / Clients | Mechanism & Savings | Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 | Claude API & Claude Code only | Server-side regex/BM25; **~85%** upfront savings | Zero local proxy; preserves Claude cache prefix | Locked to Anthropic; unavailable in Cursor/Codex/Antigravity; no Layer 2 compression |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 | Any MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust core (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70%–97%** savings | Remote HTTP/SSE/OAuth + `stdio`; tunable compression | Compiled Rust/PyO3/napi-rs binaries; no offline session billing forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security | Any MCP (`stdio`, HTTP, SSE) | Go daemon + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | TPA quarantine & SARIF scans; bypasses 40/128 tool caps | Heavy daemon/Web UI setup for solo macOS FCP editors; no lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 Isolation | Any MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI namespace/workspace split | Visual separation of `"FCP Editing"` vs. `"Coding"` stacks | No automatic per-turn folding inside an active workspace; upstream maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** | Any `stdio` client | Lossless structural JSON (`__terse_dict__` + `__terse_table__`); **59.1%** GitHub / **40%–80%+** verbose JSON | Losslessly shrinks `inspect.list_clips` & `transcript` arrays | **0%** Layer 1 reduction (does not shrink `edit`'s `4,798` schema); needs a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *author*) | Layer 1 + `16KB` Cap + Audit | Any `stdio` client | Pure Python >=3.11 stdlib `<0.2ms` BM25 (`387` tok/turn) + `16KB` (`16,384 B`) rail + `token-autopsy`; **95.8%** on FCP (**99.6%** 5-server) | Zero external deps; AST-verified 0 network imports; pairs folding with cache forensics | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires **Python >=3.11**; hard `16KB` truncation rather than lossless JSON serialization |

---

## 60-Second Self-Audit & Decision Matrix

```bash
# 1. Measure active MCP schema weight offline (zero network calls)
uvx hardfence mcp-audit

# 2. Check 7 days of agent logs for cache collapses and giant timeline dumps
uvx hardfence autopsy --days 7
```

| Final Cut Pro Workflow | Recommended Setup | Why |
| :--- | :--- | :--- |
| **Claude Code only + FCP solo** | Anthropic `defer_loading: true` | Defers `edit` until editing turns with zero local proxy |
| **Multi-server macOS workstation (`FCP` + `Resolve` + `AE` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/turn) | Eliminates `100k+` Turn-1 baseline across all local `stdio` servers |
| **Long documentary timelines (`list_clips` + `transcript`)** | Layer 1 folder + **Terse** stacked | Cuts Turn-1 schemas and losslessly compresses repetitive clip JSON |
| **Teams mixing remote HTTP/OAuth MCPs or TPA security rules** | `mcp-compressor` or `mcpproxy-go` | Native Streamable HTTP/OAuth or TPA quarantine |

---

## Frequently Asked Questions (FAQ)

### 1. Why does `fcp-mcp-server` burn 9,171 tokens with only 15 tools?
Because **`edit` alone consumes 4,798 raw tokens (52.3% of the server)**, multiplexing 27 actions under nested Draft-07/2020-12 `allOf` / `if-then` validation blocks.

### 2. Why did schema minification shrink `edit` by only 4.2% (4,798 → 4,596)?
Minifiers remove `description` prose, whereas `edit`'s bulk comes from structural `allOf`/`if`/`then`/`not` keywords, rational-time regexes, and 5 duplicated property branches inside both `set_keyframes` and `batch_keyframes`.

### 3. Does Final Cut Pro need to be open for `uvx hardfence mcp-audit`?
No. `fcp-mcp-server` is an FCPXML / `.fcpxmld` file-first server, so it responds immediately to `tools/list` probes even when FCP's GUI is closed.

### 4. What happens when `mcp-diet` discovers `edit` during an editing turn?
Non-editing turns stay at `387` tokens total. When an agent calls `mcp_discover("edit")`, `mcp-diet` serves `edit`'s `4,596`-token minified schema on demand for that turn.

---

## Related Benchmarks & Navigation

- **Flagship Benchmark:** [50 MCP Tools Real-World Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Peer Post-Production Tools:** [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Full Directory:** [English Benchmark Index](../index.md)
