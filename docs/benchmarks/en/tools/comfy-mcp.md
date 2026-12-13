[简体中文](../../zh-CN/tools/comfy-mcp.md)

# ComfyUI MCP (`comfy-mcp`) Token Benchmark: 39 Tools, ≈ 19,341 Tokens/Turn, and Upstream's 109 KB Output-Cap Crash

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Wrapping `comfy-cli` behind an MCP server turns ComfyUI node pipelines into an agent-drivable image and video factory: searching templates, inspecting `object_info` node wiring, mutating workflow slots, validating graphs, and polling `prompt_id` jobs from Claude Code or Cursor. Yet enabling **`comfy-mcp` adds 39 tools ≈ 19,341 input tokens/turn** (`496` tokens/tool on average) on top of your existing MCP stack.

When `comfy-mcp` is mounted alongside the 5-server workstation baseline (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **`193` tools / `99,331` tok/turn**), the 6-server stack reaches **`232` tools and crosses `118,000` tokens (`118,672` tok/turn)** before the agent generates a single frame. Even more tellingly, `comfy-mcp`'s own schema admits why Layer 2 caps matter: its `discover` tool previously crashed clients because its default returned `~63 KB` (`~109 KB` pretty-printed), blowing straight past `MAX_MCP_OUTPUT_TOKENS`.

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links; `hardfence`'s own limitations (`stdio`-only, Python `>=3.11` requirement, hard `16KB` response truncation rather than lossless JSON re-encoding) are stated explicitly, and all local measurements can be reproduced offline via `uvx hardfence mcp-audit`.

---

## Measurement Provenance & Dual-Telemetry Footnote

- **Data Source Tier:** **Local Workstation Probe** (`local_measured`)
- **Evidence Reference:** Local stdio probe (`mcp_probe.probe_server`) via `comfy_mcp.server:main` (`comfy_mcp` v0.10.0), scored deterministically using `hardfence`'s token estimator (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Bloat Diagnosis Tags:** `Verbose prose`, `Deep schemas`, `Metadata noise`

| Metric | Measured Value | Notes |
| :--- | :---: | :--- |
| **Exposed Tools (`tool_count`)** | **39** | Wraps `comfy-cli` templates, `object_info`, workflow slots, jobs & outputs |
| **Upfront Tokens (Locked Benchmark Headline)** | **≈ 19,341 tok/turn** | R2 workstation benchmark baseline (`496` tok/tool avg; pushes 6-server stack >`118,000`) |
| **Static Minified Schema (`minified_tokens`)** | **3,909 tok/turn** | From live `comfy_mcp` v0.10.0 snapshot (`-77.7%` vs. live raw `17,510`) |
| **Folded via `hardfence mcp-diet` (`folded_tokens`)** | **387 tok/turn** | Fixed `mcp_discover` + `mcp_invoke` micro-kernel (**`-98.0%`** vs. `19,341`) |

*Telemetry & Methodology Footnote:* In the locked workstation benchmark suite, `comfy-mcp` accounts for **`39` tools ≈ `19,341` tok/turn** (`496` avg, `-98.0%` folded to `387`, bringing the 5-server `99,331`-token stack to `118,672` / `>118,000` tok/turn). Re-probing the locally installed `comfy_mcp` v0.10.0 wheel yields **`17,510` raw tokens (`3,909` minified tokens)** across the exact same `39` tools—and all five `top_heavy_tools` counts below are taken directly from this v0.10.0 live schema snapshot.

---

## Architecture Deep Dive: Wrapping `comfy-cli`, Template Galleries & Slot Overrides

`comfy-mcp` exposes 39 tools wrapping `comfy-cli` across workflow discovery (`search_templates`, `get_template`, `fetch_template`, `discover`), live node inspection (`nodes`, `node_dependencies`, `workflow_deps`), frontend-JSON parameterization (`list_workflow_slots`, `set_workflow_slot`, `vary_workflow`, `validate_workflow`), execution/lifecycle (`run_workflow`, `run_template`, `job`, `free_memory`, `get_logs`), and asset/model management (`search_models`, `download_model`, `fetch_outputs`).

Unlike `libtv` (whose bloat is mostly structural `$defs`), `comfy-mcp` inflates Layer 1 through detailed `Args:` / `Gotchas:` / `Freshness:` docstrings paired with multi-mode query parameters and dual override schemas (`"ADDR=VALUE"` strings vs. structured `$defs` objects).

