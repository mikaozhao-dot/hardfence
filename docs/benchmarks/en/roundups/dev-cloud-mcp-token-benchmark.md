[简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# Browser, Dev & Cloud Infra MCP Token Benchmark (15 Servers): 1,064 Tools, 507,596 Tokens/Turn, and 6 Optimization Tools Compared

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Browser, developer-tooling, and cloud-infrastructure MCP servers account for the largest share of upfront context bloat in the entire Model Context Protocol ecosystem. Across all **50 MCP servers** audited in our [50-Server Master Benchmark](./50-mcp-token-benchmark.md), the **15 Category 2 servers** alone register **1,064 upstream tools** and consume **507,596 raw schema tokens per turn** (**228,875 tokens** even after structural JSON minification)—representing **47.4%** of all upfront schema weight across all four domains combined.

More importantly for daily engineering workflows, Category 2 is where hard client limits break first. Four developer and cloud servers ([`linear`](../tools/linear.md) at 198 tools, [`cloudflare`](../tools/cloudflare.md) at 172, [`github`](../tools/github.md) at 158, [`azure`](../tools/azure.md) at 133) exceed **Cursor's 40-tool ceiling** and **OpenAI's 128-function limit** on their own, while [`gitlab`](../tools/gitlab.md) can expand from 40 core tools up to 288 when optional toolsets are enabled.

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its verified strengths, honest tradeoffs, and primary repository or documentation links. `hardfence`'s own limitations—`stdio`-only transport, no Web GUI or remote HTTP/OAuth proxy, Python `>=3.11` requirement, and hard `16KB` response truncation—are documented equally transparently, and all local benchmark figures can be reproduced offline via `uvx hardfence mcp-audit`.

---

## Methodology & Data Provenance

All token weights were measured deterministically using `hardfence`'s `estimate_tokens()` formula (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`), counting UTF-8 bytes and JSON structural punctuation (`{}[]:,"`). Within Category 2:

- **9 servers (Local Workstation Probe / `local_measured`)** were measured directly on a macOS engineering workstation via live `stdio` probes (`mcp_probe.probe_server`) or Antigravity workstation MCP caches (raw local paths redacted for hygiene).
- **6 servers (Public Repo Schema Extraction / `public_repo_extracted`)**—[`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md), and [`aws`](../tools/aws.md)—were extracted directly from pinned upstream GitHub commits and official snapshot artifacts.

For comparison with a real daily-driver workstation, [`chrome-devtools`](../tools/chrome-devtools.md) (`33` tools = `9,165` tok/turn) sits inside the locked **5-server resident baseline** (`davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, `gbrain` 9/3,471 → **`193` tools = `99,331` tok/turn → `387` tok/turn `-99.6%`**; plus `comfy-mcp` `39` tools ≈ `19,341` tok/turn, with v0.10.0 live telemetry `17,510` tok, reaching `232` tools / `118,672` tok/turn).

---

## Complete 15-Server Browser, Dev & Cloud Benchmark

| Rank | Server (`slug`) | Source Tier | Tools | Raw Tokens | Avg / Tool | Minified | Folded | Reduction | Top Heavy Tools (Raw Tokens) & Mode Caveats |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | Local Probe | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | `get_issue_details` (5,295); `get_alert_rule` (2,966); `get_issue_activity` (2,304) |
| 2 | [`linear`](../tools/linear.md) | Local Probe | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | `linear_searchIssues` (2,098); `linear_updateDocument` (1,134); `linear_createManagedOAuthApplication` (1,016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` exposes 5 tools.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | Local Probe | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | `get_window_state` (3,995); `start_session` (2,428); `drag` (2,263). *Live binary `cua-driver mcp` 63,122 tok vs Antigravity cache snapshot 41,836 tok.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | Repo Extract | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | `query_worker_observability` (1,997); `get_bots_data` (1,506); `get_http_data` (1,496). *Aggregated domain workers; newer `cloudflare/mcp` uses a 2-tool Code Mode facade.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | Local Probe | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | `jobs_search` (3,562); `firecrawl_search` (3,114); `firecrawl_research_lookup_protein` (2,987) |
| 6 | [`azure`](../tools/azure.md) | Repo Extract | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | `azmcp_cloudarchitect_design` (1,397); `azmcp_deploy_architecture_diagram_generate` (1,188). *Extracted `--mode all` (133 cmds); default `namespace` mode uses ~32 routers to stay under VS Code's 128-tool cap.* |
| 7 | [`github`](../tools/github.md) | Repo Extract | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | `projects_write` (2,125); `custom_properties_write` (1,176); `issue_write` (1,138). *158 unique tools from 159 snapshots (excluding 7 `*_output.snap`; `get_job_logs` has 2 mutually exclusive variants).* |
| 8 | [`jira`](../tools/jira.md) | Local Probe | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | `jira_update_issue` (1,210); `jira_get_issue` (1,030); `jira_update_proforma_form_answers` (829). *`sooperset/mcp-atlassian` with Jira-only credentials.* |
| 9 | [`gitlab`](../tools/gitlab.md) | Local Probe | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | `create_merge_request_thread` (1,713); `list_issues` (903); `list_merge_requests` (844). *Default 40 core tools; optional toolsets (`USE_PIPELINE`, `USE_GITLAB_WIKI`, etc.) expand to 288.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | Local Probe | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | Repo Extract | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Default `core`+`config` (23); optional toolsets (`helm`, `metrics`, `logs`, etc.) add 43+ tools.* |
| 12 | [`playwright`](../tools/playwright.md) | Local Probe | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | Local Probe | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | Repo Extract | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | Repo Extract | 3 | 2,266 | 755 | 331 | 387 | 82.9% | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *Flagship `aws-api-mcp-server` (3); `aws-iac-mcp-server` adds 8 tools (4,770 tok) and `ccapi-mcp-server` adds 14.* |
| **—** | **Total (15 Servers)** | **9 Local / 6 Repo** | **1,064** | **507,596** | **477** | **228,875** | **387 / proxy** | **—** | **47.4% of total 50-server raw token footprint** |

---

## Engineering Deep-Dive: Four Bloat Mechanics in Dev & Cloud MCPs

### 1. Client Tool-Cap Collisions (`40` and `128` Tool Walls)
If you mount [`linear`](../tools/linear.md) (`198`), [`cloudflare`](../tools/cloudflare.md) (`172`), [`github`](../tools/github.md) (`158`), [`azure`](../tools/azure.md) (`133`), or [`gitlab`](../tools/gitlab.md) (`40` core, up to `288` full), you collide with IDE and model hard limits immediately. Upstream authors have already begun engineering workarounds inside their own servers—Azure's default `namespace` mode (~32 router tools vs 133 in `--mode all`) specifically avoids VS Code's 128-tool cap, and Cloudflare's newer `cloudflare/mcp` consolidates `172` domain worker tools into a 2-tool Code Mode facade. A Layer 1 BM25 proxy applies that exact pattern universally across *every* upstream server without waiting for each vendor to rewrite its schema.

### 2. Browser & GUI Automation Contrast (`63,122` vs `9,165` vs `6,049`)
Compare the three automation bridges in Category 2:
- **[`playwright`](../tools/playwright.md)** (`25` tools, `6,049` raw tokens, `242` avg/tool) keeps parameters tight around DOM actions (`browser_take_screenshot`, `browser_fill_form`).
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33` tools, `9,165` raw tokens, `278` avg/tool) adds network, CSS, logpoint, and device-emulation enums.
- **[`cua-driver`](../tools/cua-driver.md)** (`63` tools, `63,122` raw tokens, `1,002` avg/tool in live stdio probe vs `41,836` in workstation cache) operates across arbitrary native macOS/Windows/Linux accessibility trees, window geometry, and coordinate actions—requiring rich schema enums (`get_window_state` alone takes `3,995` tokens).

### 3. Single-Tool Prose Extremes (`sentry` and `firecrawl`)
[`sentry`](../tools/sentry.md) (`79` tools, `90,743` tokens) is the #1 heaviest server in the entire 50-tool benchmark, driven by `get_issue_details` (`5,295` raw tokens → `308` minified). [`firecrawl`](../tools/firecrawl.md) (`39` tools, `52,954` tokens) records the highest per-tool average in Category 2 (`1,358` tokens/tool), where five search/scrape endpoints (`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`) each sit near `2,700–3,560` tokens.

### 4. Layer 2 Response Bloat & Security Exposure
Dev and cloud servers produce massive **Layer 2 (`tools/call`)** payloads: GitHub PR/issue listings, Sentry stack traces, Kubernetes pod/event lists, and Firecrawl Markdown scrapes quickly balloon transcripts to tens of thousands of tokens per call. At the same time, mounting third-party dev MCPs expands your prompt-injection and credential-leak surface—making **Tool Poisoning Attack (TPA) quarantine** (`mcpproxy-go`) or local hooks like `egress-shield` and `slop-gate` (`hardfence`) operationally valuable alongside token reduction.

---

## 6 MCP Token-Reduction Solutions Compared Fairly

| Solution | Primary Target | Transport & Clients | Verified Savings | Runtime / License | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Managed API & Claude Code only | **~85%** upfront ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Server-side regex/BM25 (`defer_loading: true`) (Proprietary) | Locked to Claude API & Claude Code; does not protect Cursor/Codex/Antigravity from 40/128-tool caps; no Layer 2 compression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; any MCP client | **70%–97%** upfront schema reduction | Compiled Rust core + Python (`mcp-compressor==0.40.3`) / TS bindings (Apache-2.0) | Native Rust/PyO3/napi-rs binary dependencies; no offline non-MCP session billing autopsy or prompt-cache collapse diagnostics. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | `stdio`, `streamable-http`, `sse`; any MCP client | High BM25 upfront reduction; bypasses Cursor 40 & OpenAI 128 limits | Compiled Go daemon + Web UI + SARIF/TPA quarantine (MIT) | Daemon + quarantine approval adds setup weight for solo workflows; no lossless Layer 2 JSON response compression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Namespace Isolation | `stdio`, `streamable-http`, `sse`; any MCP client | Depends on workspace split granularity | Docker Compose + Node.js + DB + Web GUI (MIT) | Tools inside an active `"Backend"` or `"Cloud Ops"` workspace still load in full; heavy stack; upstream README notes maintenance delays. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | `stdio` transparent proxy | **59.1%** fewer tokens on GitHub API payloads; **40%–80%+** verbose JSON; **22.6%** MCP result cost (0.71% full session bill) | Python `terse-mcp==0.52.2` via lossless `__terse_dict__` + `__terse_table__` (MIT) | Leaves Layer 1 `tools/list` schemas (e.g., `github` `48,589` tok) 100% untouched; requires stacking with a Layer 1 folder. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `16KB` cap + Forensics | `stdio` only; Claude Code, Cursor, Codex CLI, Antigravity | **99.6%** on 5-server baseline (`99,331 → 387`); **98.62%** on 93-tool demo (`28,050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turn) + `token-autopsy`; pure Python `>=3.11` stdlib, 0 deps, AST zero-network (MIT; PyPI `hardfence v1.1.3`) | `stdio`-only today (no Web GUI, no remote HTTP/OAuth proxy); Python `>=3.11`; hard `16KB` (`16,384 B`) truncation instead of lossless structural serialization. |

Primary docs: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-Second CLI Audit & Engineering Decision Matrix

```bash
# Audit every local stdio Dev/Cloud server read-only (zero network calls)
uvx hardfence mcp-audit

# Check 7-day historical session logs for schema replay & cache-collapse waste
uvx hardfence autopsy --days 7
```

| Dev/Cloud Stack Constraint | Best Choice | Rationale |
| :--- | :--- | :--- |
| Claude Code / Anthropic API only | **Anthropic Tool Search (`defer_loading: true`)** | Native ~85% upfront savings with zero proxy setup |
| Remote Streamable HTTP / OAuth SaaS MCPs (hosted GitHub/Linear/Jira) | **Atlassian Labs `mcp-compressor`** | Supports `streamable-http` + OAuth + `--shrinkfit` |
| Security-sensitive teams pulling community DevOps MCPs | **`mcpproxy-go`** | BM25 bypasses 40/128 caps + TPA quarantine & SARIF |
| Multi-team environment isolation (`Prod` vs `Staging` workspaces) | **MetaMCP** | Web GUI namespaces + per-tool toggle governance |
| Heavy GitHub/Sentry/Kubernetes JSON lists after Layer 1 is folded | **Terse** (stacked under a Layer 1 folder) | Verified **59.1%** reduction on GitHub API payloads |
| Local `stdio` Dev/Cloud stack + zero-dep security/edit guardrails | **`hardfence` (`mcp-diet` + `token-autopsy`)** | `387` tok/turn proxy + `16KB` rail + offline `autopsy` |

---

## Frequently Asked Questions (FAQ)

### 1. Why do Dev & Cloud MCP servers trigger Cursor's 40-tool limit so easily?
Enterprise SaaS and cloud platforms expose dozens of endpoints per resource type: [`linear`](../tools/linear.md) registers `198` tools, [`cloudflare`](../tools/cloudflare.md) `172`, [`github`](../tools/github.md) `158`, and [`azure`](../tools/azure.md) `133` in `--mode all`. Even a single server breaks Cursor's 40-tool ceiling unless folded behind a BM25 proxy (`mcp-diet`, `mcpproxy-go`, `mcp-compressor`) or vendor namespace mode.

### 2. Why is `cua-driver` listed at 63,122 tokens when cached snapshots show 41,836?
Both measurements are genuine reflections of different versions: probing the live local `cua-driver mcp` binary returns `63` tools totaling `63,122` raw tokens, whereas an earlier Antigravity workstation MCP cache snapshot held `41,836` tokens. Always re-run `uvx hardfence mcp-audit` after upgrading local binaries.

### 3. Does AWS MCP (`aws-api-mcp-server`) really use only 2,266 tokens?
Yes—because `awslabs/mcp`'s flagship [`aws-api-mcp-server`](../tools/aws.md) uses a 3-tool command-router pattern (`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2,266` raw tokens, `331` minified). However, adding sibling servers from the same monorepo (`aws-iac-mcp-server` `8` tools / `4,770` tokens, `ccapi-mcp-server` `14` tools) increases schema weight quickly.

### 4. Should I use Terse on `github` or `sentry` without a Layer 1 proxy?
No. Terse compresses **Layer 2 (`tools/call`)** responses (delivering **59.1%** savings on GitHub API payloads), but leaves `github`'s `48,589`-token or `sentry`'s `90,743`-token `tools/list` schema 100% intact. Pair Terse underneath a Layer 1 folder (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, or `defer_loading`).

### 5. Where are the individual benchmarks for all 15 Category 2 servers?
Click any server in the table above—such as [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md), or [`kubernetes`](../tools/kubernetes.md)—or browse the [50-Server Master Benchmark](./50-mcp-token-benchmark.md) and [English Benchmark Index](../index.md).
