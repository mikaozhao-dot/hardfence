[简体中文](../../zh-CN/tools/aws.md) | [All 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Dev & Cloud Roundup](../roundups/dev-cloud-mcp-token-benchmark.md) | [Index](../index.md)

# AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) Token Consumption Benchmark: Prompt-Manual Bloat, Monorepo Sprawl & Batch CLI Payloads

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below is evaluated fairly with its real strengths, tradeoffs, and GitHub links. `hardfence` is strictly `stdio`-only today (no Web GUI, remote Streamable HTTP, or OAuth proxy), requires Python `>=3.11`, and applies a hard `16KB` (`16,384` bytes) response truncation cap rather than lossless JSON serialization. All schema counts can be audited offline via `uvx hardfence mcp-audit`.

> **Data Source Boundary — Public Repo Schema Extraction (`public_repo_extracted`):** Unlike live workstation probes that require active cloud credentials, all AWS MCP token counts in this benchmark were extracted directly from the upstream public repository [`awslabs/mcp`](https://github.com/awslabs/mcp) at commit `6c9aade7988bd352dd7a77427e60efbc087e078a` (`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`) and measured with `hardfence`'s deterministic token estimator: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Executive Summary & Benchmark Snapshot

At first glance, `aws-api-mcp-server` looks deceptively small compared to sprawling multi-endpoint cloud MCP servers. Instead of registering one MCP tool per AWS service or API action, AWS Labs compressed the entire AWS CLI surface behind **3 meta-tools** (`suggest_aws_commands`, `call_aws`, and `get_execution_plan`).

Yet those **3 tools still consume `2,266` raw tokens per turn**—an average of **`755` tokens per tool**, more than double the per-tool density of [Azure MCP](../tools/azure.md) (`368` tok/tool) and [Cloudflare MCP](../tools/cloudflare.md) (`320` tok/tool). Even more revealing: running deterministic schema minification (`minify_tool_schema()`) strips out **85.4%** of that weight (`2,266 → 331` tokens), proving that almost all of `aws-api-mcp-server`'s upfront tax is **prompt-engineering prose**, not parameter complexity.

| Metric | Value | Notes |
|---|---:|---|
| **Measurement Tier** | `Public Repo Schema Extraction` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **Exposed Tools (`tools/list`)** | `3` | `suggest_aws_commands`, `call_aws`, `get_execution_plan` |
| **Raw Upfront Schema Tax** | `2,266` tok/turn | Re-injected on every Turn 1 & cache miss |
| **Average Tokens / Tool** | `755` tok | Highest per-tool prose density among Cloud MCPs |
| **Minified Schema Tokens** | `331` tok | **`-85.4%`** from prose & docstring stripping alone |
| **Folded Proxy Tokens (`hardfence mcp-diet`)** | `387` tok/turn | `mcp_discover` + `mcp_invoke` fixed microkernel (`-82.9%`) |
| **Detected Bloat Tags** | `Verbose prose`, `Deep schemas` | Repeated deprecation banners + inline CLI manuals |

Be candid about the single-server math here: if `aws-api-mcp-server` is the **only** MCP server in your `.mcp.json`, folding it behind `hardfence mcp-diet` drops `2,266 → 387` tokens/turn (`-82.9%`, saving `1,879` tokens/turn), which is actually `56` tokens heavier than pure schema minification (`331` tokens) and adds a discovery round-trip. Folding `aws` does **not** become transformative in isolation—it pays off when `aws-api-mcp-server` sits inside a real DevOps stack alongside `aws-iac-mcp-server` (`8` tools, `4,770` raw tokens), [Kubernetes MCP](../tools/kubernetes.md) (`23` default tools, `7,094` raw tokens), [Azure MCP](../tools/azure.md) (`133` tools, `48,933` raw tokens), and [Cloudflare MCP](../tools/cloudflare.md) (`172` tools, `55,112` raw tokens). On our 5-server workstation reference baseline (`193` tools = `99,331` tok/turn across `davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, and `gbrain` 9/3,471), `mcp-diet` holds the total upfront footprint flat at **`387` tokens/turn (`-99.6%`)**.

---

## Architecture, Deprecation Notice & `top_heavy_tools` Breakdown

Every tool exposed by `aws-api-mcp-server` has its exact token cost broken down below:

| Tool Name | Raw Tokens | Minified Tokens | Minification Delta | Primary Bloat Mechanism |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89.9%` | `3,000`-char prompt manual + 9 natural-language query examples |
| `call_aws` | `907` | `152` | `-83.2%` | `2,791`-char syntax guide, shell restrictions & `anyOf` union types |
| `get_execution_plan` | `424` | `85` | `-80.0%` | `1,305`-char workflow mandate + deprecation header |
| **Total (`3` tools)** | **`2,266`** | **`331`** | **`-85.4%`** | **Prompt prose accounts for >85% of schema weight** |

Three structural findings stand out when inspecting the extracted `server.py` schema directly:

1. **Identical `DEPRECATION NOTICE` copied 3/3 times**: Every single tool (`suggest_aws_commands`, `call_aws`, and `get_execution_plan`) begins with the exact same 3-line `DEPRECATION NOTICE` warning that `aws-api-mcp-server` is entering end of development and instructing the LLM to notify the user at the end of the conversation with a link to `src/aws-api-mcp-server/MIGRATION.md` (recommending migration to the newer unified AWS MCP Server). Repeating that boilerplate across all three tools wastes tokens on every single turn.
2. **Inline Prompt Manuals Disguised as Descriptions**: `suggest_aws_commands` embeds `IMPORTANT`, `DO NOT use`, `Best practices for query formulation`, `CRITICAL: Query Granularity`, a 4-step EC2/EBS decomposition walkthrough, and **9 full example queries** (`3,000` characters total), even though its `inputSchema` is a single `query` string (`maxLength: 2000`). Similarly, `call_aws` spends `2,791` characters lecturing the model on single vs. batch invocation, `--region *`, and forbidden shell operators (`|`, `grep`, `awk`, `>`, `$()`), while its schema wraps `cli_command` in `anyOf[string, array<string>]` and `max_results` in `anyOf[integer, null]`.
3. **Monorepo Sprawl Inside `awslabs/mcp`**: Teams rarely stop at `aws-api-mcp-server`. Inside the same `awslabs/mcp` monorepo sit `aws-iac-mcp-server` (`8` tools, **`4,770` raw tokens**), `ccapi-mcp-server` (`14` tools), and dozens of service-specific servers covering IAM, EKS, S3, Lambda, CloudWatch, and CDK. Mounting just `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` silently stacks 25 tools and >10,000 tokens before any Kubernetes or Git server is added.

---

## Two-Layer Cost Mechanics: Why `aws-api-mcp-server` Still Burns Context

### Layer 1: Prompt-Cache Collapse & Monorepo Stacking
Because `2,266` tokens seems modest next to `55,112`-token catalogs, engineers often ignore AWS in `.mcp.json`. However, Layer 1 waste compounds in two places:
- **Multi-server prefix sensitivity**: Adding or toggling any `awslabs/mcp` service server reorders or mutates the combined tool-list prefix, invalidating Anthropic or OpenAI prompt caches across the entire conversation.
- **5-minute TTL misses during Terraform/CloudFormation applies**: Infrastructure workflows pause frequently while stacks converge or wait on CI checks. Any gap beyond 5 minutes expires the cached prefix, turning the next status check into a fresh cache write across all mounted DevOps schemas.

### Layer 2: `tools/call` Payload Snowball (`--region *` & Batch Fan-Out)
The far larger danger in `aws-api-mcp-server` lives in **Layer 2 (`tools/call`)**. In `call_aws`, the description explicitly instructs the model:
- Use `--region *` to run a command across **all enabled AWS regions** rather than looping region-by-region.
- Pass **arrays of independent commands** to `cli_command` in batch mode whenever possible.

That design saves round-trips—but creates massive response bombs. One unfiltered `call_aws(cli_command="aws ec2 describe-instances --region *")`, an IAM policy tree dump, or a CloudWatch log tail easily emits **20KB–100KB+ of nested AWS JSON** in a single tool response. Once written into message history, that payload is replayed on every subsequent turn until context compaction fires.

---

## 6-Solution Comparison Matrix for Cloud & DevOps MCP Stacks

All six actively maintained MCP token-reduction solutions address AWS workflows differently:

| Solution | Primary Target | License / Runtime | Transports | Mechanism & Interface | Verified Savings | Honest Tradeoffs for AWS Teams |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Proprietary; Anthropic API / Claude Code (`0` proxy processes) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** upfront reduction | Locked to Claude API / Claude Code; unusable in Cursor, Codex CLI, or Antigravity; no Layer 2 JSON compression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Apache-2.0; Rust core + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; tunable `low/medium/high/max`; opt-in `--shrinkfit` (>20k chars) | **70%–97%** upfront reduction | Needs compiled native binaries; no offline non-MCP session billing autopsy or cache-collapse forensics |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | MIT; compiled Go binary + embedded Web UI | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA quarantine + SARIF | High upfront BM25 savings (bypasses 40/128 caps) | Daemon lifecycle + quarantine approvals add weight; no Layer 2 lossless JSON compression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server Isolation | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolated Namespaces/Workspaces with per-tool toggles & metadata overrides | Depends on workspace split granularity | Heavy Docker/DB stack; no per-turn BM25 folding inside an active workspace; upstream notes maintenance delays |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | MIT; Python (`terse-mcp==0.52.2`) transparent proxy | `stdio` | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas | **59.1%** on GitHub API payloads; **40%–80%+** on verbose JSON | **0%** Layer 1 schema folding; one-time primer overhead; must stack with a Layer 1 folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(author)* | Layer 1 + `16KB` Cap + Audit | MIT; pure Python `>=3.11` stdlib (`0` external deps, `0` network imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turn), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` truncation + `token-autopsy` | **`99.6%`** on 5-server baseline (`99,331 → 387`); **`82.9%`** on `aws` alone | **`stdio`-only** (no Web GUI, Streamable HTTP, or OAuth); requires Python `>=3.11`; hard `16KB` truncation drops excess rows |

### Where Each Competitor Wins (and Loses) on AWS
- **When `Terse` shines**: Because AWS CLI JSON (`Reservations`, `Instances`, `SecurityGroups`, `Tags`) repeats identical keys hundreds of times, `Terse` compresses `call_aws` responses by **40%–80%+** without losing a single ARN or tag—unlike `hardfence`'s hard `16KB` truncation, which drops trailing instances and requires `--query` or pagination.
- **When `mcp-compressor` or `mcpproxy-go` wins**: If your AWS migration follows `MIGRATION.md` toward remote Streamable HTTP / OAuth endpoints or combines dozens of community IaC servers with untrusted docstrings, `mcp-compressor`'s HTTP/OAuth support or `mcpproxy-go`'s TPA quarantine and `call_tool_destructive` classification solves problems `stdio`-only `hardfence` cannot touch.
- **When `hardfence` wins**: When you run local `stdio` AWS, IaC, Kubernetes, and Git servers across Cursor, Claude Code, and Codex CLI with zero third-party PyPI dependencies, want `mcp-diet` to flatten the entire stack to `387` tokens/turn, and want `token-autopsy` to verify whether CLI outputs or cache expirations caused your bill spike.

---

## 60-Second CLI Self-Audit & Scenario Decision Guide

Measure your actual AWS + DevOps MCP footprint offline in under a minute (zero network calls):

```bash
# 1. Inspect every configured stdio MCP server's Turn-1 schema tax
uvx hardfence mcp-audit

# 2. Attribute the last 7 days of real session burn (schema vs. Layer 2 payloads vs. cache misses)
uvx hardfence autopsy --days 7

# 3. Fold heavy multi-server stdio stacks behind the 387-token microkernel (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Decision Matrix for AWS Engineers
1. **Only running `aws-api-mcp-server` (3 tools) by itself**: Keep it direct, enforce `--query` JMESPath filters and `max_results`, and wrap it with **Terse** if `call_aws` outputs bloat history.
2. **Running `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes/Cloudflare locally over `stdio`**: Enable **`hardfence mcp-diet`** (or **`mcp-compressor`**) to collapse the whole stack to ~387 tokens/turn, and stack **Terse** underneath for lossless AWS JSON payloads.
3. **Standardized solely on Claude Code**: Use **Anthropic Tool Search (`defer_loading: true`)** with zero proxy processes.
4. **Migrating to remote HTTP/OAuth AWS MCP endpoints or untrusted third-party IaC servers**: Choose **`mcp-compressor`** (HTTP/OAuth + `--shrinkfit`) or **`mcpproxy-go`** (TPA quarantine + destructive-tool gates).
5. **Separating AWS production ops from frontend coding in a GUI**: Use **MetaMCP** workspaces so AWS tools never load during unrelated tasks.

---

## Frequently Asked Questions (FAQ)

### 1. Why does `aws-api-mcp-server` average 755 tokens per tool when it only has 3 tools?
Over **85%** of its `2,266`-token footprint comes from prompt-engineering prose embedded inside `description` fields: all 3 tools repeat an identical 3-line `DEPRECATION NOTICE`, `suggest_aws_commands` embeds 9 natural-language query examples and granularity rules (`3,000` chars), and `call_aws` embeds batch/shell restrictions (`2,791` chars). Running `minify_tool_schema()` drops the server from `2,266` to `331` tokens (`-85.4%`).

### 2. Is folding `aws-api-mcp-server` alone worth adding a proxy?
Alone, `hardfence mcp-diet` reduces `aws-api-mcp-server` from `2,266 → 387` tokens/turn (`-82.9%`), saving `1,879` tokens/turn while adding one discovery call (`387` is slightly higher than pure minification's `331` tokens). Folding becomes clearly worthwhile when `aws-api-mcp-server` is stacked with `aws-iac-mcp-server` (`4,770` tok), `ccapi-mcp-server` (`14` tools), Kubernetes, Azure, or Cloudflare in one `.mcp.json`.

### 3. What causes Layer 2 token explosions in AWS MCP workflows?
`call_aws` explicitly encourages `--region *` (multi-region fan-out) and batch arrays of CLI commands. Running unfiltered `describe-*` or log commands across all enabled regions frequently returns 20KB–100KB+ of AWS JSON per turn, which replays across every subsequent turn unless filtered with AWS CLI `--query` / `max_results`, compressed losslessly with `Terse`, or capped at `16KB` by `mcp-diet`.

### 4. Does `aws-api-mcp-server` still receive active feature updates?
No—every tool schema in the extracted commit (`6c9aade7988bd352dd7a77427e60efbc087e078a`) opens with `DEPRECATION NOTICE: The AWS API MCP server is entering end of development` and points users to `src/aws-api-mcp-server/MIGRATION.md` to migrate to the newer AWS MCP Server.

---

## Related Benchmarks
- [50 MCP Tools Master Token Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser, Dev & Cloud Infra MCP Token Benchmark](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Azure MCP (`Azure/azure-mcp`) Token Benchmark](../tools/azure.md)
- [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token Benchmark](../tools/cloudflare.md)
- [Kubernetes MCP (`containers/kubernetes-mcp-server`) Token Benchmark](../tools/kubernetes.md)
