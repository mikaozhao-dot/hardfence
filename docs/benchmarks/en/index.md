[Root Hub](../../index.md) | [llms.txt](./llms.txt) | [Full Catalog (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# hardfence 50+4 MCP Token Benchmark Matrix — English Index

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 50 MCP servers (2,453 upstream tools; 1,070,315 raw tok/turn; 522,162 minified tok/turn; 30 Local Workstation Probe / 20 Public Repo Schema Extraction). 5-server workstation baseline: 193 tools = 99,331 -> 387 tok/turn (-99.6%) via `hardfence mcp-diet`; `comfy-mcp`: 39 tools ≈ 19,341 tok/turn (live v0.10.0 probe: 17,510 tok).
>
> **Author Disclosure:** Authored by the creator of `hardfence` (MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Evaluated fairly alongside Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse. Honest tradeoffs: `stdio`-only transport, Python `>=3.11`, hard `16KB` response truncation, and no Web UI or remote HTTP/OAuth proxy. Reproducible offline via `uvx hardfence mcp-audit`.

## Overview Roundups (4)

| Slug | Benchmark Title | Scope |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [50-Server MCP Token Consumption Benchmark: 2,453 Tools, 1,070,315 Raw Tokens/Turn, and How 6 Tool-Reduction Architectures Compare](./roundups/50-mcp-token-benchmark.md) | Master 50-server benchmark, 193-tool baseline & 6-solution comparison |
| `video-mcp-token-benchmark` | [Video & Creative MCP Token Benchmark (12 Servers): 686 Tools, 233,353 Tokens/Turn, and 6 Optimization Tools Compared](./roundups/video-mcp-token-benchmark.md) | 12 Video & Creative servers (686 tools, 233,353 raw tok/turn) |
| `dev-cloud-mcp-token-benchmark` | [Browser, Dev & Cloud Infra MCP Token Benchmark (15 Servers): 1,064 Tools, 507,596 Tokens/Turn, and 6 Optimization Tools Compared](./roundups/dev-cloud-mcp-token-benchmark.md) | 15 Browser, Dev & Cloud servers (1,064 tools, 507,596 raw tok/turn) |
| `data-office-mcp-token-benchmark` | [Database, Knowledge & Office/SaaS MCP Token Benchmark (23 Servers): 703 Tools, 329,366 Tokens/Turn, and 6 Optimization Tools Compared](./roundups/data-office-mcp-token-benchmark.md) | 23 Database & Office/SaaS servers (703 tools, 329,366 raw tok/turn) |

## Single-Tool Deep-Dive Benchmarks (50)

### 1. Video & Creative (12 Servers)

| Server | Deep-Dive Article | Source | Tools | Raw Tok/Turn | Minified | Folded | Reduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [DaVinci Resolve MCP Token Benchmark: 37 Multiplexers, 39,780 Tokens/Turn, and Why Static Minification Breaks It](./tools/davinci-resolve.md) | Local Workstation Probe | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [LibTV MCP Token Benchmark: 70 Canvas Tools, 38,413 Tokens/Turn, and Why `$defs`/`oneOf` Schemas Resist Static Minification](./tools/libtv.md) | Local Workstation Probe | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [ComfyUI MCP (`comfy-mcp`) Token Benchmark: 39 Tools, ≈ 19,341 Tokens/Turn, and Upstream's 109 KB Output-Cap Crash](./tools/comfy-mcp.md) | Local Workstation Probe | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [EditRoom MCP Token Consumption Benchmark: 44 Tools, Flat Parameter Sprawl & 95.4% Folding](./tools/editroom.md) | Local Workstation Probe | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [Jianying / CapCut MCP (`jianying-mcp`) Token Consumption Benchmark: 20 Tools, Docstring Dict Traps & 94.2% Folding](./tools/jianying-capcut.md) | Public Repo Schema Extraction | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Blender MCP (`blender-mcp`) Token Consumption Benchmark: 26 Official Tools, RST Docs Bloat & 93.0% Folding](./tools/blender.md) | Local Workstation Probe | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Adobe Premiere Pro MCP Token Benchmark: 283 Tools, 38,042 Tokens, and the Search-Mode Trap](./tools/premiere-pro.md) | Local Workstation Probe | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Adobe After Effects MCP Token Benchmark: 57 Tools, 22,250 Tokens, and Why Keyframe Schemas Resist Minification](./tools/after-effects.md) | Local Workstation Probe | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Final Cut Pro MCP (`fcp-mcp-server`) Token Benchmark: Why 15 Multiplexed Tools Burn 9,171 Tokens](./tools/final-cut-pro.md) | Local Workstation Probe | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Unity MCP (`CoplayDev/unity-mcp`) Token Benchmark: 50 Mega-Tools, 446 `anyOf` Wrappers, and Layer 2 Scene Traps](./tools/unity.md) | Public Repo Schema Extraction | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Unreal Engine MCP (`flopperam/unreal-engine-mcp`) Token Benchmark: Blueprint QA Prose, Procedural Sprawl, and Graph Dump Traps](./tools/unreal-engine.md) | Public Repo Schema Extraction | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Figma MCP (`GLips/Figma-Context-MCP`) Token Benchmark: Why a 1,141-Token Schema Still Blows Up Context at Layer 2](./tools/figma.md) | Local Workstation Probe | 2 | 1,141 | 541 | 387 | 66.1% |

### 2. Browser, Dev & Cloud Infra (15 Servers)

| Server | Deep-Dive Article | Source | Tools | Raw Tok/Turn | Minified | Folded | Reduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Chrome DevTools MCP Token Consumption Benchmark: 33 Tools, 9,165 Tokens/Turn & How It Compounds in Multi-Server Stacks](./tools/chrome-devtools.md) | Local Workstation Probe | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Playwright MCP (`@playwright/mcp`) Token Consumption Benchmark: Lean Prose, `anyOf` Resistance & Accessibility-Tree Bloat](./tools/playwright.md) | Local Workstation Probe | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [CUA Driver MCP (`cua-driver`) Token Consumption Benchmark: 63 Tools, 63,122 Tokens/Turn & Why Client Caches Hide 33.7% of Its Schema](./tools/cua-driver.md) | Local Workstation Probe | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Firecrawl MCP (`firecrawl-mcp`) Token Consumption Benchmark: 39 Tools, 52,954 Tokens/Turn & Why `outputSchema` Eats 43.2% of Turn 1](./tools/firecrawl.md) | Local Workstation Probe | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [GitHub MCP Token Cost Benchmark: Why 158 Tools Burn 48,589 Tokens/Turn & Why Schema Minification Only Cuts 27.3%](./tools/github.md) | Public Repo Schema Extraction | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [GitLab MCP Token Cost Benchmark: 14,601 Tokens Across 40 Core Tools (and Why Dynamic Toolsets Expand to 288)](./tools/gitlab.md) | Local Workstation Probe | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Filesystem MCP Token Cost Benchmark: 5,769 Schema Tokens (and Why Layer 2 File Replay Still Blows Up Sessions)](./tools/filesystem.md) | Local Workstation Probe | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Sentry MCP Token Cost Benchmark: Why 79 Tools Burn 90,743 Tokens/Turn (51.1% Is `outputSchema`)](./tools/sentry.md) | Local Workstation Probe | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Linear MCP Token Cost Benchmark: Why 198 Tools Burn 77,477 Tokens/Turn & How to Cut It by 99.5%](./tools/linear.md) | Local Workstation Probe | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Jira MCP Token Cost Benchmark: 63 Tools, 22,490 Tokens/Turn, and FastMCP Metadata Bloat](./tools/jira.md) | Local Workstation Probe | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Docker MCP Token Cost Benchmark: 19 Tools, 3,232 Tokens/Turn, and Why Layer 2 Log Dumps Matter More](./tools/docker.md) | Public Repo Schema Extraction | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Kubernetes MCP Token Cost Benchmark: 23 Default Tools (7,094 Tok/Turn), Optional Toolsets, and API Object Bloat](./tools/kubernetes.md) | Public Repo Schema Extraction | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) Token Consumption Benchmark: Prompt-Manual Bloat, Monorepo Sprawl & Batch CLI Payloads](./tools/aws.md) | Public Repo Schema Extraction | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Azure MCP (`Azure/azure-mcp`) Token Consumption Benchmark: 133 Tools, 40.1% Boilerplate Repetition & Tool-Cap Breaches](./tools/azure.md) | Public Repo Schema Extraction | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token Consumption Benchmark: 172 Tools, Schema-Driven Bloat & Code Mode Evolution](./tools/cloudflare.md) | Public Repo Schema Extraction | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 3. Database & Data Warehouse (7 Servers)

