[简体中文](../../zh-CN/tools/unreal-engine.md)

# Unreal Engine MCP (`flopperam/unreal-engine-mcp`) Token Benchmark: Blueprint QA Prose, Procedural Sprawl, and Graph Dump Traps

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of `hardfence` (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). All six token-reduction tools below are evaluated fairly with their strengths and real limitations, and all measurements can be audited locally via `uvx hardfence mcp-audit`.

At **11,588 raw tokens** across **43 tools** (**269 average tokens per tool**), [`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) looks modest compared to 30k–40k token video/NLE bridges. Yet inspecting its extracted schema reveals two distinct, instructive MCP anti-patterns packed into a single server: **internal QA verification checklists embedded inside Blueprint docstrings** and **12+ single-purpose procedural world-building tools**, compounded by **full-verbosity Blueprint graph dumps** at runtime.

When minification strips verbose prose, Unreal's upfront schema drops to **6,193 tokens (`53.4%` retained)**—better than Unity's `67.9%`, but still over six thousand tokens paid on every Turn 1 unless folded behind lazy discovery (**387 tokens/turn**, **`-96.7%`**).

---

## Measurement Scope & Provenance Badge

| Field | Verified Value |
| :--- | :--- |
| **Measurement Source** | **Public Repo Schema Extraction** (`public_repo_extracted`) |
| **Evidence Reference** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) (commit `b1b495b7c396002108ecf5fed7853e5799be834c`, `Python/unreal_mcp_server_advanced.py`) |
| **Exposed Tool Count** | **43 tools** |
| **Raw Schema Tokens / Turn** | **11,588 tokens** (**269 avg tokens/tool**) |
| **Minified Schema Tokens** | **6,193 tokens** (`53.4%` of raw; `-46.6%`) |
| **Folded (`hardfence mcp-diet`)** | **387 tokens/turn** (**`-96.7%`** vs. raw) |
| **Bloat Diagnosis Tags** | `Verbose prose`, `Tool sprawl` |
| **Token Estimation Formula** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Provenance Boundary:** Metrics for `unreal-engine` are **Public Repo Schema Extraction** calculated deterministically from `Python/unreal_mcp_server_advanced.py` at the pinned commit above, rather than a live local Unreal Editor stdio probe.

In a multi-tool workstation—where our 5-server baseline (`davinci-resolve`: 37 / `39,780`, `libtv`: 70 / `38,413`, `chrome-devtools`: 33 / `9,165`, `editroom`: 44 / `8,502`, `gbrain`: 9 / `3,471`) already consumes **99,331 tokens/turn across 193 tools** (`387` folded, `-99.6%`) and `comfy-mcp` (`39` tools ≈ `19,341` tokens/turn; `17,510` live v0.10.0) pushes past 118k—Unreal's `11,588` tokens compound an already heavy prefix.

---

## Layer 1 Anatomy: Two Distinct Schema Smells in One 43-Tool Server

Examining all 43 tools in `unreal-engine.json` shows a highly skewed distribution where **just three Blueprint graph tools generate 4,374 of 11,588 raw tokens (`37.7%` of the entire server)**:

| Rank | Tool Name | Raw Tokens | Minified Tokens | Retained % | Structural Bloat Driver |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1,888** | **522** | `27.6%` | 4,823-char docstring with inline QA statuses (`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`) + 23 props (`20 anyOf`) |
| 2 | `add_node` | **1,277** | **201** | `15.7%` | 3,771-char docstring cataloging 23 `K2Node` types inline across 6 categories |
| 3 | `set_node_property` | **1,209** | **304** | `25.1%` | 3,157-char docstring covering Phase 1–3 semantic actions + 4 code examples + 14 props (`10 anyOf`) |
| 4 | `create_suspension_bridge` | **548** | **296** | `54.0%` | 960-char docstring + 13 structural parameters (`span_length`, `cable_sag_ratio`, `dry_run`, etc.) |
| 5 | `create_aqueduct` | **529** | **277** | `52.4%` | 963-char docstring + 13 structural parameters (`arches`, `tiers`, `pier_width`, `dry_run`, etc.) |

### Smell 1: QA Checklists & `K2Node` Manuals Inside Docstrings
Unlike Unity's `manage_physics`, Unreal's top three Blueprint tools are bloated by prose. `set_blueprint_variable_properties` embeds **4,823 chars** of QA status logs (`✅ PASS`, `⚠️ NOT returned by get_variable_details()`, `❌ UNRESOLVED`, `/Script/...` enums) on every turn, while `add_node` and `set_node_property` embed inline `K2Node` catalogs and examples. Minification cuts those three tools from **4,374 to 1,027 tokens (`-76.5%`)**, but the remaining 40 tools still pin **6,193 tokens (`53.4%`)** in context.

### Smell 2: Procedural World-Building Sprawl & Legacy Artifacts
Over a dozen tools are single-purpose geometry builders (`create_pyramid`, `create_wall`, `create_tower`, `create_staircase`, `construct_house`, `construct_mansion`, `create_arch`, `create_maze`, `create_town`, `create_castle_fortress`, `create_suspension_bridge` `548`, `create_aqueduct` `529`), alongside legacy artifacts like `random_string` on `get_actors_in_level`. Lazy BM25 folding collapses all 43 tools to **387 tokens/turn (`-96.7%`)** until specifically requested.

---

## Layer 2 Cost Mechanics: Blueprint Graph Dump Traps

At runtime, **Layer 2 (`tools/call`) response bloat** overtakes Layer 1:
- **`read_blueprint_content` (`322` raw):** All five boolean flags (`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`) default to **`true`**, dumping the full Blueprint unless explicitly disabled.
- **`analyze_blueprint_graph` (`287` raw):** Sets `include_node_details`, `include_pin_connections`, and `trace_execution_flow` to **`default: true`**, flooding context with `K2Node` and pin-wiring arrays.
- **`get_blueprint_function_details` (`include_graph: true` default) & unpaginated `get_actors_in_level`:** Dump heavy repetitive JSON that replays every turn.

Pair strict flag scoping (`include_event_graph=false`) with **Terse** lossless compression (`40%–80%+` on repetitive arrays) or **`hardfence`'s `16KB` (`16,384 B`) cap**.

---

## Fair Comparison: 6 MCP Token-Reduction Solutions for Unreal Engine

| Solution | Primary Layer | Client & Transport Support | Savings / Mechanism | Honest Tradeoffs & Requirements |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Claude API & Claude Code only | **~85%** upfront reduction via `defer_loading: true` | Locked to Claude ecosystem; does not carry to Cursor/Codex/Antigravity; zero Layer 2 response compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Layer 1 + opt-in cap | Any MCP client (`stdio`, `streamable-http`, `sse`, OAuth) | **70%–97%** upfront via `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Relies on compiled Rust/PyO3/napi-rs native binaries; no offline session billing or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Layer 1 + Security | Any MCP client (`stdio`, `streamable-http`, `sse`) | BM25 lazy discovery + Tool Poisoning Attack (TPA) quarantine & SARIF | Go daemon + embedded Web UI + quarantine gates add operational overhead; no lossless Layer 2 compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Layer 1 (Workspace Isolation) | Any MCP client (`stdio`, `streamable-http`, `sse`) | Isolates UE5 MCP in its own Workspace via Web GUI | Requires Docker/Node.js + DB; no automatic per-turn folding inside an active workspace; upstream maintenance slowed |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Layer 2 (`tools/call`)** | Any `stdio` MCP client (stackable) | **40%–80%+** lossless JSON compression (`__terse_dict__` / `__terse_table__`; 59.1% GitHub API) | **Does not fold Layer 1 schemas**; UE5's 11,588-token upfront surface stays unreduced unless paired with a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(author)* | Layer 1 + `16KB` cap + Audit | Any `stdio` MCP client | **`11,588 → 387` tok/turn (`-96.7%`)** via `<0.2ms` BM25 + `16KB` rail + offline autopsy | **`stdio`-only** (no Web GUI, no remote HTTP/OAuth); requires **Python >=3.11**; hard `16KB` truncation rather than Terse lossless serialization |

### Where Each Tool Fits Best in UE5 Development

- **Blueprint-heavy debugging sessions:** Because `read_blueprint_content` and `analyze_blueprint_graph` return repetitive arrays of nodes and pins, **stacking `Terse` underneath a Layer 1 folder (`hardfence mcp-diet` or `mcp-compressor`)** gives you both `387`-token upfront folding and `40%–80%+` lossless Blueprint graph compression.
- **Standalone zero-dependency `stdio` setup across Cursor + Claude Code:** **`hardfence`** eliminates `96.7%` of Unreal's Layer 1 bloat using pure Python `>=3.11` stdlib (`0` external deps) while capping runaway actor/graph dumps at `16KB`.

---

## 60-Second Self-Audit & Decision Matrix

```bash
# 1. Check your Unreal Engine + multi-server Layer 1 cold-start footprint offline
uvx hardfence mcp-audit

# 2. Inspect 7-day transcripts to separate cache collapses from Blueprint dump bloat
uvx hardfence autopsy --days 7
```

| Unreal Engine MCP Scenario | Recommended Setup |
| :--- | :--- |
| Claude Code-only UE5 workflow with zero local proxy | **Anthropic `defer_loading: true`** (remember to scope `read_blueprint_content` flags) |
| Multi-client local `stdio` (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` tok/turn + `16KB` cap + `token-autopsy`) or **`mcp-compressor`** |
| Large UE5 Blueprint graph & actor-list inspections without truncation | **Layer 1 folder (`mcp-diet` / `mcp-compressor`) + `Terse`** |
| Shared team gateway with remote HTTP/SSE or untrusted community MCPs | **`Atlassian mcp-compressor`** (HTTP/OAuth) or **`mcpproxy-go`** (TPA quarantine) |

---

## Frequently Asked Questions (FAQ)

### 1. Why do just three Blueprint tools make up 37.7% of `unreal-engine-mcp`'s raw tokens?
`set_blueprint_variable_properties` (`1,888` raw), `add_node` (`1,277` raw), and `set_node_property` (`1,209` raw) embed multi-thousand-character QA verification checklists (`✅ PASS`, `⚠️ NOT returned`), `K2Node` catalogs, and inline code examples directly inside their tool descriptions—totaling `4,374` of `11,588` raw tokens.

### 2. Why does `read_blueprint_content` blow up mid-session context even if Layer 1 is folded?
Because `include_event_graph`, `include_functions`, `include_variables`, `include_components`, and `include_interfaces` all default to `true` (and `analyze_blueprint_graph` defaults all trace flags to `true`). Always disable unused flags or pair with **Terse** / `hardfence`'s `16KB` truncation guard.

### 3. Is Unreal Engine MCP lighter than Unity MCP and Blender MCP?
In raw Layer 1 schema tokens, `unreal-engine` (**11,588** tokens, 43 tools) sits between [`blender`](../tools/blender.md) (**5,551** tokens, 26 tools) and [`unity`](../tools/unity.md) (**32,856** tokens, 50 tools). After `hardfence mcp-diet` folding, all three collapse to the same **387 tokens/turn**.

### 4. Does `hardfence` require running Unreal Editor during `uvx hardfence mcp-audit`?
If your configured MCP server wraps a standalone Python script (`unreal_mcp_server_advanced.py`) that registers tools before connecting to the Unreal C++ plugin socket, `mcp-audit` reads `tools/list` immediately. If your server delays registration until the editor socket responds, keep Unreal Editor open when auditing.

---

## Related Benchmarks
- [50 MCP Tools Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token Benchmark](../tools/unity.md)
- [Blender MCP Token Benchmark](../tools/blender.md)
- [After Effects MCP Token Benchmark](../tools/after-effects.md)
- [English Benchmark Index](../index.md)