### Top 5 Heaviest Tools in `comfy-mcp` (`comfy_mcp` v0.10.0 Live Probe)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Role & Schema Bloat Drivers |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **`2,401`-char docstring** wrapping `comfy templates ls` (~558 gallery rows) with two-pass phrase/all-words matching, `exclude_api` filtering (separating paid `API`-tagged cloud templates from free local ones), and 24-hour cache freshness warnings. |
| 2 | `nodes` | **770** | **259** | Multi-mode `object_info` catalog inspector (`search`, `get`, `list`, `upstream`, `downstream`, `path`, `types`, `categories`) with **13 parameters** (`action`, `query`, `name`, `produces`, `accepts`, `category`, `pack`, `label`, `limit`, `from_type`, `to_type`, `max_depth`, `max_paths`). |
| 3 | `set_workflow_slot` | **719** | **213** | Parameterizes frontend-format workflow slots (`comfy workflow set-slot`) supporting `"ADDR=VALUE"` strings (which run `json.loads` coercion) or structured **`$defs/SlotOverride`** (`address`, `value`) to preserve literal strings like `"true"` or `"123"`. |
| 4 | `vary_workflow` | **719** | **237** | Zips slot value lists across a frontend workflow (`comfy workflow vary`) to emit batch variant JSONs via structured **`$defs/SlotVariants`** (`address`, `values`) or `"ADDR=[...]"`. |
| 5 | `run_workflow` | **694** | **112** | **`2,013`-char docstring** wrapping `comfy run --workflow`: manages synchronous `wait` vs. async `prompt_id` polling (`job`), a `110s` client timeout ceiling, `confirm_spend` credit gates, and OOM crash debugging via `get_logs`. |

---

## Two-Layer Cost Breakdown & Real ComfyUI Failure Modes

### Layer 1: Upfront Docstring Tax & Cache Expiry During Heavy Generations

At **≈ `19,341` tok/turn** (`17,510` in v0.10.0 live probe), `comfy-mcp` eats nearly 10% of a 200k context window before a workflow is even selected. Worse, `run_workflow` explicitly notes a `110s` wait ceiling and async `job` polling for Wan/Flux/video-diffusion renders that routinely exceed **5 minutes**. When a ComfyUI generation runs for 6–10 minutes or triggers a VRAM OOM requiring `restart_comfyui` + `free_memory`, the upstream 5-minute Prompt Cache expires—forcing your next `job(action="status")` or `get_logs` turn to re-pay full cache-write rates across `19,341` tokens (or `>118,000` tokens in the 6-server creative stack).

### Layer 2: Explicit Upstream Evidence of Output-Cap Catastrophe

`comfy-mcp` provides one of the clearest documented proofs in the entire MCP ecosystem of why Layer 2 output caps matter. Its `discover` docstring (`comfy_mcp` v0.10.0) explicitly states:

> *"The default USED to return all 35 schema bodies — ~63 KB from the CLI and ~109 KB once pretty-printed, which exceeded a standard cap and made the tool uncallable at its own default. Measured on comfy-cli 1.15.0."*

Because MCP clients enforce `MAX_MCP_OUTPUT_TOKENS` (typically `25,000` tokens) by truncating mid-JSON, oversized replies arrive broken. Three additional Layer 2 hazards hit ComfyUI sessions daily:

1. **Unpaginated catalog & node-graph dumps:** Calling `search_templates` over ~558 gallery rows or `nodes(action="list")` over a workstation packed with custom node packs (`object_info`) floods turn history with kilobytes of node definitions.
2. **Inline base64 image previews:** Calling `fetch_outputs(inline_images=True)` returns base64-encoded image payloads (bounded only by `_INLINE_IMAGE_MAX_BYTES`) directly into conversation history instead of using `url_only=True` or disk paths via `out_dir`.
3. **Validation blind spots causing retry loops:** `validate_workflow` explicitly warns of four blind spots: `(1)` missing required inputs, `(2)` `COMFY_DYNAMICCOMBO_V3` sub-inputs, `(3)` legacy UI-export JSONs passing with zero nodes checked (`valid: true` unless you catch `non_node_key` warnings), and `(4)` zero VRAM allocation/OOM estimation. Plus, `set_workflow_slot`'s string shorthand `"6.text=true"` silently coerces strings via `json.loads` unless `$defs/SlotOverride` is used—driving multi-turn retry loops while carrying bloated workflow JSONs.

`hardfence mcp-diet` folds all 39 tools from `19,341` tok/turn down to **`387` tok/turn (`-98.0%`)**, loads `set_workflow_slot` or `validate_workflow` schemas intact only on demand (so `Gotchas:` warnings are preserved, unlike blind static truncation!), and enforces a deterministic `16KB` (`16,384 B`) truncation rail with pagination hints if an unpaginated query tries to dump `object_info`.

---

## 6 MCP Token-Reduction Solutions Compared