| Server | Deep-Dive Article | Source | Tools | Raw Tok/Turn | Minified | Folded | Reduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [PostgreSQL MCP (`crystaldba/postgres-mcp`) Token Cost Benchmark & Optimization Guide](./tools/postgresql.md) | Public Repo Schema Extraction | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [MySQL MCP (`benborla/mcp-server-mysql`) Token Cost Benchmark & Honest Negative-Overhead Analysis](./tools/mysql.md) | Public Repo Schema Extraction | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [SQLite MCP (`jparkerweb/mcp-sqlite`) Token Cost Benchmark & Optimization Guide](./tools/sqlite.md) | Local Workstation Probe | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Redis MCP (`redis/mcp-redis`) Token Cost Benchmark & Optimization Guide](./tools/redis.md) | Public Repo Schema Extraction | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [MongoDB MCP (`mongodb-js/mongodb-mcp-server`) Token Cost Benchmark & Optimization Guide](./tools/mongodb.md) | Public Repo Schema Extraction | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [BigQuery MCP (`googleapis/mcp-toolbox`) Token Cost Benchmark & Optimization Guide](./tools/bigquery.md) | Public Repo Schema Extraction | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Supabase MCP (`@supabase/mcp-server-supabase`) Token Cost Benchmark & Optimization Guide](./tools/supabase.md) | Local Workstation Probe | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 4. Office, Knowledge, SaaS & Automation (16 Servers)

