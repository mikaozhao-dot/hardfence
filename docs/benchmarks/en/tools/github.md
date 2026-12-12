**Languages:** English | [简体中文](../../zh-CN/tools/github.md) · **Navigation:** [Benchmark Index](../index.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-Tool Master Benchmark](../roundups/50-mcp-token-benchmark.md)

# GitHub MCP Token Cost Benchmark: Why 158 Tools Burn 48,589 Tokens/Turn & Why Schema Minification Only Cuts 27.3%

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; historical benchmark baseline `v1.1.3`, current verified release `v1.1.6` on PyPI & GitHub Releases as of 2026-12-13; not published on the npm registry—GitHub package install only; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links. For an offline demonstration after installation, run `hardfence demo all` (`uvx` may download on first run; `mcp-audit` starts configured `stdio` upstream servers, so audit trusted configs only as they may access the network or incur charges).

GitHub is usually the very first Model Context Protocol (MCP) server an engineering team wires into Claude Code, Cursor, Codex CLI, or Antigravity. Giving a coding agent direct access to pull requests, code reviews, Actions workflow logs, issues, repository rulesets, and Dependabot alerts turns multi-window context switching into a single conversational loop.

Then you inspect the raw `tools/list` payload of [`github/github-mcp-server`](https://github.com/github/github-mcp-server). Across **`158` unique tools** extracted from its official tool snapshots, GitHub MCP injects **`48,589` tokens on every single turn**—nearly a quarter of a 200k context window—before the agent opens a file or runs `git status`. Even more surprising: running aggressive JSON schema minification (`minify_tool_schema()`) only drops that footprint by **27.3%** (to `35,342` tokens), because **80.2% of GitHub MCP's weight lives inside deeply nested `inputSchema` parameters and massive enums**, not prose descriptions or `outputSchema` bloat.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Public Repo Schema Extraction` (`public_repo_extracted`)
- **Evidence Reference:** `https://github.com/github/github-mcp-server` (commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, excluding 7 `*_output.snap`)
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` on compact UTF-8 JSON (identical across all 50 tools in this matrix)
- **Snapshot & Flag Caveat:** The `158` unique tools were extracted from `159` tool snapshot files in `pkg/github/__toolsnaps__/*.snap` (excluding 7 `*_output.snap` output-schema test snapshots). One tool, `get_job_logs`, ships two mutually exclusive feature-flag variants (`get_job_logs.snap` vs `get_job_logs_actions.snap`). Runtime tool counts vary if you restrict servers via `--toolsets`.

| Metric | Value | Engineering Impact |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **158** | Exceeds Cursor's `40`-tool limit (`3.95x`) and OpenAI/VS Code's `128`-function cap (`1.23x`) |
| **Raw Schema Weight (`raw_tokens`)** | **48,589** tok/turn | `162,821` compact JSON bytes injected into Turn-1 system context |
| **Average Weight (`avg_tokens_per_tool`)** | **308** tok/tool | Moderate per-tool average masked by extreme catalog breadth |
| **Minified Weight (`minified_tokens`)** | **35,342** tok/turn | Only **-27.3%** via `minify_tool_schema()`; `inputSchema` stays massive |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-99.2%** | `48,589 -> 387` tokens/turn |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80.2%` (`38,972` tok) sits in `inputSchema` parameters |

For workstation context, our reference 5-server baseline (`davinci-resolve` `37` tools / `39,780` tok, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471`) totals **193 tools = 99,331 tok/turn** (`387` tok/turn folded, `-99.6%`—referring strictly to the estimated schema size difference on that workstation, not fixed per-turn billing or guaranteed cost savings). GitHub MCP alone consumes nearly half (`48.9%`) of that entire five-server budget—and `2.5x` the footprint of a standalone `comfy-mcp` server (`39` tools ≈ `19,341` tok/turn).

---

## Why GitHub MCP Burns 48,589 Tokens/Turn: Anatomy & Two-Layer Cost

### Layer 1: `tools/list` Parameter Density (`80.2%` `inputSchema`) & Client Caps

Unlike `sentry` (where `outputSchema` drives 51.1% of the payload) or `filesystem` (where prose descriptions and metadata dominate), `github/github-mcp-server` carries **zero `outputSchema` tokens and zero `annotations` tokens** in its tool snapshots. Breaking down its `48,589` raw tokens by top-level JSON key exposes why schema stripping underperforms here:

- **`inputSchema`: `38,972` tokens (`80.2%`)** across `158` tools — deeply nested filters, polymorphic `method` dispatchers, and exhaustive GitHub REST/GraphQL enums.
- **`description`: `6,542` tokens (`13.5%`)** — concise per-tool summaries (`~41` tokens/tool on average).
- **`name`: `951` tokens (`2.0%`)** — the remaining `2,124` tokens come from structural JSON wrapper overhead across 158 entries.

Because 80.2% of the bytes live inside `inputSchema` property trees, minifying descriptions and metadata drops `48,589` tokens to `35,342` (`-27.3%`). That still leaves **158 tools** and **35k+ tokens** on every turn—immediately breaking **Cursor's 40-tool ceiling** and **OpenAI / VS Code's 128-function limit**, and forcing clients either to reject the server or silently drop tools at the end of the catalog.

The catalog spans at least a dozen functional surfaces: GitHub Actions (`actions_*`, `get_job_logs`), Issues, Sub-issues & Issue Artifacts/Dependencies, Pull Requests & Review Threads, Projects v2, Repository Rulesets, Custom Properties, Code/Secret/Dependabot Security Scanning & Global Advisories, Copilot assignment/review (`assign_copilot_to_issue`, `request_copilot_review`), Automations, Discussions, Gists, and Notifications. Yet a typical coding session only invokes 4–6 PR, issue, or Actions tools.

#### Top 5+1 Heaviest Tools in `github/github-mcp-server`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Structural Bloat Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2,125** | **1,259** | Depth-4 `inputSchema` with a polymorphic `method` enum of 10 values (`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter`, and `field_name` |
| 2 | `custom_properties_write` | **1,176** | **524** | Depth-6 nested `properties` schema spanning `enterprise`, `level`, `org`, `owner`, `properties`, and `repo` |
| 3 | `issue_write` | **1,138** | **627** | Depth-3 schema multiplexing `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method`, and `milestone` |
| 4 | `repository_ruleset_read` | **1,005** | **626** | Multi-scope lookup schema (`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | Depth-3 rule governance schema (`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(notable)* | `actions_list` | **782** | **593** | Embeds a **32-value `event` enum** inside `workflow_runs_filter` (`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch`, etc.) plus a 4-value `method` enum |

Prompt caching does not eliminate this Layer 1 tax. In real engineering sessions, switching git branches, waiting >5 minutes for a CI pipeline or test suite (expiring standard 5-minute cache TTLs), spawning parallel subagents (each paying a fresh `48,589`-token prefix load), or hitting context compaction repeatedly triggers full uncached reads or cache-write surcharges—while all 158 definitions continue diluting attention during tool selection.

### Layer 2: `tools/call` Response Snowball on GitHub Payloads

Once the agent invokes a tool, **Layer 2 (Response Bloat)** compounds the burn. Calling `pull_request_read` on a multi-file PR diff, querying `list_issues` or `search_code` without tight pagination, or pulling raw CI failures via `get_job_logs` injects tens of kilobytes of repetitive GitHub REST/GraphQL JSON (`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`) into the transcript. Every turn afterward replays that payload until compaction. Notably, **Terse** independently benchmarked GitHub API JSON payloads and measured a **`59.1%` token reduction** purely by deduplicating repeated object keys and shapes—proving how much structural noise lives in GitHub's API responses.

---

## Fair Comparison: 6 MCP Token-Reduction Tools on GitHub MCP

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Vendor-locked to Anthropic API & Claude Code (does not help Cursor 40-cap or Codex CLI); no Layer 2 payload compression |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade; multi-level compression + `--shrinkfit` (>20,000 chars) | **70%–97%** upfront reduction | Requires compiled Rust/PyO3/napi-rs native binaries; no offline session billing autopsy or non-MCP read forensics |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA quarantine & SARIF | High BM25 reduction (bypasses 40/128 caps) | Persistent daemon + quarantine approval adds setup overhead; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces with per-tool toggles & unified endpoints | Depends on manual toggle/split | Requires Docker/Node.js + DB; no automatic per-turn BM25 folding inside an active workspace; maintenance delays noted |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`, round-trip verified) + deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **Does not fold Layer 1 schemas**—all 158 tools (`48,589` tok) still load upfront unless stacked with a Layer 1 folder |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16 KiB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, AST checks listed explicit imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) via `<0.2ms` BM25 + `minify_tool_schema()` + `16 KiB` serialized call-result cap + `token-autopsy` | **99.2%** schema size diff on GitHub (`48,589 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (cannot proxy remote HTTP/OAuth GitHub Copilot MCP endpoints); requires **Python >=3.11**; default **`16 KiB` (`16,384 B`) serialized call-result cap** (not a full-transport limit) rather than lossless Terse encoding; AST does not block child-process runtime traffic |

### Upstream `--toolsets` vs. Folding Proxy vs. Stacking `Terse`

`github/github-mcp-server` supports a `--toolsets` CLI flag (e.g., `--toolsets repos,issues,pull_requests`) that trims unused domains like `projects`, `custom_properties`, or `security_advisories` at startup. That helps if your workflow is static—but even a 3-toolset slice often leaves 45–60 tools exposed (still breaching Cursor's 40-tool ceiling) and retains heavy `issue_write` (`1,138` tok) schemas.

For local `stdio` setups (`docker run -i ghcr.io/github/github-mcp-server` or binary `github-mcp-server stdio`), wrapping the server in **`hardfence mcp-diet`** collapses all 158 tools into `387` tokens/turn (`-99.2%`) and enforces a `16KB` cap on runaway `get_job_logs` dumps. If you also pull large multi-item JSON lists via `list_issues` or `pull_request_read` under `16KB`–`50KB` where truncating tail items hurts, **stack Terse underneath `mcp-diet` (or `mcp-compressor`)** to capture both the `-99.2%` Layer 1 folding and Terse's `59.1%` Layer 2 compression on GitHub API payloads. Conversely, if you connect to GitHub's **remote HTTP/OAuth MCP endpoint** instead of local `stdio`, use **Atlassian Labs `mcp-compressor`** or **`mcpproxy-go`**, as `hardfence` does not support HTTP/OAuth transport today.

---

## 60-Second CLI Self-Audit & Decision Matrix

Measure your active GitHub MCP footprint (`uvx` may download on first run; for an offline demo after installation, run `hardfence demo all`; `mcp-audit` starts configured `stdio` upstream servers—only audit trusted configs, as upstream processes may access the network or incur charges):

```bash
# 1. Read-only audit of configured local stdio MCP servers (trusted configs only)
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of session burn (Layer 1 schemas vs. Layer 2 payloads vs. cache cliffs)
uvx hardfence autopsy --days 7
```

**Decision Playbook for GitHub MCP:**
1. **Claude Code / Anthropic API only:** Enable `defer_loading: true` for zero-middleware ~85% Layer 1 relief, and keep `--toolsets` scoped if you never touch Projects or Rulesets.
2. **Cursor (`40`-tool cap) or OpenAI/VS Code (`128`-tool cap) on local `stdio`:** Wrap `github-mcp-server` with **`hardfence mcp-diet`** (`387` tok/turn, zero external deps), **`mcpproxy-go`** (if you also want TPA quarantine across third-party servers), or **`mcp-compressor`**.
3. **Remote HTTP / OAuth GitHub MCP endpoint:** Choose **`mcp-compressor`** or **`mcpproxy-go`** (`hardfence` is `stdio`-only).
4. **Heavy PR review & issue-triage loops:** Stack **`Terse`** behind your Layer 1 proxy to shrink repetitive GitHub REST/GraphQL response JSON by `59.1%` without truncation.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `github/github-mcp-server` consume 48,589 tokens across 158 tools, and why does schema minification (`35,342` tokens) only cut 27.3%?
Because `80.2%` (`38,972` tokens) of GitHub MCP's schema payload resides inside `inputSchema` parameters rather than prose descriptions (`13.5%`) or `outputSchema` (`0` tokens). Tools like `projects_write` (`2,125` raw / `1,259` minified), `custom_properties_write` (`1,176` / `524`, depth 6), and `actions_list` (with a 32-value `event` enum) keep most of their byte weight even after stripping whitespace and docstrings. Collapsing the `tools/list` surface via BM25 lazy loading (`mcp-diet` → `387` tokens, `-99.2%`) or `defer_loading` is required to eliminate the remaining `35,342` tokens.

### 2. Can `--toolsets` flags shrink GitHub MCP without a proxy, and when is `mcp-diet` or `mcp-compressor` still needed?
Yes—passing `--toolsets repos,issues,pull_requests` removes unused domains such as GitHub Projects v2, Rulesets, and Dependabot. However, `--toolsets` still exposes dozens of schemas upfront on every turn, frequently exceeds Cursor's `40`-tool limit when combined with 2–3 other MCP servers, and forces manual config edits whenever you suddenly need Actions logs or Security advisories. A BM25 proxy (`mcp-diet`, `mcp-compressor`, or `mcpproxy-go`) keeps all `158` tools searchable on demand while holding Turn-1 cost flat.

### 3. How do `hardfence` (`387` tokens, `stdio`-only) and `Terse` (`59.1%` reduction on GitHub API payloads) complement each other?
They target orthogonal layers. `hardfence mcp-diet` collapses the `48,589`-token `tools/list` schema header down to `387` tokens/turn (`-99.2%`) and enforces a `16KB` (`16,384 B`) safety truncation rail on giant dumps like `get_job_logs`. `Terse` operates on `tools/call` responses without folding schemas, losslessly deduplicating repeated GitHub JSON keys (`user`, `labels`, `html_url`) by `59.1%` on GitHub API payloads. Stacking both cuts upfront schema tax and slows mid-session transcript growth.

### 4. Why do 158 GitHub tools break Cursor's 40-tool and OpenAI's 128-function caps, and which proxies solve that?
Clients enforce hard ceilings on the number of tool declarations sent per inference request (`40` in Cursor, `128` in OpenAI/VS Code). Loading `github/github-mcp-server` alone (`158` tools) breaches both limits immediately. Proxies that replace the upstream catalog with 2–5 discovery/invoke meta-tools—including `hardfence mcp-diet` (`mcp_discover` + `mcp_invoke`), Atlassian Labs `mcp-compressor` (`get_tool_schema` + `invoke_tool`), and `mcpproxy-go` (`retrieve_tools`, `describe_tool`, `call_tool_*`)—keep the client tool count in single digits while preserving access to all `158` GitHub operations.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [GitLab MCP (`14,601` tok)](../tools/gitlab.md) · [Sentry MCP (`90,743` tok)](../tools/sentry.md) · [Linear MCP (`77,477` tok)](../tools/linear.md)
