# Home Assistant MCP Token Benchmark (`homeassistant-ai/ha-mcp`): 87 Tools, 88,301 Tokens/Turn & 403 `anyOf` Nullable Blocks

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[简体中文](../../zh-CN/tools/home-assistant.md) | [Benchmark Index](../index.md) | [50-Tool Master Table](../roundups/50-mcp-token-benchmark.md) | [Data & Office Roundup](../roundups/data-office-mcp-token-benchmark.md)

> **Disclosure:** I am the author of `hardfence` (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via CLI (`uvx hardfence mcp-audit`).

`homeassistant-ai/ha-mcp` is the **#1 largest schema in all of Category 3 and Category 4**—and the **#2 largest server across our entire 50-tool benchmark**. In a **Public Repo Schema Extraction** of its default catalog (`ENABLE_TOOL_SEARCH=false`), `ha-mcp` registers **87 tools** totaling **88,301 tokens per turn** (`1,015` tokens per tool on average).

That single server consumes **44% of a standard 200k context window on Turn 1** before a single smart-home entity is queried—and exceeds Cursor's 40-tool ceiling by more than double. Notably, `ha-mcp`'s maintainers recognized this footprint and added a native `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) mode; meanwhile, wrapping `ha-mcp` (alongside any other `stdio` MCP servers) inside `hardfence mcp-diet` compresses the entire upfront footprint down to **387 tokens/turn** (**-99.6%**).

---

## Measurement Provenance & Quantitative Summary

| Metric | Extracted Value | Evidence & Methodology Notes |
| :--- | :--- | :--- |
| **Measurement Source** | **Public Repo Schema Extraction** | Static extraction of full FastMCP catalog (`ENABLE_TOOL_SEARCH=false` default) |
| **Target Repository** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp` (`commit 8a94fece772e99be34ad539462a459c8659f5d7e`, `src/ha_mcp/tools/*.py` + `server.py`) |
| **Exposed Tools** | `87` | Multi-domain Home Assistant automation, backup, logs, apps, integrations & entity control |
| **Raw Upfront Schema Tokens** | `88,301` tok/turn | `38,960` top-level `description` (44.1%) + `46,645` `inputSchema` (52.8%) |
| **Average Tokens / Tool** | `1,015` tok | Largest total schema in M3 (`88.3k`) and #2 overall across all 50 benchmarked tools |
| **Minified Schema Tokens** | `30,336` tok/turn | `-65.6%` via `minify_tool_schema()`, yet `30,336` still dwarfs most entire stacks |
| **Folded Tokens (`mcp-diet`)** | **`387`** tok/turn | **99.6% reduction** via `mcp_discover` + `mcp_invoke` micro-kernel |
| **Primary Bloat Drivers** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `403` Pydantic `T \| None` `anyOf` blocks + multi-kilobyte monolithic docstrings |

---

## Why `homeassistant-ai/ha-mcp` Hits 88,301 Tokens (Layer 1 Analysis)

Inspecting `src/ha_mcp/tools/*.py` reveals three compounding structural drivers behind the `88,301`-token Turn-1 bill:

1. **Monolithic multi-mode docstrings (`38,960` top-level tokens = 44.1%):** Rather than separating small actions into lean tools, `ha-mcp` packs sprawling action matrices into single-tool docstrings. `ha_manage_backup` alone reaches **`4,208` raw tokens** because of a **10,176-character (`2,795`-token) top-level docstring** explaining 3 scopes × 9 backup actions. Similarly, `ha_config_set_helper` embeds a `4,136`-char top docstring, `ha_set_integration` embeds `4,018` chars, and `ha_search` embeds `3,457` chars.
2. **403 FastMCP/Pydantic `T | None` nullable `anyOf` wrappers (`46,645` `inputSchema` tokens):** Across `635` properties (`max depth 9`, `41` enums totaling `154` values, `167` `default` values), Python `Optional[...]` typing generates **`411` `anyOf` blocks—`403` of which are verbose `anyOf: [..., {"type": "null"}]` boilerplate**! Paired with giant parameter docstrings (`ha_manage_app` carries `8,670` chars of parameter descriptions; `ha_get_logs` carries `7,367` chars; `ha_get_integration` carries `5,811` chars), even **minification only lowers `ha-mcp` to `30,336` tokens**.
3. **Native `ENABLE_TOOL_SEARCH=true` vs. multi-server folding:** `ha-mcp` itself ships an opt-in `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) flag specifically to mitigate this 80k+ catalog. However, `ENABLE_TOOL_SEARCH=true` only applies inside `ha-mcp`—if your smart-home or homelab agent also mounts GitHub, PostgreSQL, Obsidian, or Playwright, external folding (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, or `defer_loading`) unifies every server behind one discovery layer (`387` tokens total).

### Top 5 Heaviest Tools in `homeassistant-ai/ha-mcp`

| Tool Name | Raw Tokens | Minified Tokens | Primary Schema Bloat Driver |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4,208` | `1,021` | `10,176`-char top docstring (`2,795` tok) covering 3 scopes × 9 backup actions |
| `ha_manage_app` | `3,585` | `1,175` | Depth `9`, `30` props, `23` `anyOf` unions, `8,670` chars of param descriptions |
| `ha_get_logs` | `3,146` | `1,017` | `7,367` chars of parameter prose across system/core/supervisor/addon log modes |
| `ha_get_integration` | `3,054` | `1,133` | `5,811` chars of param descriptions + diagnostics truncation/filtering flags |
| `ha_set_integration` | `2,706` | `842` | `4,018`-char top docstring + nested integration config flow arguments |

---

## Layer 2 Cost Risk: 500–2,000 Entity State Dumps & Unbounded Read Tools

Even with `ENABLE_TOOL_SEARCH=true` or `mcp-diet` shrinking Layer 1 from `88,301` to `387` tokens, **Layer 2 (`tools/call` payload explosions)** can fill a context window in two turns on a real Home Assistant instance:

- **Massive entity catalogs (`ha_get_overview`, `ha_get_state`, `ha_get_history`, `ha_get_logs`, `ha_get_automation_traces`):** Production Home Assistant households commonly manage **500 to 2,000+ entities** (Zigbee sensors, lights, power meters, weather entities, media players). Calling `ha_get_overview`, an unfiltered `ha_get_state`, or an unconstrained `ha_get_history` / `ha_get_logs` injects tens of kilobytes of entity attributes, ISO timestamps, and automation trace trees—and `ha_get_camera_image` / `ha_get_dashboard_screenshot` can attach large binary/image payloads.
- **14 read tools with no `limit`/`offset` parameters:** Tools including `ha_get_app`, `ha_config_get_automation`, `ha_config_get_dashboard`, `ha_config_get_script`, `ha_get_entity`, `ha_list_files`, `ha_config_get_yaml`, and `ha_get_zone` expose no pagination limits in their schemas, returning full YAML/JSON configurations verbatim.

### Practical Layer 2 Mitigations Built into `ha-mcp` + Proxy Controls

1. **Always pass `ha-mcp`'s built-in compact/summary flags:** Use `ha_get_logs(source="system", compact=true, limit=20)`, `ha_get_history(summary=true, limit=50, fields=...)`, and `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)` instead of default full dumps.
2. **Search narrowly before reading entities:** Use scoped `ha_search` queries by domain/area rather than dumping `ha_get_overview` on every session turn.
3. **Turn on `ENABLE_TOOL_SEARCH=true` or wrap with `mcp-diet`:** Never run default `ENABLE_TOOL_SEARCH=false` exposed directly to your LLM (`88,301` tok/turn). Wrapping `ha-mcp` behind `hardfence mcp-diet` drops Turn 1 to **387 tokens** (**-99.6%**) and enforces a hard `>16KB` truncation guard against runaway `ha_get_history` / `ha_get_logs` dumps (stack **Terse** if you need full lossless entity-state tables >16KB compressed).

---

## 6 MCP Token-Reduction Tools Compared for Home Assistant Workflows

| Tool | Primary Target | Client Support | Measured / Reported Savings | Runtime & Setup | Standout Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Claude API & Claude Code only | ~85% upfront reduction | Built-in (`defer_loading: true`), 0 extra processes | Zero local middleware when running Claude Code for HA YAML/automation edits |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Any MCP client | 70%–97% upfront reduction | Rust core; Python / TS / Rust CLI + HTTP | Supports both local `stdio` and remote Streamable HTTP HA instances (`--shrinkfit` >20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | Any MCP client | High upfront reduction via BM25 | Compiled Go local daemon + Web UI | Bypasses Cursor 40-tool ceiling cleanly + TPA security & tool approval controls |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | Any MCP client | Depends on workspace split | Node.js + Docker Compose + Web GUI | Separates `"Smart Home Ops"` from coding workspaces via GUI (still `88k` inside HA workspace unless folded) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | Any stdio MCP client | 40%–80%+ on verbose JSON (59.1% GitHub API) | Python `terse-mcp` transparent proxy | Compresses repetitive 500-entity state/history JSON arrays; does NOT cut `88,301` Layer 1 tax |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `>16KB` cap + Audit | Any stdio MCP client | **99.6%** on HA (`88,301 → 387`); **99.6%** on 5-server baseline (`193` tools, `99,331 → 387`) | Pure Python 3.11+ stdlib, 0 external deps | Collapses 87 tools (`88.3k`) to `387` tok + `>16KB` cap & offline `token-autopsy` |

### Honest Architectural Tradeoffs for `hardfence` on Home Assistant

- **Local `stdio` only (no remote HTTP/OAuth proxy or Web UI):** Many Home Assistant setups run `ha-mcp` inside a remote NAS or Home Assistant Add-on over HTTP/SSE rather than local `stdio`. `hardfence mcp-diet` requires Python `3.11+` and only wraps local `stdio` commands; for remote HTTP/OAuth bridges, use **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, or **`ha-mcp`'s own `ENABLE_TOOL_SEARCH=true`**.
- **Hard `>16KB` truncation vs. lossless entity arrays:** `hardfence` truncates responses over `16KB` with pagination guidance instead of performing **Terse**-style lossless deduplication across large multi-hundred-entity state tables.

---

## 60-Second Self-Audit & Configuration Playbook

```bash
# 1. Verify whether ha-mcp is running with ENABLE_TOOL_SEARCH=false (88,301 tok/turn)
uvx hardfence mcp-audit

# 2. Check 7-day transcripts for 88k cold-start tax or oversized entity history dumps
uvx hardfence autopsy --days 7
```

- **Homelab / Smart-Home + Automation stack:** Combining `homeassistant-ai/ha-mcp` (`88,301` tok) with [n8n MCP](./n8n.md) (`13,530` tok) or [Obsidian MCP](./obsidian.md) (`2,714` tok) exceeds `104,545` tokens raw—wrapping them in `mcp-diet` drops Turn 1 to **387 tokens/turn**.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `homeassistant-ai/ha-mcp` consume 88,301 tokens per turn?
Three factors compound across its `87` tools: massive multi-mode docstrings (`38,960` tokens, led by `ha_manage_backup` at `4,208` tokens with a `10,176`-char description), `635` properties across `46,645` `inputSchema` tokens, and **`403` Pydantic `T | None` `anyOf` nullable wrappers** injected by FastMCP.

### 2. Doesn't `ha-mcp` already have `ENABLE_TOOL_SEARCH=true`?
Yes—when you set `ENABLE_TOOL_SEARCH=true`, `ha-mcp` switches to its `/catalog/search` mode to avoid dumping all `87` schemas upfront (because default `ENABLE_TOOL_SEARCH=false` costs `88,301` tokens). However, native tool search only covers `ha-mcp`; if you run multiple MCP servers together, `hardfence mcp-diet`, `mcp-compressor`, or `mcpproxy-go` unifies all catalogs under a single discovery budget (`387` tokens in `mcp-diet`).

### 3. Does schema minification alone fix `homeassistant-ai/ha-mcp`?
Not enough. Minification drops `ha-mcp` by `65.6%` (`88,301 → 30,336` tokens), but `30,336` tokens across `87` tools still blows past Cursor's 40-tool ceiling and wastes 30k tokens every cold start. Lazy folding (`387` tokens, **-99.6%**) is required.

### 4. How do I stop `ha_get_state` and `ha_get_logs` from blowing up Layer 2 context?
Pass `compact=true` and `limit=20` on `ha_get_logs`, `summary=true` and `fields` on `ha_get_history`, use narrow `ha_search` filters before reading individual entities, and enforce a `>16KB` truncation cap (`hardfence mcp-diet`) or lossless JSON compression (**Terse**).

---

## Related Benchmarks & Navigation

- [Benchmark Index (English)](../index.md)
- [50 MCP Tools Master Token Benchmark Table](../roundups/50-mcp-token-benchmark.md)
- [Database, Knowledge & Office/SaaS MCP Roundup](../roundups/data-office-mcp-token-benchmark.md)
- Peer Tools: [n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
