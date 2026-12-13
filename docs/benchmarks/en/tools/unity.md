[简体中文](../../zh-CN/tools/unity.md)

# Unity MCP (`CoplayDev/unity-mcp`) Token Benchmark: 50 Mega-Tools, 446 `anyOf` Wrappers, and Layer 2 Scene Traps

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of `hardfence` (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). All six token-reduction solutions below are evaluated fairly with their real tradeoffs, and every benchmark figure can be audited offline via `uvx hardfence mcp-audit`.

Connecting an AI coding agent to the Unity Editor via MCP lets Claude Code, Cursor, Codex CLI, or Antigravity inspect scenes, tune URP/HDRP volumes, wire physics, assemble UI Toolkit layouts, and bridge Blender assets. Yet teams integrating [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) soon discover its schema resists naive trimming: **50 action-dispatched mega-tools** consume **32,856 raw tokens per turn** (**657 avg tokens/tool**), and contract-preserving minification still leaves **22,309 tokens (`67.9%`)**. Understanding why requires inspecting how Pydantic/FastMCP serializes nullable parameters—and how `batch_execute`, `mcpforunity://` URIs, and runtime captures affect session burn.

---

## Measurement Scope & Provenance Badge

| Field | Verified Value |
| :--- | :--- |
| **Measurement Source** | **Public Repo Schema Extraction** (`public_repo_extracted`) |
| **Evidence Reference** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) (branch `beta`, commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`, `Server/src/services/tools/*.py`) |
| **Exposed Tool Count** | **50 tools** |
| **Raw Schema Tokens / Turn** | **32,856 tokens** (**657 avg tokens/tool**) |
| **Minified Schema Tokens** | **22,309 tokens** (`67.9%` of raw; `-32.1%`) |
| **Folded (`hardfence mcp-diet`)** | **387 tokens/turn** (**`-98.8%`** vs. raw) |
| **Bloat Diagnosis Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` |
| **Token Estimation Formula** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Provenance Boundary:** Unlike local stdio probes on installed desktop apps, `unity` metrics above are **Public Repo Schema Extraction** computed directly from the pinned `CoplayDev/unity-mcp` `beta` commit (`Server/src/services/tools/*.py`) using `hardfence`'s deterministic token estimator.

In multi-server creative workstations, Unity rarely runs alone. On our 5-server baseline (`davinci-resolve`: 37 / `39,780`; `libtv`: 70 / `38,413`; `chrome-devtools`: 33 / `9,165`; `editroom`: 44 / `8,502`; `gbrain`: 9 / `3,471`), **193 resident tools burn 99,331 tokens/turn** before adding `comfy-mcp` (`39` tools ≈ `19,341` tokens/turn; `17,510` live v0.10.0) or Unity's `32,856` tokens. Folding behind lazy BM25 collapses upfront `tools/list` to **387 tokens/turn** (`-99.6%` on the 5-server stack; `-98.8%` for Unity).

---

## Layer 1 Anatomy: Why Mega-Tools Still Burn 32,856 Tokens (and Resist Minification)

At first glance, `CoplayDev/unity-mcp` avoids the tool-count sprawl seen in 200+ tool servers by grouping operations behind an `action` enum inside 50 domain-specific mega-tools (`manage_physics`, `manage_ui`, `manage_graphics`, `manage_camera`, `manage_gameobject`, `manage_prefabs`, `manage_probuilder`, `manage_sprite`, `blender_bridge`). However, inspecting the extracted schemas reveals why consolidating into 50 mega-tools merely shifts the bloat from **tool count** to **parameter union density**:

| Rank | Tool Name | Raw Tokens | Minified Tokens | Retained % | Structural Bloat Driver |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2,332** | **2,162** | `92.7%` | 53 properties, **52 `anyOf[..., null]`** wrappers, 21-item `action` enum, compact 501-char top description |
| 2 | `manage_ui` | **2,081** | **1,246** | `59.9%` | 30 properties, **29 `anyOf`** wrappers, 14 `action` enums, 1,469-char UI Toolkit docstring |
| 3 | `manage_graphics` | **1,928** | **1,549** | `80.3%` | 42 properties, **41 `anyOf`** wrappers covering URP/HDRP volume, skybox, baking, and stats |
| 4 | `manage_camera` | **1,721** | **903** | `52.5%` | 19 properties, **18 `anyOf`** wrappers, 2,200-char Cinemachine + multiview screenshot guide |
| 5 | `blender_bridge` | **1,592** | **880** | `55.3%` | 20 properties, **19 `anyOf`** wrappers, 10 `action` enums, 2,145-char Blender socket workflow |

Notice `manage_physics`: minifying prose drops it from `2,332` to `2,162` tokens—barely **7.3%**. Across all 50 tools, `unity.json` contains **446 `anyOf` wrappers** (`52` in `manage_physics`, `41` in `manage_graphics`, `29` in `manage_ui`, `28` in `manage_gameobject`, `19` in `blender_bridge`, `18` in `manage_camera`). Because FastMCP/Pydantic serializes `Optional[T]` as `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}`, contract-preserving minifiers retain property keys, unions, enums, and depth-2 hints, leaving **22,309 tokens (`67.9%`)** pinned per turn. Only **on-demand folding (`387` tokens, `-98.8%`)** keeps unused mega-tools out of Turn 1. Meanwhile, `blender_bridge` (`1,592` raw) connects via socket (`127.0.0.1:9876`) to BlenderMCP for GLB/FBX export and comparison screenshots—paired closely with our [Blender MCP benchmark](../tools/blender.md).

---

## Layer 2 Cost Mechanics: Built-In Mitigations vs. Remaining Traps

`CoplayDev/unity-mcp` includes three smart Layer 2 mitigations:
1. **`batch_execute` (`324` raw tokens):** Packs `commands[]` (`parallel`, `fail_fast`, `max_parallelism`) into one MCP call, cutting round-trip and history-replay overhead by 10–100x.
2. **`find_gameobjects` (`353` raw tokens):** Returns paginated IDs (`page_size` 50, `cursor`) instead of full component trees.
3. **`mcpforunity://` URIs & depth bounds:** Delegates inspection to `mcpforunity://editor/state`, `mcpforunity://path/Assets/...`, `mcpforunity://scene/gameobject/{id}`, `.../components`, and `.../component/{name}`, while `manage_scene` exposes `max_nodes`, `max_depth`, `max_children_per_node`, and `page_size`.

Four **Layer 2 response traps** still spike session burn: `manage_camera` multiview screenshots (`include_image=true`, `batch='surround'` 6-angle or `'orbit'` grids), `manage_ui` (`render_ui` base64 PNGs / `get_visual_tree`), unbounded `manage_scene(action='get_hierarchy')`, and `manage_profiler` memory/counter snapshots.

---

## Fair Comparison: 6 MCP Token-Reduction Solutions for Unity Workflows

No single tool eliminates both Turn-1 schema weight and Layer 2 payload bloat across every client. Here is how six real, verifiable solutions compare:

| Solution | Primary Layer | Client & Transport Support | Savings / Mechanism | Honest Tradeoffs & Requirements |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Claude API & Claude Code only | **~85%** upfront reduction via server-side regex/BM25 `defer_loading: true` | Vendor-locked to Anthropic; does not carry to Cursor/Codex/Antigravity; no Layer 2 response compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Layer 1 + opt-in cap | Any MCP client (`stdio`, `streamable-http`, `sse`, OAuth) | **70%–97%** upfront via `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Relies on compiled Rust/PyO3/napi-rs native bindings; no offline session cache-collapse autopsy |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Layer 1 + Security | Any MCP client (`stdio`, `streamable-http`, `sse`) | BM25 lazy discovery + Tool Poisoning Attack (TPA) quarantine & SARIF | Go daemon + embedded Web UI + quarantine approval adds ops weight for solo Unity devs; no lossless Layer 2 compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Layer 1 (Workspace Isolation) | Any MCP client (`stdio`, `streamable-http`, `sse`) | Isolates Unity tools into a dedicated Workspace via Web GUI | Requires Docker/Node.js + DB; no per-turn folding *inside* an active Unity workspace; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Layer 2 (`tools/call`)** | Any `stdio` MCP client (stackable) | **40%–80%+** lossless JSON compression (`__terse_dict__` / `__terse_table__`; 59.1% on GitHub API) | **Does not fold Layer 1 schemas**—Unity's 32,856 upfront tokens stay untouched unless stacked with a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(author)* | Layer 1 + `16KB` cap + Audit | Any `stdio` MCP client | **`32,856 → 387` tok/turn (`-98.8%`)** via `<0.2ms` BM25 + `16KB` cap + offline autopsy | **`stdio`-only** (no Web GUI, no remote Streamable HTTP/OAuth); requires **Python >=3.11**; hard `16KB` truncation rather than Terse lossless serialization |

### Architectural Takeaways for Unity Teams

- **Local `stdio` across Cursor, Claude Code, Codex CLI, or Antigravity:** Both `mcp-compressor` and `hardfence` (`mcp-diet`) collapse Unity's `32,856` tokens into a compact discovery/invoke micro-kernel (`387` tokens/turn in `hardfence`, zero external deps on Python `>=3.11`).
- **Remote HTTP/SSE, OAuth, or TPA security quarantine:** Pick **Atlassian `mcp-compressor`** (Streamable HTTP + OAuth) or **`mcpproxy-go`** (Go daemon + TPA quarantine).
- **Deep scene hierarchies or profiler JSON:** Stack **Terse** under your Layer 1 folder for `40%–80%+` lossless compression, whereas `hardfence` enforces a `16KB` (`16,384 B`) truncation cap with pagination hints.

---

## 60-Second Self-Audit & Decision Matrix

```bash
# 1. Measure Turn-1 schema tax across Unity and all connected stdio servers
uvx hardfence mcp-audit

# 2. Check whether past sessions burned budget on cache collapses or oversized outputs
uvx hardfence autopsy --days 7
```

| Your Unity Workflow Scenario | Recommended Setup |
| :--- | :--- |
| Solo Unity + Blender dev on Claude Code only | **Anthropic `defer_loading: true`** (zero proxy) or **`hardfence mcp-diet`** if mixing Cursor/Codex |
| Multi-client studio (`Cursor` + `Claude Code` + `Antigravity`) on local `stdio` | **`hardfence`** (`387` tok/turn + `16KB` rail + `token-autopsy`) or **`mcp-compressor`** |
| Mixed local Unity + remote HTTP/OAuth team servers | **`Atlassian mcp-compressor`** or **`mcpproxy-go`** (if pulling untrusted community MCPs) |
| Heavy `manage_scene` / `manage_profiler` JSON inspection sessions | **Layer 1 folder + `Terse`** (lossless Layer 2 compression) + `batch_execute` + `mcpforunity://` URIs |

---

## Frequently Asked Questions (FAQ)

### 1. Why didn't `CoplayDev/unity-mcp`'s 50-tool consolidation eliminate Layer 1 bloat?
Consolidating actions into 50 mega-tools kept the tool count low, yet packed 19–53 optional arguments per tool under **446 `anyOf[..., null]`** unions. Minification retains **22,309 tokens (`67.9%`)**, making lazy BM25 folding (`387` tokens, `-98.8%`) far more effective than prose trimming.

### 2. Does folding Unity MCP break `batch_execute` or `mcpforunity://` URIs?
No. Once `mcp_discover` retrieves `batch_execute` or `find_gameobjects`, `mcp_invoke` forwards identical JSON parameters, and `mcpforunity://scene/gameobject/{id}` resources remain accessible without loading all 50 schemas upfront.

### 3. When should I use `Terse` vs. `hardfence` on Unity MCP?
Use `hardfence mcp-diet` (or `mcp-compressor` / `defer_loading`) to cut **32,856 Layer 1 tokens** to **387 tokens/turn**. Stack **Terse** when pulling large `manage_profiler` or `manage_scene` JSON trees where lossless compression beats `hardfence`'s `16KB` truncation cap.

### 4. How does Unity MCP compare to Unreal Engine MCP on token weight?
`CoplayDev/unity-mcp` is nearly **3x heavier** upfront than `flopperam/unreal-engine-mcp` (**32,856** tokens / 50 tools vs. **11,588** tokens / 43 tools) due to Unity's dense `anyOf` unions. See our [Unreal Engine MCP benchmark](../tools/unreal-engine.md).

---

## Related Benchmarks
- [50 MCP Tools Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Unreal Engine MCP Token Benchmark](../tools/unreal-engine.md)
- [Blender MCP Token Benchmark](../tools/blender.md)
- [Figma MCP Token Benchmark](../tools/figma.md)
- [English Benchmark Index](../index.md)
