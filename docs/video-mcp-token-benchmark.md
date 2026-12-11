# AI Video Editing via MCP (DaVinci Resolve, AE, PR): Why Token Bills Explode & 6 Tools Compared

Wiring an AI coding agent directly into a non-linear editor (NLE) or motion-graphics compositor via the Model Context Protocol (MCP) changes how automated post-production pipelines are built. Instead of copy-pasting ExtendScript snippets or Python console commands by hand, an agent in Claude Code, Cursor, Codex CLI, or Antigravity can inspect a timeline, batch-conform clips, adjust color nodes, and trigger frame renders in a single loop.

Then you inspect your API usage dashboard. On a real video production workstation running five active MCP servers, every new session consumes **99,331 input tokens on Turn 1**—before you even type `"hi"`. Add a local ComfyUI MCP bridge, and the cold-start baseline crosses **118,000 tokens per turn**. This article breaks down a reproducible workstation audit, separates the two distinct layers of MCP token consumption in video workflows, and compares six real tools engineered to fix them.

> **Disclosure:** I am the author of `hardfence` (MIT open-source). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links, and all local benchmark numbers can be reproduced offline via CLI.

---

## The Open-Source Video MCP Ecosystem & Workstation Benchmark

Over the past year, open-source maintainers have built mature MCP bridges across the major desktop post-production tools:

