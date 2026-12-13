[简体中文](../../zh-CN/tools/figma.md)

# Figma MCP (`GLips/Figma-Context-MCP`) Token Benchmark: Why a 1,141-Token Schema Still Blows Up Context at Layer 2

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of `hardfence` (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Every solution below is evaluated fairly with its real tradeoffs, including where `hardfence` offers low standalone ROI—and all local probe figures can be reproduced offline via `uvx hardfence mcp-audit`.

If you only look at Turn-1 schema weight, [`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP) (`figma-developer-mcp`) looks like the cleanest creative MCP server in our entire 50-tool benchmark. Probed live over local `stdio`, it exposes just **2 tools** totaling **1,141 raw tokens per turn** (**570 average tokens/tool**).

That leads directly to an honest engineering conclusion: **if you run Figma MCP standalone, Layer 1 schema folding delivers modest ROI**—collapsing `1,141 → 387` tokens saves only **754 tokens per turn (`-66.1%`)**, which barely offsets an extra `mcp_discover` round-trip. Figma's real context killer sits almost entirely in **Layer 2 (`tools/call`)**: unbounded `get_figma_data` node-tree traversals and instance override chains that flood coding sessions with tens of thousands of tokens of repetitive JSON layout trees.

---

## Measurement Scope & Provenance Badge

| Field | Verified Value |
| :--- | :--- |
| **Measurement Source** | **Local Workstation Probe** (`local_measured`) |
| **Evidence Reference** | Local stdio probe (`mcp_probe.probe_server`): `npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **Exposed Tool Count** | **2 tools** |
| **Raw Schema Tokens / Turn** | **1,141 tokens** (**570 avg tokens/tool**) |
| **Minified Schema Tokens** | **541 tokens** (`47.4%` of raw; `-52.6%`) |
| **Folded (`hardfence mcp-diet`)** | **387 tokens/turn** (**`-66.1%`** vs. raw) |
| **Bloat Diagnosis Tags** | `Deep schemas` |
| **Token Estimation Formula** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Provenance Boundary:** Unlike repository-extracted estimates, `figma` metrics above are **Local Workstation Probe** measurements captured directly from the live `figma-developer-mcp` `tools/list` JSON-RPC response on macOS.

---

## Layer 1 Breakdown: Standalone Modesty vs. Multi-Server Stack Economics

Here is the complete 2-tool breakdown from the probed `figma.json` snapshot:

| Rank | Tool Name | Raw Tokens | Minified Tokens | Retained % | Schema Structure & Notes |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45.5%` | Nested `nodes[]` item object with 8 properties (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, `cropTransform` 2D matrix, `requiresImageDimensions`, `filenameSuffix`), regex patterns, `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52.1%` | Only 3 parameters (`fileKey`, `nodeId`, `depth`); tiny Layer 1 surface, massive Layer 2 blast radius |

### When Layer 1 Folding Does—and Does Not—Pay Off for Figma
- **Standalone Figma session:** Folding `1,141` tokens down to `387` removes only **754 tokens/turn**. On a 2-tool server, adding a `mcp_discover` indirection step just to save 754 tokens is rarely worth the extra round-trip unless you are squeezing an ultra-tight local context budget.
- **Multi-server workstation stack:** Figma rarely runs alone during UI engineering or design-to-engine handoffs. On our 5-server workstation baseline (`davinci-resolve`: 37 / `39,780`, `libtv`: 70 / `38,413`, `chrome-devtools`: 33 / `9,165`, `editroom`: 44 / `8,502`, `gbrain`: 9 / `3,471`), **193 tools consume 99,331 tokens/turn** before adding `comfy-mcp` (`39` tools ≈ `19,341` tokens/turn; `17,510` on live v0.10.0 telemetry) or [`unity`](../tools/unity.md) (`32,856` tokens). Inside a multi-server `mcp-diet` proxy, adding Figma adds **0 marginal Layer 1 tokens** because all upstream servers share the same **387-token** micro-kernel (`-99.6%` on the 5-server baseline).

---

## Layer 2 Anatomy: The Real Context Killer in `get_figma_data`

Even though `get_figma_data` costs only **338 raw tokens** to declare, its schema contains two design choices that routinely cause **Layer 2 (`tools/call`) context explosions** in frontend, Unity UI Toolkit, and After Effects workflows:

1. **`depth` explicitly discourages itself in the prompt:**
   In `figma.json`, `get_figma_data.inputSchema.properties.depth.description` reads verbatim:
   > `"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."`
   Because the schema instructs the AI model *not* to pass `depth` unless told otherwise, calling `get_figma_data` on a multi-screen Figma page or dense component system triggers an **unbounded recursive tree traversal**.
2. **Deeply nested instance override chains (`nodeId`):**
   `nodeId` accepts standard IDs (`1234:5678`) as well as semicolon-delimited instance override paths (`I5666:180910;1:10515;1:10336`). Complex design-system frames packed with nested component instances, auto-layout rules, fills, strokes, typography styles, and vector geometry return massive JSON trees in a single `tools/call` response—and every subsequent CSS, React, or Unity UXML edit turn replays that entire payload in session history.

### Three-Step Mitigation for Figma Design-to-Code Workflows
1. **Pass a specific URL `nodeId` + shallow `depth`:** Avoid calling `get_figma_data` with only `fileKey`. Extract `node-id=...` from the URL, start at `depth: 2`, and fetch leaf frames individually.
2. **Compress node trees losslessly with `Terse`:** Because Figma JSON repeats keys (`id`, `name`, `type`, `layout`, `fills`, `strokes`, `style`, `children`), **Terse** (`__terse_dict__` / `__terse_table__`) cuts payloads by **40%–80%+** without dropping hex colors or spacing.
3. **Use `hardfence`'s `16KB` (`16,384 B`) cap as a circuit breaker:** It blocks runaway full-page dumps from poisoning a 200k window, with the honest tradeoff that clipped tail nodes require follow-up `nodeId` calls rather than lossless retention.

---

## Fair Comparison: 6 MCP Token-Reduction Solutions for Figma Workflows

| Solution | Primary Layer | Client & Transport Support | Relevance to Figma MCP | Honest Tradeoffs & Requirements |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Claude API & Claude Code only | Useful only in huge multi-server Claude catalogs; **does not stop `get_figma_data` Layer 2 dumps** | Anthropic-only; zero Layer 2 response compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Layer 1 + opt-in cap | Any MCP client (`stdio`, `streamable-http`, `sse`, OAuth) | Multi-server Layer 1 folding (`70%–97%`) + **opt-in `--shrinkfit`** (>20k chars recoverable cap) | Relies on compiled Rust/PyO3/napi-rs binaries; no offline `token-autopsy` session replay diagnostics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Layer 1 + Security | Any MCP client (`stdio`, `streamable-http`, `sse`) | BM25 aggregation + TPA security quarantine for multi-server design/dev stacks | Go daemon + Web UI is heavy for solo Figma users; no lossless Layer 2 compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Layer 1 (Workspace Isolation) | Any MCP client (`stdio`, `streamable-http`, `sse`) | Keeps Figma out of backend workspaces; **does not shrink `get_figma_data` JSON** | Requires Docker/Node.js + DB; no per-turn folding or Layer 2 compression; upstream maintenance slowed |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Layer 2 (`tools/call`)** | Any `stdio` MCP client (stackable) | **Highest standalone ROI for Figma**: lossless **40%–80%+** compression on `get_figma_data` JSON trees | Does not fold Layer 1 schemas (minor issue for Figma alone at 1,141 tok, big issue in multi-server stacks unless stacked) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(author)* | Layer 1 + `16KB` cap + Audit | Any `stdio` MCP client | `0` marginal Layer 1 tax in multi-server stacks (`387` tok/turn, `-66.1%` standalone) + **`16KB` circuit breaker** + session autopsy | **`stdio`-only** (no Web GUI/HTTP/OAuth); requires **Python >=3.11**; hard `16KB` truncation clips tail Figma nodes rather than Terse lossless compression |

---

## 60-Second Self-Audit & Decision Matrix

```bash
# 1. Measure whether Figma is a minor Layer 1 item inside a bigger MCP stack
uvx hardfence mcp-audit

# 2. Check if Layer 2 get_figma_data responses are driving your session token burn
uvx hardfence autopsy --days 7
```

| Your Figma MCP Workflow | Recommended Tooling |
| :--- | :--- |
| **Figma MCP alone** (`1,141` tok) converting complex multi-layer frames to UI code | **Terse** (lossless Layer 2 compression) + strict `nodeId` / `depth` scoping |
| **Figma + heavy design/code stack** (`Chrome DevTools`, `Playwright`, `Unity`, `GitHub`) | **Layer 1 folder (`hardfence mcp-diet` / `mcp-compressor`) + `Terse`** stacked |
| **Air-gapped zero-dependency `stdio` safety rail** against accidental full-file dumps | **`hardfence`** (`16KB` cap + `token-autopsy` forensics, pure Python `>=3.11`) |
| **Remote HTTP/SSE design gateway** needing recoverable truncation | **`Atlassian mcp-compressor --shrinkfit`** |

---

## Frequently Asked Questions (FAQ)

### 1. Should I wrap `figma-developer-mcp` in `hardfence mcp-diet` if Figma is my only MCP server?
Usually no for Layer 1 savings alone. Folding `1,141 → 387` saves just `754` tokens/turn while adding an extra `mcp_discover` lookup on first use. Wrap Figma inside `mcp-diet` primarily when it runs alongside heavy servers (such as `unity` `32,856` or `chrome-devtools` `9,165`) or when you specifically want the `16KB` hard safety cap.

### 2. Why is `download_figma_images` (`803` tokens) more than 2x heavier in Layer 1 than `get_figma_data` (`338` tokens)?
`download_figma_images` declares a nested `nodes[]` array schema containing 8 properties (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, 2D `cropTransform` matrix, `requiresImageDimensions`, `filenameSuffix`), regex validation rules, and `$schema` metadata—whereas `get_figma_data` only needs `fileKey`, `nodeId`, and `depth`.

### 3. Why does `get_figma_data` still blow up my context window if its schema is only 338 tokens?
Because the schema warns the model *"Do NOT use [depth] unless explicitly requested"*, agents frequently fetch entire frames or deep instance override chains (`I5666:180910;1:10515;1:10336`) without bounding depth, injecting huge JSON trees into `tools/call` history that replay on every subsequent coding turn.

### 4. Should I use `Terse` or `hardfence` for Figma Layer 2 responses?
If you need **every nested child node preserved losslessly** inside a large component tree, **Terse** is the stronger Layer 2 fit (`40%–80%+` lossless structural compression). If you want an **absolute `16KB` (`16,384 B`) safety ceiling** plus offline `token-autopsy` tracking across a multi-server `stdio` stack, use **`hardfence`** (or stack both together).

---

## Related Benchmarks
- [50 MCP Tools Token Benchmark (Master Table)](../roundups/50-mcp-token-benchmark.md)
- [Video & Creative MCP Token Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token Benchmark](../tools/unity.md)
- [After Effects MCP Token Benchmark](../tools/after-effects.md)
- [Blender MCP Token Benchmark](../tools/blender.md)
- [English Benchmark Index](../index.md)