| Solution | Primary Target | Transports & Runtime | Measured / Reported Impact | Core Strengths | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Managed API / `mcp_toolset` (0 local proxy) | **~85%** upfront reduction ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zero local proxy processes; preserves server-side prompt cache boundaries | Locked to Anthropic API & Claude Code (unsupported in Cursor, Codex CLI, Antigravity); no Layer 2 response truncation/compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + optional Layer 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70%–97%** upfront schema reduction; `--shrinkfit` caps `>20,000` chars | Supports remote HTTP/SSE/OAuth (useful for remote GPU pod ComfyUI endpoints); recoverable `--shrinkfit` | Requires compiled Rust/PyO3/napi-rs native binaries; no offline session billing or prompt-cache collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + Security | `stdio`, `streamable-http`, `sse` (Go daemon + Web UI) | High upfront reduction via BM25; bypasses Cursor 40-tool cap | Tool Poisoning Attack (TPA) quarantine & SARIF scanning (helpful if third-party custom-node docs inject prompts) | Daemon + Web UI + quarantine approval adds operational overhead for solo workstation runs; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (Workspace Isolation) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | Depends on manual workspace split granularity | Clean Web GUI separating AIGC/ComfyUI workspaces from Coding workspaces | Heavy Docker/Node.js + DB stack; does not fold the 39 tools inside an active ComfyUI workspace; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`tools/call`) | `stdio` only (Python `terse-mcp`) | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON; **22.6%** on MCP result costs | Lossless `__terse_dict__` + `__terse_table__` serialization shrinks repetitive `search_templates` / `nodes` JSON arrays | Does **not** fold upfront `tools/list` schemas (`19,341` tok/turn stays intact unless stacked with a Layer 1 folder) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(author)* | Layer 1 + `16KB` cap + Audit | `stdio` only (Pure Python `>=3.11` stdlib, 0 deps) | **98.0%** on `comfy-mcp` (`39` tools, `19,341 → 387`); **99.6%** on 5-server stack (`99,331 → 387`) | 0 external deps & AST-audited 0 network imports; `<0.2ms` BM25 folding + `16KB` safety cap + `token-autopsy` | **`stdio`-only** (no Web GUI, Streamable HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` truncation rather than Terse-style lossless JSON re-encoding |

---

## 60-Second Self-Audit & Scenario Decision Guide

### Measure Your ComfyUI MCP Footprint Offline

```bash
# 1. Measure cold-start tools/list overhead across comfy-mcp and all local servers
uvx hardfence mcp-audit

# 2. Check historical sessions for 5-min cache TTL collapses during renders vs. Layer 2 JSON dumps
uvx hardfence autopsy --days 7

# 3. Fold local stdio MCP servers in .mcp.json down to 387 tok/turn
uvx hardfence mcp-diet enable --config .mcp.json
```

### Decision Guide

- **ComfyUI running on a remote cloud GPU over Streamable HTTP / SSE / OAuth:** Use **Atlassian Labs `mcp-compressor`** (`--shrinkfit` enabled) or **`mcpproxy-go`**.
- **Pure Claude Code / Anthropic API workflow:** Enable `defer_loading: true` on `comfy-mcp`.
- **Heavy `nodes` / `search_templates` JSON browsing without losing fields:** Stack **`Terse`** underneath a Layer 1 folding proxy, and always pass `url_only=True` or `out_dir` to `fetch_outputs` instead of `inline_images=True`.
- **Local workstation (`comfy-mcp` + DaVinci Resolve + LibTV) across Cursor / Claude Code / Codex:** Use **`hardfence` (`mcp-diet` + `token-autopsy`)** to keep the entire multi-server stack pinned at `387` tokens/turn.

---

## Frequently Asked Questions (FAQ)

### 1. Why do benchmarks show `comfy-mcp` as 39 tools ≈ 19,341 tok/turn while a fresh v0.10.0 probe reads 17,510 tokens?
The `19,341` tok/turn figure is the locked workstation R2 benchmark baseline (`496` avg, `-98.0%` when folded to `387`, bringing the 6-server workstation stack past `118,000` tok/turn). Re-probing the local `comfy_mcp` v0.10.0 wheel directly yields `17,510` raw tokens (`3,909` minified) across the same `39` tools due to minor schema/docstring updates between releases.

### 2. Why shouldn't I use blind static minification on `comfy-mcp`?
Tools like `validate_workflow` (`1,259`-char docstring) and `set_workflow_slot` document critical edge cases in prose—such as the 4 validation blind spots, `110s` execution timeout, and `json.loads` string-to-boolean coercion unless `$defs/SlotOverride` is used. `mcp-diet` keeps upfront tokens at `387` while delivering the full `Gotchas:` prose only when the agent discovers those tools.

### 3. Why did `comfy-mcp`'s own `discover` tool hit output caps in the past?
As documented in `comfy_mcp` v0.10.0, returning all 35 CLI schema bodies by default produced `~63 KB` raw (`~109 KB` pretty-printed), exceeding client caps like `MAX_MCP_OUTPUT_TOKENS` (`25,000`) and causing mid-JSON truncation. `hardfence`'s `16KB` rail protects against similar unpaginated dumps in `nodes` or `search_templates`.

### 4. How can I cut ComfyUI token burn further during `run_workflow` + `fetch_outputs` loops?
Always set `exclude_api=True` when searching free local templates, use `$defs/SlotOverride` objects rather than raw string assignments, call `fetch_outputs` with `out_dir` or `url_only=True` (avoiding `inline_images=True` base64 bloat), and fold upfront schemas to `387` tokens so >5-minute diffusion renders never trigger a `19,341+`-token cache-miss penalty.

---

## Related Benchmarks & Navigation

- **Flagship Master Table:** [50 MCP Tools Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Peer AIGC & 3D Benchmarks:** [LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Locale Index:** [English Benchmarks Index](../index.md)
