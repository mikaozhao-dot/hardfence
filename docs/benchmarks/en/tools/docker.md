[简体中文](../../zh-CN/tools/docker.md) | [All 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# Docker MCP Token Cost Benchmark: 19 Tools, 3,232 Tokens/Turn, and Why Layer 2 Log Dumps Matter More

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

Compared to sprawling SaaS catalogs like Linear (`77,477` tokens) or Jira (`22,490` tokens), `ckreiling/mcp-server-docker` looks deceptively lightweight at first glance: **19 tools totaling 3,232 raw input tokens per turn**. So why does Docker still blow up coding-agent context windows in real DevOps sessions?

The schema extraction tells a sharp two-part story. First, **48.0% of Docker MCP's upfront schema weight comes from three copy-pasted container Pydantic schemas**, and prose minification trims almost nothing (`-2.5%`). Second, while folding Docker *alone* saves a modest `2,845` tokens/turn (`-88.0%`), **Layer 2 runtime dumps** (`fetch_container_logs` with `tail="all"` and `list_containers(all=True)`) routinely inject tens or hundreds of kilobytes of logs and stopped-container JSON in a single call.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Public Repo Schema Extraction` (`public_repo_extracted`)
- **Evidence Reference:** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| Metric | Value | Notes |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **19** | Well below Cursor's 40-tool and OpenAI/VS Code's 128-function caps |
| **Raw Schema Weight (`raw_tokens`)** | **3,232** tok/turn | `23,868` raw UTF-8 JSON bytes extracted from Pydantic tool models |
| **Average Weight (`avg_tokens_per_tool`)** | **170** tok/tool | Skewed by 3 heavy container lifecycle tools (`495–544` tok each) |
| **Minified Weight (`minified_tokens`)** | **3,151** tok/turn | Only **`-2.5%`** (`-81` tok) via `minify_tool_schema()` — no prose/metadata fat to strip |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-88.0%** | `3,232 -> 387` tokens/turn (`2,845` tok saved standalone) |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Deep schemas` | Nested Pydantic `anyOf[..., null]` blocks across container creation tools |

### Candid Standalone vs. Multi-Server Assessment

It is worth being completely honest about scale: if `mcp-server-docker` is the **only** MCP server you run, `3,232` tokens/turn will not bankrupt a 200k context window on Turn 1—folding it saves `2,845` tokens/turn (`-88.0%`). Its Layer 1 cost becomes meaningful when Docker sits inside a real engineering stack alongside `kubernetes` (`7,094`), `github`, `linear` (`77,477`), or `azure` (`48,933`)—mirroring our reference 5-server workstation (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193 tools, 99,331 tok/turn -> 387 folded, -99.6%**, with optional `comfy-mcp` at `39` tools ≈ `19,341` tok/turn). For Docker specifically, **Layer 2 output safety** matters just as much as Layer 1 folding.

---

## Why Docker MCP Behaves This Way: Two-Layer Cost Breakdown

### Layer 1: 48.0% Schema Weight in 3 Copy-Pasted Pydantic Container Tools

Inspecting the 19 extracted schemas from `src/mcp_server_docker/server.py` explains why `minify_tool_schema()` achieves only `-2.5%` (`3,232 -> 3,151` tokens):

1. **Zero framework metadata noise:** Unlike FastMCP or TypeScript SDK servers that emit `outputSchema`, `annotations`, and `_meta`, `ckreiling/mcp-server-docker` emits **`0/19` `outputSchema`**, **`0/19` `annotations`**, and **`0/19` `_meta`** blocks. Total description prose across all 19 tools is only **`170` tokens**.
2. **Three duplicated Pydantic `anyOf` container schemas (`1,550 / 3,232 = 48.0%`):** Nearly half of the entire server's token footprint comes from `recreate_container` (`544`), `run_container` (`511`), and `create_container` (`495`). Each tool duplicates the exact same Pydantic-generated optional union wrappers (`anyOf: [{type: ...}, {type: "null"}]`) for `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes`, and `labels`. The `ports` parameter alone expands to a **4-level nested schema** (`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`).
3. **Why minification fails here:** Because there are no bloated docstrings or `outputSchema` blocks to strip, only **lazy tool folding** (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, or `defer_loading`) can collapse those `3,232` tokens below `400`.

#### Top 5 Heaviest Tools in `ckreiling/mcp-server-docker`

| Rank | Tool Name | Raw Tokens | Minified Tokens | Structural Cause |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | Duplicated Pydantic container config (`ports` 4-level `anyOf`, `environment`, `volumes`, `labels`) + optional `container_id` |
| 2 | `run_container` | **511** | **511** | Identical deep nested `anyOf[..., null]` parameter schema; `0` tokens trimmable by minification |
| 3 | `create_container` | **495** | **495** | Identical container parameter tree without auto-start; `0` tokens trimmable by minification |
| 4 | `list_images` | **208** | **177** | `filters` `anyOf` object (`dangling`, `label`, `reference`) + `all`/`name` options |
| 5 | `create_network` | **162** | **162** | `driver`, `internal`, `labels`, `options` nullable Pydantic fields |

### Layer 2: `fetch_container_logs(tail="all")` & `list_containers(all=True)` Context Bombs

In Docker debugging loops, **Layer 2 (`tools/call` output)** is the primary bill killer:
- **`fetch_container_logs`:** Defaults or calls passing `tail="all"` (or `tail=5000`) on a crashing microservice dump massive stack traces, repeated healthcheck lines, and ANSI color sequences directly into the prompt transcript.
- **`list_containers(all=True)` / `list_images(all=True)`:** On an active workstation or CI runner with dozens of exited containers and dangling build layers, returning full unpaginated container/image metadata objects injects repetitive JSON keys that replay on every subsequent debug turn.

---

## Fair Comparison: 6 MCP Token-Reduction Tools

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Server-side Anthropic API / Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Vendor-locked to Anthropic API & Claude Code; **does not cap or compress `fetch_container_logs` Layer 2 blasts** |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade + opt-in `--shrinkfit` (>20,000 chars) | **70%–97%** upfront; `--shrinkfit` handles >20k outputs | Native Rust/PyO3/napi-rs dependencies; no offline session billing autopsy or cache-collapse forensics |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA quarantine & SARIF | High upfront BM25 reduction across multi-server stacks | Persistent daemon + quarantine approvals add weight for a 19-tool local Docker server; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isolates servers into Namespaces/Workspaces with per-tool toggles | Depends on manual workspace split | **Ironic dependency:** MetaMCP itself requires Docker + DB; no per-turn BM25 folding inside a workspace; upstream README notes maintenance delays |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub API; **40%–80%+** on repetitive JSON arrays | Ideal for `list_containers` / `list_images` JSON arrays, **less effective on raw unstructured `fetch_container_logs` text**, and leaves Layer 1 untouched |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25 + `16KB` (`16,384 B`) truncation rail + `token-autopsy` | **88.0%** on Docker (`3,232 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (no Web GUI, HTTP, or OAuth); requires **Python >=3.11**; hard **`16KB` truncation** drops tail lines on giant logs/lists instead of lossless Terse encoding |

### Choosing the Right Guard for Docker

- If your primary pain is **unbounded `fetch_container_logs` text**, `hardfence mcp-diet`'s `16KB` (`16,384`-byte) cap or `mcp-compressor --shrinkfit` (>20k chars) prevents a single crashed container from dumping 150k tokens into context—whereas `defer_loading` and `MetaMCP` offer zero Layer 2 output protection.
- If you frequently inspect **large structured `list_containers` or `list_images` arrays** without truncation, stack **Terse** under `mcp-diet` or `mcp-compressor`.

---

## 60-Second CLI Self-Audit & Decision Guide

Audit your Docker + DevOps MCP stack locally in under a minute:

```bash
# 1. Measure all local stdio MCP schemas offline (Docker + K8s + GitHub + etc.)
uvx hardfence mcp-audit

# 2. Check whether container logs or schema cache misses drove your last 7 days of burn
uvx hardfence autopsy --days 7
```

**Practical Docker Recommendations:**
1. **Docker mounted alone?** Don't over-engineer Layer 1—just set `tail=100` (never `"all"`) on `fetch_container_logs` and `all=False` on `list_containers`, or run `hardfence mcp-diet` specifically for its `16KB` output rail.
2. **Docker stacked with `kubernetes`, `aws`, `linear`, or `github`?** Fold the entire local `stdio` stack behind **`hardfence mcp-diet`** (`387` tok/turn total across all servers) or **`mcp-compressor`**.
3. **Need lossless container/image JSON arrays?** Stack **Terse** underneath your Layer 1 proxy.

---

## Frequently Asked Questions (FAQ)

### 1. Is 3,232 tokens/turn for Docker MCP worth folding on its own?
Standalone, folding `ckreiling/mcp-server-docker` saves `2,845` tokens/turn (`3,232 -> 387`, `-88.0%`), which is modest compared to `linear` (`77,477`) or `azure` (`48,933`). Folding Docker becomes high-value in two cases: when Docker is mounted alongside other heavy DevOps MCPs (`kubernetes`, `aws`, `github`), and when you want `mcp-diet`'s `16KB` response truncation rail guarding `fetch_container_logs`.

### 2. Why did `minify_tool_schema()` only reduce Docker MCP by 2.5% (`3,232 -> 3,151`)?
Because `ckreiling/mcp-server-docker` already has minimal descriptions (`170` tokens total across 19 tools) and zero `outputSchema`/`annotations`/`_meta` blocks. Almost half of its tokens (`1,550 / 3,232 = 48.0%`) live inside structural Pydantic `anyOf[..., null]` definitions repeated across `recreate_container`, `run_container`, and `create_container`, which minification cannot safely delete without breaking validation.

### 3. What is the biggest Layer 2 token trap in Docker MCP?
`fetch_container_logs` with `tail="all"` (or large line counts) and `list_containers(all=True)` on hosts with many exited containers. A single noisy stack trace dump is replayed on every subsequent turn until context compaction.

### 4. Were these Docker numbers measured on a live Docker daemon or extracted from source?
They are **Public Repo Schema Extraction (`public_repo_extracted`)** metrics derived directly from `ckreiling/mcp-server-docker` (`src/mcp_server_docker/server.py`, commit `57a7df208fdc2362505835f670e53c66f3717c48`) using the deterministic formula `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [Kubernetes MCP (`7,094` tok)](../tools/kubernetes.md) · [AWS MCP (`2,266` tok)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
