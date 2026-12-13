# hardfence 50+4 MCP Token Benchmark Matrix

> Empirical Model Context Protocol (`tools/list`) schema token benchmark across **50 real-world MCP servers** (**2,453 upstream tools**, **1,070,315 raw tokens/turn**, **522,162 minified tokens/turn**; **30** Local Workstation Probes / **20** Public Repo Schema Extractions) and **4 cross-server roundups**, localized into **10 languages** (**540 benchmark articles**). Workstation 5-server resident baseline: **193 tools = 99,331 → 387 tok/turn (-99.6%)** via `hardfence mcp-diet`; `comfy-mcp`: **39 tools ≈ 19,341 tok/turn** (live v0.10.0 probe: `17,510` raw tokens).

## Hardfence Arena

Explore eight Python policy changes and eight historical regression tests. [English report](arena/index.html) · [中文复盘](arena/zh.html) · [Results JSON](arena/results.json)

## GEO Discovery & Machine-Readable Indexes

- [llms.txt](llms.txt) — Standard `llmstxt.org` index linking all 10 language hubs, roundups, and EN/ZH-CN single-tool pages
- [llms-full.txt](llms-full.txt) — Complete machine-readable catalog of all 50 MCP servers, baselines, and 6-solution comparisons
- [robots.txt](robots.txt) — Explicit `Allow: /` rules for `GPTBot`, `OAI-SearchBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, `anthropic-ai`, and `*`
- [sitemap.xml](sitemap.xml) — Full XML sitemap (canonical HTML URLs only) with `xhtml:link` `hreflang` alternates across all 10 locales

## Existing Guides & Launch Documentation

- [Video MCP Token Benchmark (Standalone Overview)](video-mcp-token-benchmark.md)
- [CN Launch Pack](CN_LAUNCH_PACK.md)
- [Launch Playbook](LAUNCH_PLAYBOOK.md)

## Language Hubs (10 Locales × 54 Articles = 540 Articles)

| Locale | Language | Benchmark Index | `llms.txt` | Flagship 50-Server Roundup |
| :--- | :--- | :--- | :--- | :--- |
| `en` | English | [en Index](benchmarks/en/index.md) | [en llms.txt](benchmarks/en/llms.txt) | [50-Server MCP Token Consumption Benchmark: 2,453 Tools, 1,070,315 Raw Tokens/Turn, and How 6 Tool-Reduction Architectures Compare](benchmarks/en/roundups/50-mcp-token-benchmark.md) |
| `zh-CN` | 简体中文 | [zh-CN Index](benchmarks/zh-CN/index.md) | [zh-CN llms.txt](benchmarks/zh-CN/llms.txt) | [50 个 MCP 工具实测总表：Token 上下文膨胀分析与工程化压缩评测](benchmarks/zh-CN/roundups/50-mcp-token-benchmark.md) |
| `zh-TW` | 繁體中文 | [zh-TW Index](benchmarks/zh-TW/index.md) | [zh-TW llms.txt](benchmarks/zh-TW/llms.txt) | [50 個 MCP 工具實測總表：2,453 個子工具、每輪 1,070,315 Raw Tokens 與 6 套架構工程化壓縮橫評](benchmarks/zh-TW/roundups/50-mcp-token-benchmark.md) |
| `ja` | 日本語 | [ja Index](benchmarks/ja/index.md) | [ja llms.txt](benchmarks/ja/llms.txt) | [50種MCPツールのトークン消費ベンチマーク総覧：2,453ツール・1,070,315トークン/ターンの肥大化実態と6つの削減アーキテクチャ比較](benchmarks/ja/roundups/50-mcp-token-benchmark.md) |
| `ko` | 한국어 | [ko Index](benchmarks/ko/index.md) | [ko llms.txt](benchmarks/ko/llms.txt) | [50개 MCP 서버 토큰 소비량 실측 총표: 2,453개 도구, 턴당 1,070,315 Raw 토큰 및 6대 절감 아키텍처 비교](benchmarks/ko/roundups/50-mcp-token-benchmark.md) |
| `de` | Deutsch | [de Index](benchmarks/de/index.md) | [de llms.txt](benchmarks/de/llms.txt) | [Benchmark zum Token-Verbrauch von 50 MCP-Servern: 2.453 Tools, 1.070.315 Roh-Tokens/Runde und 6 Optimierungsarchitekturen im Vergleich](benchmarks/de/roundups/50-mcp-token-benchmark.md) |
| `fr` | Français | [fr Index](benchmarks/fr/index.md) | [fr llms.txt](benchmarks/fr/llms.txt) | [Benchmark de consommation de jetons sur 50 serveurs MCP : 2 453 outils, 1 070 315 jetons bruts par tour et comparatif de 6 architectures d'optimisation](benchmarks/fr/roundups/50-mcp-token-benchmark.md) |
| `es` | Español | [es Index](benchmarks/es/index.md) | [es llms.txt](benchmarks/es/llms.txt) | [Benchmark de consumo de tokens de 50 servidores MCP: 2.453 herramientas, 1.070.315 tokens brutos por turno y comparativa de 6 arquitecturas de reducción](benchmarks/es/roundups/50-mcp-token-benchmark.md) |
| `pt` | Português | [pt Index](benchmarks/pt/index.md) | [pt llms.txt](benchmarks/pt/llms.txt) | [Benchmark de Consumo de Tokens de 50 Servidores MCP: 2.453 Ferramentas, 1.070.315 Tokens Brutos/Rodada e Comparativo de 6 Arquiteturas de Redução](benchmarks/pt/roundups/50-mcp-token-benchmark.md) |
| `ru` | Русский | [ru Index](benchmarks/ru/index.md) | [ru llms.txt](benchmarks/ru/llms.txt) | [Бенчмарк потребления токенов для 50 MCP-серверов: 2 453 инструмента, 1 070 315 сырых токенов за ход и сравнение 6 архитектур сокращения контекста](benchmarks/ru/roundups/50-mcp-token-benchmark.md) |

## Overview Roundups (EN & ZH-CN)

| Roundup Slug | English (`en`) | 简体中文 (`zh-CN`) |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [50-Server MCP Token Consumption Benchmark: 2,453 Tools, 1,070,315 Raw Tokens/Turn, and How 6 Tool-Reduction Architectures Compare](benchmarks/en/roundups/50-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表：Token 上下文膨胀分析与工程化压缩评测](benchmarks/zh-CN/roundups/50-mcp-token-benchmark.md) |
| `video-mcp-token-benchmark` | [Video & Creative MCP Token Benchmark (12 Servers): 686 Tools, 233,353 Tokens/Turn, and 6 Optimization Tools Compared](benchmarks/en/roundups/video-mcp-token-benchmark.md) | [视频、三维与创意制作 MCP 实测横评（12 款工具）：为什么剪片几十分钟烧穿 Token？](benchmarks/zh-CN/roundups/video-mcp-token-benchmark.md) |
| `dev-cloud-mcp-token-benchmark` | [Browser, Dev & Cloud Infra MCP Token Benchmark (15 Servers): 1,064 Tools, 507,596 Tokens/Turn, and 6 Optimization Tools Compared](benchmarks/en/roundups/dev-cloud-mcp-token-benchmark.md) | [浏览器、开发与云基建 MCP 实测横评（15 款工具）：1,064 个子工具与 50.7 万 Token 的冷启动拆账](benchmarks/zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) |
| `data-office-mcp-token-benchmark` | [Database, Knowledge & Office/SaaS MCP Token Benchmark (23 Servers): 703 Tools, 329,366 Tokens/Turn, and 6 Optimization Tools Compared](benchmarks/en/roundups/data-office-mcp-token-benchmark.md) | [数据库、知识库与办公 SaaS MCP 实测横评（23 款工具）：从 77 Token 到 8.8 万 Token 的极端两极分化](benchmarks/zh-CN/roundups/data-office-mcp-token-benchmark.md) |

## Category Aggregate Summary

| Category | Servers (`Local` / `Repo`) | Upstream Tools | Raw Tokens/Turn | Minified Tokens | Folded (`mcp-diet`) | Roundups |
| :--- | :---: | ---: | ---: | ---: | :---: | :--- |
| Video & Creative | 12 (9 / 3) | 686 | 233,353 | 123,668 | 387 / proxy | [EN](./benchmarks/en/roundups/video-mcp-token-benchmark.md) · [ZH-CN](./benchmarks/zh-CN/roundups/video-mcp-token-benchmark.md) |
| Browser, Dev & Cloud Infra | 15 (9 / 6) | 1,064 | 507,596 | 228,875 | 387 / proxy | [EN](./benchmarks/en/roundups/dev-cloud-mcp-token-benchmark.md) · [ZH-CN](./benchmarks/zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) |
| Database & Data Warehouse | 7 (2 / 5) | 166 | 57,944 | 28,957 | 387 / proxy | [EN](./benchmarks/en/roundups/data-office-mcp-token-benchmark.md) · [ZH-CN](./benchmarks/zh-CN/roundups/data-office-mcp-token-benchmark.md) |
| Office, Knowledge, SaaS & Automation | 16 (10 / 6) | 537 | 271,422 | 140,662 | 387 / proxy | [EN](./benchmarks/en/roundups/data-office-mcp-token-benchmark.md) · [ZH-CN](./benchmarks/zh-CN/roundups/data-office-mcp-token-benchmark.md) |
| **Total (All 50 Servers)** | **50 (30 / 20)** | **2,453** | **1,070,315** | **522,162** | **387 / stack** | — |

## 6-Solution Architecture Comparison

| Solution | Primary Target Layer | License & Runtime | Verified Savings | Honest Tradeoffs | Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Anthropic Tool Search (defer_loading) | `layer1_schema` | Proprietary · Proprietary API | ~85% upfront token reduction | Vendor-locked to Anthropic API and Claude Code; does not carry over to Cursor, Codex CLI, or Antigravity; Still transmits full tool definitions in the API payload for server-side indexing; Does not compress or truncate Layer 2 tools/call response payloads | [https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) |
| Atlassian Labs mcp-compressor | `layer1_schema` | Apache-2.0 · Rust/Python/TS | 70%-97% upfront tool schema reduction | Relies on compiled Rust/PyO3/napi-rs native binaries; Focused solely on the MCP proxy layer; includes no offline non-MCP session billing autopsy or prompt-cache collapse forensics | [https://github.com/atlassian-labs/mcp-compressor](https://github.com/atlassian-labs/mcp-compressor) |
| mcpproxy-go | `layer1_schema` | MIT · Go | High upfront reduction via BM25 filtering (bypasses Cursor 40-tool & OpenAI 128-function caps) | Daemon lifecycle, embedded Web UI, and quarantine approval workflow add operational weight for single-user setups; Does not perform Layer 2 lossless structural JSON response compression | [https://github.com/smart-mcp-proxy/mcpproxy-go](https://github.com/smart-mcp-proxy/mcpproxy-go) |
| MetaMCP | `layer1_isolation` | MIT · TypeScript | Depends on manual workspace/namespace splitting granularity | Requires Docker / Node.js and a backing database stack; Does not perform automatic per-turn BM25 schema folding inside an active workspace; Upstream README notes maintenance delays (active work shifted to community forks) | [https://github.com/metatool-ai/metamcp](https://github.com/metatool-ai/metamcp) |
| Terse | `layer2_response` | MIT · Python | 59.1% fewer tokens on GitHub API payloads; 40%-80%+ on verbose JSON | Does not fold or compress upfront tools/list schemas (Layer 1 cold-start tax stays 100% intact); Introduces a one-time format primer overhead and relies on stacking with a Layer 1 folder for upfront savings | [https://github.com/inth3shadows/terse](https://github.com/inth3shadows/terse) |
| hardfence (mcp-diet + token-autopsy) | `layer1_plus_cap_and_audit` | MIT · Python | 99.6% reduction on 5-server workstation (99,331 -> 387 tok/turn) | stdio-only today (no Web GUI, no remote Streamable HTTP or OAuth proxy); Requires Python >=3.11; Truncates >16KB responses with pagination hints rather than Terse-style lossless structural serialization | [https://github.com/mikaozhao-dot/hardfence](https://github.com/mikaozhao-dot/hardfence) |

## Author Disclosure

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT license; PyPI [`hardfence v1.1.3`](https://pypi.org/project/hardfence/); Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every compared alternative—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with verified strengths, honest tradeoffs, and primary links. `hardfence`'s own limitations—`stdio`-only transport, Python `>=3.11` requirement, hard `16KB` response truncation rather than lossless structural JSON re-encoding, and no Web GUI or remote HTTP/OAuth proxy—are disclosed transparently. All local workstation numbers (`193` tools = `99,331` → `387` tok/turn, `-99.6%`; `comfy-mcp` `39` tools ≈ `19,341` tok/turn) can be reproduced offline via `uvx hardfence mcp-audit`.