- **DaVinci Resolve:** [`samuelgursky/davinci-resolve-mcp`](https://github.com/samuelgursky/davinci-resolve-mcp), [`lordhoell/davinci-resolve-mcp`](https://github.com/lordhoell/davinci-resolve-mcp), and [`hoyt-harness/davinci-mcp-professional`](https://github.com/hoyt-harness/davinci-mcp-professional) wrap Blackmagic Design's Python scripting API to expose project management, Media Pool bins, timeline assembly, markers, Color page grading, Fusion comps, and Deliver render queues.
- **Adobe Premiere Pro:** [`ayushozha/AdobePremiereProMCP`](https://github.com/ayushozha/AdobePremiereProMCP) and [`hetpatel-11/Adobe_Premiere_Pro_MCP`](https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP) connect MCP clients to Premiere Pro via CEP/ExtendScript bridges to automate sequence edits, audio adjustments, caption tracks, and exports.
- **Adobe After Effects:** [`kumoproductions/mcp-aftereffects`](https://github.com/kumoproductions/mcp-aftereffects) (file-based IPC) and [`LiamcKerr/after-effects-mcp`](https://github.com/LiamcKerr/after-effects-mcp) (CEP/ExtendScript) expose composition hierarchies, undo-grouped layer edits, keyframe easing curves, expressions, and single-frame preview renders.

In practice, an AI video workstation rarely runs an NLE bridge in isolation. It typically runs alongside a generative asset server, a timeline helper, browser automation for asset verification or publishing, and persistent project memory.

Running an offline `tools/list` schema audit (`uvx hardfence mcp-audit`) against a daily-driver macOS video production workstation yields the following baseline:

| MCP Server | Role in Video Pipeline | Exposed Tools | Upfront Schema Tokens / Turn | Avg Tokens / Tool |
| :--- | :--- | :---: | :---: | :---: |
| `davinci-resolve` | NLE timeline, Color, Media Pool, Deliver | 37 | 39,780 | 1,075 |
| `libtv` | Generative video/image canvas & storyboards | 70 | 38,413 | 549 |
| `chrome-devtools` | Browser inspection & publishing verification | 33 | 9,165 | 278 |
| `editroom` | Timeline cut assembly & audio/caption helpers | 44 | 8,502 | 193 |
| `gbrain` | Project knowledge base & script memory | 9 | 3,471 | 386 |
| **Subtotal (5 active servers)** | **Standard production stack** | **193** | **99,331** | **515** |
| *(Optional)* `comfy-mcp` | Local ComfyUI node workflow execution | +39 | ≈ +19,341 | ~496 |
| **Expanded Total (6 servers)** | **Full local NLE + node generation stack** | **232** | **>118,000** | **~512** |

Before the agent reads a single script file or inspects one timeline track, nearly **100,000 tokens** (almost half of a standard 200k context window) are already occupied by static JSON Schema definitions.

---

## Why Video MCP Bills Explode: Schema Bloat vs. Response Bloat

To reduce token spend without breaking agent reliability, you have to separate two orthogonal cost layers. Tools that solve Layer 1 rarely solve Layer 2, and vice versa.

### Layer 1: Upfront Schema Bloat (`tools/list` Cold-Start & Cache-Miss Tax)

Standard MCP clients call `tools/list` on every connected server at startup and inject the full JSON Schema array into the model's system prefix. Video editing MCPs are unusually dense here. While a simple filesystem tool takes ~120 tokens to describe, `davinci-resolve` averages **1,075 tokens per tool** (`39,780` tokens across `37` tools). NLE tools require nested parameter schemas for SMPTE timecodes, track types, LUT and CDL color structs, render codec enums, and safety docstrings warning the model not to overwrite active timelines.

A common assumption is that provider **Prompt Caching** makes upfront schema bloat negligible. In interactive video editing, prompt caching softens the cost during rapid back-and-forth bursts, but fails in three common scenarios:

1. **Cold starts and subagent spawns:** Every fresh session, parallel subagent, or CLI one-shot pays full uncached input rates (or cache-write surcharges) on the entire 99,331-token tool block.
2. **TTL expiry during renders and playback:** Standard prompt caches expire after 5 minutes of inactivity. Pausing for 6 minutes to watch a DaVinci Resolve ProRes render, review color scopes, or scrub an After Effects RAM preview invalidates the cache—turning your next one-line prompt into another full 99,331-token cache write.
3. **Attention dilution:** Even when cached tokens are cheaper in dollars, those 193–232 tool definitions still sit inside the active attention window, degrading tool-selection accuracy and accelerating context compaction.

### Layer 2: Runtime Response Bloat (`tools/call` Payload Snowball)

Once the agent actually invokes an NLE or compositor tool, a second cost mechanism takes over. Video projects are deeply hierarchical state machines:

- Querying a 90-second edit via `get_timeline_items` can return hundreds of clip objects containing source file paths, frame offsets, track indices, and transition metadata.
- Inspecting an After Effects composition dumps nested layer trees, transform matrices, expression strings, and keyframe arrays.
- Listing a Media Pool bin or returning verbose frame-inspection payloads injects tens of kilobytes of repetitive JSON keys directly into the message transcript.

Unlike ephemeral log output in a terminal, every `tools/call` result appended to the conversation history is **replayed on every subsequent turn** until context compaction summarizes or drops earlier context.

---

## 6 MCP Token-Reduction Tools Compared

Six actively maintained approaches address MCP token overhead from different architectural angles: five focus primarily on **Layer 1 (Schema Bloat)** via lazy discovery or workspace isolation, while one focuses specifically on **Layer 2 (Response Bloat)** via lossless output serialization.

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://docs.anthropic.com/en/docs/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront schema reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero external proxy; native first-party integration |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70–97% upfront schema reduction | Rust core; Python / TS / Rust packages + CLI | Mature multi-level compression + Streamable HTTP/OAuth support |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local proxy daemon | Built-in Tool Poisoning Attack (TPA) quarantine & approval gates |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Docker / Node.js gateway + Web GUI | Visual Web UI with isolated workspaces (e.g., Video vs. Coding) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any MCP client | 40–80%+ on verbose JSON outputs | Local transparent MCP proxy | Lossless structural compression on timeline/layer JSON dumps |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **99.6%** on testbed (99,331 → 387 tok/turn) | Pure Python 3.11+ stdlib, 0 external deps | Zero-dep offline BM25 proxy + session `token-autopsy` & local hooks |

### 1. Anthropic Native Tool Search (`defer_loading: true`)

- **Documentation:** [Anthropic Tool Search Tool](https://docs.anthropic.com/en/docs/build-with-claude/tool-use/tool-search-tool)
- **How it works:** Instead of injecting every tool definition into the initial prompt, Anthropic's API and Claude Code support marking non-essential tools with `defer_loading: true` alongside a server-side BM25 or regex Tool Search tool. Claude sees only core tools upfront and queries matching schemas on demand during execution.
- **Strengths:** Zero third-party proxy, zero extra subprocesses, and native handling of prompt-cache boundaries inside Claude's runtime. Delivers roughly **~85% upfront token reduction** on large MCP catalogs out of the box.
- **Honest Tradeoffs:** Strictly tied to Anthropic's ecosystem. If you run the same `.mcp.json` servers across Cursor, Codex CLI, Antigravity, or non-Claude models, `defer_loading` does not carry over. It also does not compress verbose `tools/call` JSON outputs.
- **Best For:** Teams standardized exclusively on Claude Code or direct Anthropic API integrations who want zero local middleware.

### 2. Atlassian Labs `mcp-compressor`

- **Repository:** [`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)
- **How it works:** Built in Rust with official bindings and CLI distributions for Python, TypeScript, and Rust, `mcp-compressor` wraps noisy upstream MCP servers behind a compact façade (`get_tool_schema` + `invoke_tool`) with configurable multi-level description compression.
- **Strengths:** Achieves **70–97% upfront schema savings** across any MCP-compatible client. Because Atlassian designed it for massive enterprise toolsets (Jira, Confluence, Bitbucket), it includes strong production ergonomics, including standalone CLI proxy mode, Streamable HTTP backend support, and OAuth handling.
- **Honest Tradeoffs:** Intentionally scoped as a single-purpose MCP schema compressor with compiled/external package dependencies; it does not inspect local agent session transcripts for non-MCP context leaks or compress massive JSON response payloads.
- **Best For:** Cross-client workflows needing a battle-tested, language-flexible drop-in schema proxy—especially when bridging both local `stdio` video tools and remote HTTP MCP gateways.

### 3. `mcpproxy-go`

- **Repository:** [`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)
- **How it works:** A compiled Go local proxy that sits between your AI client and upstream MCP servers, indexing tool catalogs behind fast local BM25 discovery while scanning and quarantining untrusted tool descriptions.
- **Strengths:** Pairs token reduction with active security policy enforcement. Its standout feature is **Tool Poisoning Attack (TPA) quarantine**—preventing malicious or mutated third-party MCP tool docstrings from injecting hidden instructions into your agent's system prompt, backed by explicit execution approvals and audit logs.
- **Honest Tradeoffs:** Operating a compiled Go daemon lifecycle and quarantine workflow adds configuration weight if you only run trusted local NLE scripts and want a minimal zero-dependency Python CLI wrapper.
- **Best For:** Security-conscious engineers mixing local creative bridges with third-party community MCP servers who want BM25 discovery and TPA quarantine in one binary.

### 4. MetaMCP

- **Repository:** [`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)
- **How it works:** An open-source Node.js/Docker MCP aggregator, middleware layer, and gateway managed through a browser-based Web GUI. It lets you organize servers into logical namespaces and workspaces exposed through unified endpoints.
- **Strengths:** Clean **Workspace isolation**. Instead of leaving DaVinci Resolve, LibTV, and ComfyUI permanently wired into your daily software-engineering profile, you can maintain a dedicated `"Video Production"` workspace and a separate `"Backend Coding"` workspace, toggling profiles visually without hand-editing JSON files.
- **Honest Tradeoffs:** Requires Docker/Node.js (and backing database containers) running continuously, and relies on manual workspace switching rather than automatic per-turn schema folding—meaning inside your `"Video Production"` workspace, all active video tools still load upfront unless combined with lazy discovery.
- **Best For:** Multi-project creators who prefer a visual dashboard to isolate video-editing MCP suites from day-to-day coding servers.

### 5. Terse

- **Repository:** [`inth3shadows/terse`](https://github.com/inth3shadows/terse)
- **How it works:** Unlike the tools above, Terse sits in the MCP transport path specifically targeting **Layer 2 (Response Bloat)**. It intercepts verbose `tools/call` outputs and applies lossless structural serialization—stripping repeated object keys and redundant JSON punctuation into a denser representation that LLMs read natively.
- **Strengths:** Cuts tool response payloads by **40–80%+** without losing a single frame number, clip ID, or keyframe value. In NLE and After Effects workflows where array-of-object payloads (`clips`, `layers`, `markers`, `keyframes`) dominate mid-session context growth, Terse directly slows down transcript snowballing.
- **Honest Tradeoffs:** Does not fold upfront `tools/list` schemas. Used alone on our 5-server workstation, you would still pay the 99,331-token cold-start schema tax. It is complementary to schema folding, not a replacement for it.
- **Best For:** Stacking behind a Layer 1 schema proxy whenever your Resolve, Premiere, or After Effects tools return large structured JSON trees.

### 6. `hardfence` (`mcp-diet` + `token-autopsy`) *(Author Project)*

- **Repository:** [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)
- **How it works:** An MIT-licensed local control plane written strictly in **Python 3.11+ standard library** (zero external PyPI dependencies, AST-audited for zero outbound network calls). Its `mcp-diet` stdio proxy collapses upstream servers behind two compact meta-tools (`mcp_discover` + `mcp_invoke`) powered by `<0.2ms` in-memory BM25 search. On the 5-server video workstation above, it folds upfront schemas from **99,331 → 387 tokens/turn (-99.6%)** and enforces a deterministic `>16KB` response truncation rail. It pairs with `token-autopsy` (offline session billing attribution and prompt-cache collapse detection) plus three deterministic local hooks (`egress-shield`, `atomic-edit-guard`, and `slop-gate`).
- **Strengths:** Zero dependency supply-chain surface, cross-client support across Claude Code, Cursor, Codex CLI, and Antigravity, instant offline auditing, and protection against runaway multi-megabyte tool dumps crashing a session.
- **Honest Tradeoffs:** `stdio`-only today (no Web GUI and no remote Streamable HTTP/OAuth proxy), requires Python 3.11+ installed locally, and truncates oversized `>16KB` responses as a hard safety ceiling rather than performing Terse-style lossless structural serialization on medium-sized JSON outputs.
- **Best For:** Engineers who want an air-gapped, zero-dependency local `stdio` proxy plus offline session token diagnostics and deterministic coding guardrails in one CLI.

---

## Which Tool Should You Pick? (Decision Matrix)

There is no single universal winner because each tool optimizes for a different operational constraint:

1. **You only use Claude Code or the Claude API:** Start with **Anthropic Native Tool Search (`defer_loading: true`)**. You get ~85% upfront savings with zero extra moving parts.
2. **You use multiple clients (Cursor, Codex, Claude, Antigravity) and connect to remote HTTP/OAuth MCPs:** Pick **Atlassian Labs `mcp-compressor`**. Its Rust core and HTTP/OAuth support handle hybrid local + cloud catalogs cleanly.
3. **You pull unvetted community MCPs and want prompt-injection quarantine:** Pick **`mcpproxy-go`** for local BM25 discovery combined with Tool Poisoning Attack (TPA) quarantine.
4. **You want a visual dashboard to separate Video Editing from Software Engineering:** Pick **MetaMCP** and split your servers into isolated workspaces.
5. **Your upfront schemas are already folded, but timeline/layer JSON dumps still bloat long edits:** Add **Terse** on your NLE servers to losslessly compress `tools/call` responses by 40–80%+.
6. **You want a zero-dependency, offline Python stdlib `stdio` proxy (-99.6% schema folding) plus session log auditing:** Pick **`hardfence`** (and consider stacking **Terse** upstream on heavy NLE bridges if you rely on full lossless timeline dumps under 16KB–50KB).

---

## 60-Second Self-Audit Playbook

Before installing any permanent proxy or rewriting configs, measure your actual cold-start baseline offline. Guesswork usually blames the wrong server.

**Step 1: Audit your active MCP schema footprint (read-only, zero network calls)**

If you have `uv` (or Python 3.11+) installed, run a non-destructive audit against your existing client configuration (`.mcp.json`, `~/.claude.json`, or `~/.cursor/mcp.json`):

```bash
uvx hardfence mcp-audit
```

This spawns each configured local `stdio` MCP server, queries `tools/list` once, estimates token weight per server and per tool, and prints a ranked table showing exactly where your Turn-1 budget goes (for example, revealing that `davinci-resolve` alone accounts for 39,780 tokens across 37 tools).

**Step 2: Attribute historical session burn (Schema Bloat vs. Response Bloat)**

If your token bills are high even with a small MCP list, check whether prompt-cache collapses or giant tool responses are the real culprit:

```bash
uvx hardfence autopsy --days 7
```

- If **cold-start prefix & cache-miss tokens** dominate: deploy a Layer 1 folder (`defer_loading: true`, `mcp-compressor`, `mcpproxy-go`, or `hardfence add mcp-diet`).
- If **mid-session `tools/call` payloads** (such as full timeline or AE layer dumps) dominate: wrap your NLE server with **Terse**, or filter NLE queries by track index and timecode range rather than dumping entire sequences.

---

## Frequently Asked Questions (FAQ)

### 1. Why do DaVinci Resolve, Premiere Pro, and After Effects MCP servers use so many tokens?
Video editing MCP servers expose wide APIs (30–70+ tools per server) with deeply nested JSON Schemas describing SMPTE timecodes, tracks, color LUT/CDL parameters, keyframes, and render presets—averaging **500–1,075 tokens per tool**. When multiple servers stay mounted simultaneously (e.g., Resolve + LibTV + EditRoom + ComfyUI), upfront `tools/list` schemas alone consume **99,000–118,000+ input tokens per turn** before any prompt is sent, and runtime `tools/call` timeline/layer dumps snowball across subsequent turns.

### 2. Doesn't Anthropic/OpenAI Prompt Caching already solve MCP token bloat?
Prompt caching reduces per-turn cost during rapid back-and-forth exchanges, but video editing breaks cache locality constantly: 5-minute TTL expirations while watching a render or RAM preview, host NLE restarts that reorder MCP tool schemas, subagent spawns, and automatic context compactions all trigger full cache misses or expensive cache writes. Folding upfront schemas from ~100k to <400 tokens removes the cache-cliff blast radius altogether and keeps tool-selection accuracy high.

### 3. Does folding MCP tools behind a lazy proxy slow down the agent or hurt accuracy?
Local BM25 lookup latency is sub-millisecond (under `0.2ms` in `mcp-diet`), so the compute overhead is negligible. The only runtime tradeoff is one lightweight discovery call (`mcp_discover` / `get_tool_schema`) the first time an agent needs a specific tool in a session. Across a 30–50 turn editing session, paying a few hundred tokens on demand instead of ~100k tokens upfront cuts total input overhead by an order of magnitude—and presenting 2–4 relevant schemas instead of 193 reduces parameter hallucinations.

### 4. Should I choose Terse or a schema-folding proxy like `mcp-compressor` / `mcp-diet`?
They solve **orthogonal problems** and can be stacked together. Schema folders (`defer_loading: true`, `mcp-compressor`, `mcpproxy-go`, `hardfence mcp-diet`) eliminate **Layer 1 cold-start schema bloat** (`tools/list`). **Terse** eliminates **Layer 2 runtime response bloat** (`tools/call`) by losslessly compressing huge structured JSON outputs (timeline clips, AE layer trees) by 40–80%+. Heavy post-production pipelines benefit from both.

### 5. What is the fastest way to check how many tokens my own DaVinci / AE / PR MCP setup burns?
Run `uvx hardfence mcp-audit` in a terminal while your NLE host (DaVinci Resolve, Premiere Pro, or After Effects) is open. It probes your local `stdio` MCP config read-only with zero network calls and prints a ranked token breakdown per server so you can decide whether to enable Anthropic `defer_loading: true`, wrap heavy servers behind a folding proxy, or isolate workspaces with MetaMCP.