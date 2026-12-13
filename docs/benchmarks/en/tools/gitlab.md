**Languages:** English | [简体中文](../../zh-CN/tools/gitlab.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# GitLab MCP Token Cost Benchmark: 14,601 Tokens Across 40 Core Tools (and Why Dynamic Toolsets Expand to 288)

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

GitLab workflows span merge request code reviews, inline diff threads, CI/CD pipeline debugging, issue triage, releases, and internal wikis. On the surface, the popular [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) MCP server looks far more disciplined than sprawling 150-tool integrations: in its default configuration, it exposes **`40` core tools totaling `14,601` tokens per turn**—just under Cursor's 40-tool ceiling.

Yet a live local probe of `@zereight/mcp-gitlab` reveals two critical subtleties hidden behind that baseline. First, **`14,601` tokens/turn (`365` tokens/tool)** is still heavy—driven `78.6%` by deep `inputSchema` objects like `create_merge_request_thread` (`1,713` tokens)—so schema minification trims only `24.2%` (`11,068` tokens). Second, `@zereight/mcp-gitlab` is gated by environment flags (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`) that expand its surface **from `40` tools all the way up to `288` tools**, multiplying Turn-1 context bloat unless you fold it behind a discovery proxy.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Local Workstation Probe` (`local_measured`)
- **Evidence Reference:** `Local stdio probe (mcp_probe.probe_server): GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` on compact UTF-8 JSON (identical across all 50 tools in this matrix)
- **Toolset Expansion Caveat:** The `40`-tool / `14,601`-token measurement reflects `@zereight/mcp-gitlab`'s default core profile. Enabling optional toolsets (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) expands the catalog **up to `288` tools** across 23 categories. Notably, the server's own `discover_tools` description explicitly warns operators against setting `GITLAB_TOOLSETS=all` (`"(loads ~all schemas)"`).

| Metric | Value | Engineering Impact |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **40** (default) | Sits right on Cursor's `40`-tool ceiling; expands up to **288** with all toolsets enabled |
| **Raw Schema Weight (`raw_tokens`)** | **14,601** tok/turn | `48,794` compact JSON bytes sent upfront on Turn 1 |
| **Average Weight (`avg_tokens_per_tool`)** | **365** tok/tool | Higher per-tool density than `github` (`308` tok/tool) |
| **Minified Weight (`minified_tokens`)** | **11,068** tok/turn | Only **-24.2%** via `minify_tool_schema()` because `78.6%` is `inputSchema` |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-97.3%** | `14,601 -> 387` tokens/turn (and even higher savings with optional toolsets) |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Depth-6 diff positioning objects + 288-tool expansion potential |

Compared against our 5-server reference workstation (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193 tools, 99,331 tok/turn → 387 folded, `-99.6%`**), GitLab's default 40-tool profile (`14,601` tok) is smaller than `comfy-mcp` (`39` tools ≈ `19,341` tok/turn) and roughly `30%` of `github` (`158` tools = `48,589` tok/turn)—until CI/CD pipelines, wikis, or releases are enabled.

---

## Why GitLab MCP Burns 14,601+ Tokens/Turn: Architecture & Two-Layer Cost

### Layer 1: `inputSchema` Depth (`78.6%`) & Built-In `discover_tools` Limits

Inspecting the probed `tools/list` snapshot from `@zereight/mcp-gitlab` shows a clear breakdown across its 40 default tools:

- **`inputSchema`: `11,480` tokens (`78.6%`)** — deeply nested diff positioning and multi-filter query objects.
- **`description`: `1,731` tokens (`11.9%`)** — concise per-tool guidance (`~43` tokens/tool).
- **`annotations`: `472` tokens (`3.2%`)** and **`name`: `209` tokens (`1.4%`)**, with zero `outputSchema`.

Interestingly, `@zereight/mcp-gitlab` ships two built-in meta-tools—`discover_tools` and `help`—covering **23 internal categories** (`core`, `merge_requests`, `issues`, `repositories`, `branches`, `projects`, `labels`, `ci`, `groups`, `pipelines`, `milestones`, `wiki`, `releases`, `tags`, `snippets`, `users`, `workitems`, `webhooks`, `search`, `variables`, `dependency_proxy`, `vulnerabilities`, `orbit`). In addition, **all 40/40 tools embed a `jmespath` parameter** allowing the model to request server-side JSON projection on responses.

Why does it still cost `14,601` tokens/turn out of the box? Because the 40 core tools remain eagerly registered in `tools/list`, and `discover_tools` is a session-level runtime helper rather than a proxy that collapses those 40 core definitions down to a 387-token microkernel. The moment you flip on `USE_PIPELINE` or `GITLAB_TOOLSETS=all` (`288` tools), both token burn and Cursor/OpenAI tool-cap failures spike sharply—and adding even one sibling server alongside GitLab's default `40` tools pushes Cursor past its 40-tool limit.

#### Top 5 Heaviest Tools in `@zereight/mcp-gitlab` (Default 40-Tool Profile)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Structural Bloat Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1,713** | **803** | Depth-6 nested `position` struct (`base_sha`, `start_sha`, `head_sha`, `position_type`, `new_path`, `old_path`, `new_line`, `old_line`, and multi-line `line_range` start/end coordinates) |
| 2 | `list_issues` | **903** | **743** | 10-value `order_by` enum, `issue_type` (`issue`, `incident`, `test_case`, `task`), `scope`, `state`, `sort`, plus 15+ filter parameters and `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | Exhaustive MR query filters (`reviewer_id`, `approved_by_usernames`, `my_reaction_emoji`, `wip`, etc.) and `jmespath` |
| 4 | `list_projects` | **518** | **472** | Visibility, membership, statistics, and search predicate options |
| 5 | `update_issue` | **499** | **412** | Multi-field issue mutation payload (`state_event`, `labels`, `assignee_ids`, `milestone_id`, `due_date`) |

Just like other dev-loop servers, 5-minute Prompt Caching helps during rapid back-and-forth edits, but breaks whenever a developer waits on a GitLab CI pipeline, switches branches, spawns parallel review subagents, or triggers compaction—forcing repeated `14,601`-token (or `288`-tool) prefix writes.

### Layer 2: `tools/call` Payload Bloat, `jmespath`, `16KB` Rails & `Terse`

On **Layer 2**, GitLab's `list_merge_requests`, `get_merge_request_diffs`, `list_issues`, and pipeline job trace endpoints can return huge JSON arrays packed with author metadata, user avatars, diff hunks, and CI logs. `@zereight/mcp-gitlab` includes `jmespath` on 40/40 tools precisely to mitigate this—if the model remembers to pass a concise JMESPath expression (e.g., `[].{iid:iid,title:title,state:state}`). When the model omits `jmespath`, unfiltered payloads balloon conversation history on every subsequent turn.

Here, **Layer 2 tools interact distinctly**:
- **`hardfence mcp-diet`** places a hard **`16KB` (`16,384 B`) truncation ceiling** on every `mcp_invoke` result with pagination/filtering hints, preventing an unfiltered `get_merge_request_diffs` call from dumping 150KB into context.
- **`Terse`** losslessly compresses structured JSON arrays (`list_issues`, `list_merge_requests`) by `40%–80%+` without losing tail records—making it especially useful if the model skips `jmespath` and you need complete issue lists without truncation.

---

## Fair Comparison: 6 MCP Token-Reduction Tools on GitLab MCP

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Locked to Anthropic API & Claude Code (no Cursor, Codex CLI, or Antigravity); no Layer 2 payload compression |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade; multi-level compression + `--shrinkfit` (>20,000 chars) | **70%–97%** upfront reduction | Native Rust/PyO3/napi-rs dependencies; no offline session billing autopsy or non-MCP read forensics |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA quarantine & SARIF | High BM25 reduction (bypasses 40/128 caps) | Persistent daemon + quarantine approval adds operational overhead; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces with per-tool toggles & unified HTTP/SSE endpoints | Depends on manual workspace split | Requires Docker/Node.js + DB; no per-turn automatic BM25 folding inside an active workspace; maintenance delays noted |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`, round-trip verified) + deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **Does not fold Layer 1 schemas** (`14,601` core tokens—or 288 tools—stay upfront unless stacked with a Layer 1 folder) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) via `<0.2ms` BM25 + `minify_tool_schema()` + `16KB` cap + `token-autopsy` | **97.3%** on GitLab default (`14,601 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (cannot proxy remote/self-hosted HTTP/OAuth GitLab MCP servers); requires **Python >=3.11**; hard **`16KB` truncation** rather than lossless JSON encoding |

### Transport & Deployment Reality Check (`stdio` vs. Remote Self-Hosted GitLab MCP)

Many enterprise GitLab instances run behind private VPCs with remote Streamable HTTP or OAuth-gated MCP endpoints rather than local `npx -y @zereight/mcp-gitlab` subprocesses. Because `hardfence mcp-diet` is **`stdio`-only today**, it cannot wrap a remote HTTP/OAuth GitLab MCP gateway directly—in that architecture, deploy **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`**, or **Anthropic `defer_loading`** (if Claude-only). Conversely, for local `stdio` `@zereight/mcp-gitlab` setups where you want pipeline, wiki, and vulnerability tools reachable without paying `14,601+` tokens per turn, `mcp-diet` folds even expanded toolsets down to `387` tokens/turn with zero external dependencies.

---

## 60-Second CLI Self-Audit & Decision Matrix

Check your actual local GitLab MCP weight—especially if you have enabled `USE_PIPELINE` or `USE_GITLAB_WIKI`—before changing proxies:

```bash
# 1. Measure live tools/list weight across your configured stdio MCPs (0 network calls)
uvx hardfence mcp-audit

# 2. Audit 7 days of historical session burn (schema tax vs. MR diff / log replay)
uvx hardfence autopsy --days 7
```

**Practical GitLab Decision Matrix:**
1. **Default 40-tool profile + Claude Code only:** Enable Anthropic **`defer_loading: true`** or keep `@zereight/mcp-gitlab`'s built-in `discover_tools` enabled while instructing the agent to pass `jmespath` filters on `list_issues` and `list_merge_requests`.
2. **Multi-client local `stdio` (`Cursor` `40`-cap + other MCP servers, or `USE_PIPELINE` / `288`-tool mode):** Wrap `@zereight/mcp-gitlab` with **`hardfence mcp-diet`** (`14,601 -> 387` tok/turn, `-97.3%`) or **`mcpproxy-go`**.
3. **Self-hosted remote HTTP / OAuth GitLab MCP:** Use **Atlassian Labs `mcp-compressor`** or **`mcpproxy-go`**.
4. **Heavy unfiltered MR/issue list dumps where truncation hurts:** Stack **`Terse`** underneath your Layer 1 folder alongside `jmespath` projections.

---

## Frequently Asked Questions (FAQ)

### 1. How many tokens does `@zereight/mcp-gitlab` cost by default (`40` tools = `14,601` tokens) vs. when `USE_PIPELINE`, `USE_GITLAB_WIKI`, or `GITLAB_TOOLSETS=all` (`288` tools) is enabled?
In our local `stdio` probe, the default core profile exposes **`40` tools = `14,601` raw tokens/turn** (`365` tok/tool; `11,068` minified). However, `@zereight/mcp-gitlab` uses environment flags (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) across 23 categories that expand the catalog **up to `288` tools**. Even the server's own `discover_tools` description warns against `GITLAB_TOOLSETS=all` because it loads nearly all schemas upfront, multiplying Turn-1 overhead well past client tool caps.

### 2. `@zereight/mcp-gitlab` already includes `discover_tools` and `jmespath`—why would you still put `mcp-diet` (`387` tokens), `mcp-compressor`, or `defer_loading` in front of it?
Because `@zereight/mcp-gitlab`'s built-in `discover_tools` is a session-level dynamic activator, not a `tools/list` microkernel: all `40` default core tools—including `create_merge_request_thread` (`1,713` raw tokens) and `list_issues` (`903` raw tokens)—still consume **`14,601` tokens on every single turn** out of the box, leaving zero headroom under Cursor's `40`-tool limit if you mount any second MCP server. Wrapping it in `mcp-diet` collapses the upfront `tools/list` footprint to `387` tokens/turn (`-97.3%`), and `jmespath` stays available inside `mcp_invoke`.

### 3. How does `stdio` vs. remote/OAuth GitLab MCP deployment affect tool selection (`hardfence` vs. `mcp-compressor` / `mcpproxy-go`)?
`hardfence` (`mcp-diet`) is `stdio`-only and requires Python `>=3.11`, making it ideal for local `npx -y @zereight/mcp-gitlab` pipelines where zero external dependencies and offline `token-autopsy` auditing matter. If your organization connects over remote Streamable HTTP, SSE, or OAuth to a hosted GitLab MCP gateway, `hardfence` cannot proxy it—choose **Atlassian Labs `mcp-compressor`** or **`mcpproxy-go`** instead.

### 4. How does `jmespath` projection interact with `Terse` and `hardfence`'s `16KB` truncation rail on `list_merge_requests` and `get_merge_request_diffs`?
`jmespath` (embedded in all `40/40` GitLab tools) lets the model ask GitLab MCP to return only selected fields before serialization. When the model omits `jmespath` or requests a large diff, **`hardfence mcp-diet`** enforces a hard **`16KB` (`16,384 B`) truncation ceiling** with pagination/filter hints so a massive MR diff cannot blow up the transcript. If you prefer keeping full multi-record JSON arrays compact without truncation, **`Terse`** compresses repetitive JSON keys losslessly by `40%–80%+` and stacks cleanly under a Layer 1 folder.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [GitHub MCP (`48,589` tok)](../tools/github.md) · [Jira MCP (`22,490` tok)](../tools/jira.md) · [Kubernetes MCP (`7,094` tok)](../tools/kubernetes.md)
