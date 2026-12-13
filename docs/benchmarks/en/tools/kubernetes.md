[简体中文](../../zh-CN/tools/kubernetes.md) | [All 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# Kubernetes MCP Token Cost Benchmark: 23 Default Tools (7,094 Tok/Turn), Optional Toolsets, and API Object Bloat

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and repository links, and all local benchmark numbers can be reproduced offline via `uvx hardfence mcp-audit`.

`containers/kubernetes-mcp-server` is a high-performance Go MCP server for inspecting clusters, tailing pod logs, checking resource metrics, and applying manifests. Under its default configuration (`["core", "config"]`), it registers **23 tools totaling 7,094 raw input tokens per turn**. Turn on its optional toolsets (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`), however, and the catalog adds **43+ extra tools (`66+` total)**—immediately crossing Cursor's `40`-tool cap while injecting massive Kubernetes API JSON dumps (`managedFields`, `last-applied-configuration`, and unbounded `pods_log` streams) into conversation history.

---

## Data Source Boundary & Benchmark Summary

- **Data Source Tier:** `Public Repo Schema Extraction` (`public_repo_extracted`)
- **Evidence Reference:** [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **Deterministic Token Formula:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Toolset Scope Note:** Extracted default enabled toolsets `["core", "config"]` (`23` tools per `pkg/config/config.go`). Enabling optional toolsets (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) adds `43+` additional tools.

| Metric | Value | Notes |
| :--- | ---: | :--- |
| **Exposed Tools (`tool_count`)** | **23** | Default `["core", "config"]`; expands to `66+` tools with optional toolsets |
| **Raw Schema Weight (`raw_tokens`)** | **7,094** tok/turn | `31,754` raw UTF-8 JSON bytes on Turn 1 |
| **Average Weight (`avg_tokens_per_tool`)** | **308** tok/tool | Driven by duplicated root/property descriptions and regex patterns |
| **Minified Weight (`minified_tokens`)** | **3,818** tok/turn | **`-46.2%`** via `minify_tool_schema()` even with zero `outputSchema` blocks |
| **Folded Proxy Weight (`folded_tokens`)** | **387** tok/turn | `mcp_discover` + `mcp_invoke` microkernel (`hardfence mcp-diet`) |
| **Total Turn-1 Reduction (`reduction_pct`)** | **-94.5%** | `7,094 -> 387` tokens/turn (even larger when optional toolsets are active) |
| **Bloat Diagnosis Tags (`bloat_tags`)** | `Verbose prose` | Root + property duplication and repeated `fieldSelector`/`limit`/`continue` blocks |

In a multi-server cloud/DevOps stack—much like our 5-server workstation benchmark (`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193 tools, 99,331 tok/turn -> 387 folded, -99.6%**, or `comfy-mcp` `39` tools ≈ `19,341` tok/turn)—Kubernetes (`7,094` tok default, `~20k+` with optional toolsets) combines with Docker, AWS, Azure, and GitHub to build a heavy Turn-1 prefix.

---

## Why Kubernetes MCP Burns Context: Two-Layer Cost Breakdown

### Layer 1: Root/Property Duplication & Repeated Pagination Prose

Examining the `23` extracted Go tool definitions reveals a distinct schema quirk. `containers/kubernetes-mcp-server` emits **`0/23` `outputSchema`**, **`0/23` `annotations`**, and **`0/23` `_meta`** blocks—yet `minify_tool_schema()` still cuts **46.2% (`7,094 -> 3,818` tokens)**. Why?

1. **Duplicate `description` and `pattern` regex strings at `inputSchema` root (`depth=0`) and inside `properties.*` (`depth=1`):** In tools such as `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list`, and `resources_list`, the Go schema generator hoists a property's `description` and validation `pattern` (e.g., `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`) onto the root `inputSchema` object *and* keeps the exact same strings inside `properties.*`.
2. **Repeated `fieldSelector`, `limit`, and `continue` essays (`1,273` description tokens):** Seven list/top tools (`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`) repeat identical multi-sentence documentation explaining `limit` (`max_backend_response_bytes`), opaque `continue` pagination tokens, and `kubernetes.io/docs/.../field-selectors/` links.
3. **Optional Toolset Cliff (`23 -> 66+` tools):** Enabling `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, and `kcp` adds `43+` tools, pushing `tools/list` past Cursor's `40`-tool limit and doubling or tripling Turn-1 tokens.

#### Top 5 Heaviest Tools in `containers/kubernetes-mcp-server` (Default `core` + `config`)

| Rank | Tool Name | Raw Tokens | Minified Tokens | Structural Driver |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | Duplicated root/property `pattern` + `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` prose |
| 2 | `pods_top` | **545** | **278** | Duplicated root/property regex & descriptions + `all_namespaces`/`namespace`/`name`/`label_selector` params |
| 3 | `pods_list_in_namespace` | **521** | **257** | Duplicated `fieldSelector` supported-fields list + `limit`/`continue` pagination essays |
| 4 | `pods_list` | **519** | **221** | Same `fieldSelector`/`labelSelector`/`limit`/`continue` repetition across all namespaces |
| 5 | `events_list` | **477** | **220** | Duplicated `namespace` root description + 11-field `fieldSelector` list + `limit`/`continue` |

### Layer 2: `managedFields`, `last-applied-configuration`, and Log Dumps (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

Kubernetes MCP's **Layer 2 (`tools/call` output)** is notoriously explosive in production cluster debugging:
- **Verbose API object bloat:** `pods_list`, `pods_list_in_namespace`, `pods_get`, and `resources_list` return raw Kubernetes YAML/JSON resources containing `metadata.managedFields` (often longer than the entire container spec), `status.conditions`, and massive `kubectl.kubernetes.io/last-applied-configuration` annotations. Listing `50` pods across a busy namespace easily dumps `40,000–120,000+` tokens in one response.
- **Unbounded limits and log streams:** The schema itself warns that omitting `limit` or setting `limit: 0` tries to list everything (*"fails if the response exceeds max_backend_response_bytes"*). For logs, `nodes_log` uses `tailLines` (`Optional, 0 means all logs`), whereas `pods_log` uses `tail` (`Optional, default: 100`)—passing `nodes_log(tailLines=0)` or an oversized `pods_log(tail=...)` value can dump megabytes of kubelet or crashloop output straight into conversation history.

---

## Fair Comparison: 6 MCP Token-Reduction Tools

| Solution | Primary Target | License & Ref | Runtime & Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: Schemas | Proprietary ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Server-side Anthropic API / Claude Code (`0` local proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Vendor-locked to Anthropic API & Claude Code; **does not guard Layer 2 `pods_list` / `pods_log` dumps** |
| **Atlassian Labs `mcp-compressor`** | Layer 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust core + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` facade + opt-in `--shrinkfit` (>20,000 chars) | **70%–97%** upfront; `--shrinkfit` caps >20k outputs | Native Rust/PyO3/napi-rs dependencies; ideal if running `kubernetes-mcp-server` remotely over HTTP; no offline session autopsy |
| **`mcpproxy-go`** | Layer 1: Schemas + Security | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Compiled Go single binary (+ Web UI / macOS tray); `stdio`, `streamable-http`, `sse` | Local BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA quarantine & SARIF | High upfront BM25 reduction (bypasses 40/128 caps) | Daemon lifecycle + quarantine approvals add weight; no Layer 2 lossless JSON compression |
| **MetaMCP** | Layer 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isolates servers into Namespaces/Workspaces with per-tool toggles | Depends on manual split/toggles | Requires Docker/Node.js + DB; no per-turn BM25 folding inside an active workspace; upstream README notes maintenance delays |
| **Terse** | Layer 2: Responses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparent `stdio` proxy | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub API; **40%–80%+** on repetitive JSON | Excellent for repetitive `pods_list` / `events_list` JSON arrays, **does not fold Layer 1 schemas**, and helps less on unstructured `pods_log` text |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pure Python `>=3.11` stdlib (`0` external deps, `0` network imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn) via `<0.2ms` BM25 + `minify_tool_schema()` + `16KB` cap + `token-autopsy` | **94.5%** on K8s (`7,094 -> 387`); **99.6%** on 5-server workstation (`99,331 -> 387`) | **`stdio`-only** (cannot proxy remote in-cluster HTTP/SSE `kubernetes-mcp-server`); requires **Python >=3.11**; hard **`16KB` truncation** clips long pod lists/logs instead of lossless Terse encoding |

### Remote Cluster HTTP vs. Local `kubeconfig` `stdio`

Because `containers/kubernetes-mcp-server` can run either **locally over `stdio`** (reading your `~/.kube/config`) or **remotely over Streamable HTTP/SSE** inside a cluster or bastion host, choose accordingly:
- **Local `stdio` mode:** `hardfence mcp-diet` folds `23` (or `66+`) tools to `387` tokens/turn (`-94.5%`) and caps accidental `pods_list` / `pods_log` floods at `16KB`. Stack **Terse** underneath if you need lossless large pod tables.
- **Remote HTTP/SSE cluster endpoint:** `hardfence` is `stdio`-only today; use **Atlassian Labs `mcp-compressor`** (`--shrinkfit` enabled) or **`mcpproxy-go`**.

---

## 60-Second CLI Self-Audit & Decision Guide

```bash
# 1. Measure local stdio MCP schemas offline (verify whether optional K8s toolsets are enabled)
uvx hardfence mcp-audit

# 2. Attribute 7-day token waste (schema cache misses vs. pods_list / pods_log dumps)
uvx hardfence autopsy --days 7
```

**Kubernetes Cost-Control Checklist:**
1. **Disable unused optional toolsets** unless you actively need `tekton`, `kcp`, `otelcol`, or `alertmanagement`—keeping `["core", "config"]` limits raw schemas to `23` tools (`7,094` tok) instead of `66+`.
2. **Always enforce `limit` (e.g., `20–50`), `pods_log` `tail` (default `100`; avoid large `tail` values), and `nodes_log` `tailLines` (e.g., `100`, never `0`)** in agent instructions so `pods_list`, `pods_log`, and `nodes_log` do not dump full cluster state or multi-megabyte log streams.
3. **Fold Layer 1 + Guard Layer 2:** Use **`hardfence mcp-diet`** (`387` tok/turn + `16KB` rail) for local `stdio` `kubeconfig` workflows, **`mcp-compressor`** for remote HTTP endpoints, and stack **Terse** when inspecting large structured cluster tables losslessly.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `minify_tool_schema()` cut Kubernetes MCP by 46.2% (`7,094 -> 3,818`) when it has no `outputSchema`?
`containers/kubernetes-mcp-server` generates duplicate `description` and `pattern` regex strings at both the root `inputSchema` level (`depth=0`) and inside individual `properties.*` (`depth=1`), alongside repeated `fieldSelector`, `limit`, and `continue` pagination prose across seven list/top tools. Stripping root-level duplication and tightening long prose removes `3,276` tokens (`-46.2%`), while BM25 folding cuts the full `7,094` down to `387` (`-94.5%`).

### 2. How many tools does `kubernetes-mcp-server` expose if optional toolsets are enabled?
The `23`-tool (`7,094`-token) baseline covers only the default `["core", "config"]` toolsets (`pkg/config/config.go`). Enabling optional toolsets (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) adds `43+` additional tools—pushing past `66` tools and breaking Cursor's `40`-tool limit.

### 3. Why do `pods_list` and `resources_list` burn so many tokens even after schema folding?
Layer 2 response bloat: Kubernetes API objects include verbose `metadata.managedFields`, `status.conditions`, and `last-applied-configuration` annotations. Always pass `limit` and `labelSelector`/`fieldSelector` filters, avoid `nodes_log(tailLines=0)` and large `pods_log(tail=...)` values (default `100`), and use a `16KB` truncation rail (`hardfence mcp-diet`) or `--shrinkfit` (`mcp-compressor`) as a safety net.

### 4. Can `hardfence` proxy a `kubernetes-mcp-server` deployed remotely over HTTP inside a cluster?
No. `hardfence`'s `mcp-diet` proxy is strictly `stdio`-only and requires Python `>=3.11`. It works when `kubernetes-mcp-server` runs locally over `stdio`, whereas remote Streamable HTTP or SSE deployments should use `Atlassian Labs mcp-compressor` or `mcpproxy-go`.

---

## Related Benchmarks
- **Master Overview:** [50 MCP Token Benchmark Master Table](../roundups/50-mcp-token-benchmark.md)
- **Category Roundup:** [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Peer Benchmarks:** [Docker MCP (`3,232` tok)](../tools/docker.md) · [AWS MCP (`2,266` tok)](../tools/aws.md) · [Azure MCP (`48,933` tok)](../tools/azure.md)