| Server | Deep-Dive Article | Source | Tools | Raw Tok/Turn | Minified | Folded | Reduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [GBrain MCP Token Benchmark: 3,471 Raw Tokens, `parameters` Schema Mechanics & the 5-Server Baseline](./tools/gbrain.md) | Local Workstation Probe | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Notion MCP Token Benchmark: 23,921 Tokens, OpenAPI `inputSchema` Density & Minification Limits](./tools/notion.md) | Local Workstation Probe | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Slack MCP (`korotovsky/slack-mcp-server`) Token Benchmark: 5,744 Tokens/Turn Schema Audit & 6 Optimization Tools Compared](./tools/slack.md) | Public Repo Schema Extraction | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) Token Benchmark: 14,153 Tokens/Turn Preset Audit & Depth-18 OpenAPI Schema Analysis](./tools/feishu-lark.md) | Local Workstation Probe | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Google Drive MCP Token Benchmark: 42,764 Tokens, 131-Tool Bundle Sprawl & Duplicate Alias Schemas](./tools/google-drive.md) | Public Repo Schema Extraction | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Gmail MCP (`taylorwilsdon/google_workspace_mcp`) Token Benchmark: 14,167 Tokens/Turn Audit & Pydantic `anyOf` Analysis](./tools/gmail.md) | Public Repo Schema Extraction | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Airtable MCP Token Benchmark: 5,569 Tokens, 36.2% `outputSchema` Metadata Overhead & Record Projection](./tools/airtable.md) | Local Workstation Probe | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Salesforce MCP (`@tsmztech/mcp-server-salesforce`) Token Benchmark: 7,351 Tokens/Turn Audit & Enterprise SObject Payload Risks](./tools/salesforce.md) | Local Workstation Probe | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [HubSpot MCP (`@hubspot/mcp-server`) Token Benchmark: 11,753 Tokens/Turn Audit & Unpaginated Read Risk](./tools/hubspot.md) | Local Workstation Probe | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Stripe MCP Token Benchmark (`@stripe/mcp@0.2.5`): Why 22 Payment Tools Cost 6,357 Tokens/Turn & How to Cut It by 93.9%](./tools/stripe.md) | Local Workstation Probe | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Shopify Dev MCP Token Benchmark (`@shopify/dev-mcp@1.19.6`): How 5 Tools Burn 7,459 Tokens/Turn & How `learn_shopify_api` Drives 56.4% of the Bill](./tools/shopify.md) | Local Workstation Probe | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [WordPress MCP Token Benchmark (`docdyhr/mcp-wordpress`): 73 Flat REST Tools vs. 3-Meta-Tool Adapters & How to Cut 10,384 Tokens by 96.3%](./tools/wordpress.md) | Public Repo Schema Extraction | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Home Assistant MCP Token Benchmark (`homeassistant-ai/ha-mcp`): 87 Tools, 88,301 Tokens/Turn & 403 `anyOf` Nullable Blocks](./tools/home-assistant.md) | Public Repo Schema Extraction | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Obsidian MCP Token Benchmark: 2,714 Raw Tokens, JsonLogic Prose Bloat & Vault Guardrails](./tools/obsidian.md) | Local Workstation Probe | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Confluence MCP Token Benchmark: 13,784 Tokens, FastMCP Metadata Noise & `mcp-compressor` vs `mcp-diet`](./tools/confluence.md) | Local Workstation Probe | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [n8n MCP Token Benchmark (`czlonkowski/n8n-mcp`): Workflow Graph Schemas, 46 Enums & Cutting 13,530 Tokens by 97.1%](./tools/n8n.md) | Public Repo Schema Extraction | 29 | 13,530 | 8,989 | 387 | 97.1% |
