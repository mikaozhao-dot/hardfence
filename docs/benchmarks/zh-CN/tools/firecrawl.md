**语言：** [English](../../en/tools/firecrawl.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# Firecrawl MCP（`firecrawl-mcp`）Token 消耗实测：39 个工具 52,954 Token，以及 `outputSchema` 如何吞掉 43.2% 的冷启动预算

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文对所有同类方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 与 Terse——均如实列出其架构原理、优势与适用边界，对 `hardfence` 自家短板（目前仅支持 `stdio`、无 Web UI 与远程 HTTP/OAuth 代理、依赖 Python `>=3.11`、超长响应采用 `16KB` / `16,384` 字节硬截断而非无损 JSON 压缩）也同样如实披露。文内所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

> **数据来源边界——本机实测（`local_measured`）**：本文全部指标来自**本机实测**（本地 stdio 实测 `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`，采集鉴权状态下完整的 `39` 个工具；注：无 API Key 的匿名模式仅暴露更小的纯网页子集），并统一使用 `hardfence` 确定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算。

---

## 核心结论与实测快照

很多团队接入 `firecrawl-mcp` 时，本以为只是挂载了几个轻量网页抓包工具，结果第一轮账单直接暴涨。实测显示，Firecrawl 鉴权后的 **39 个工具**在 `stdio` `tools/list` 下固定吞掉 **`52,954` 个原始 Token/轮**——单工具平均体积高达 **`1,358` Token**，成为 2A 浏览器与网页抓取组中**单工具密度最高**的 Server，不仅高于 `CUA Driver MCP`（`1,002` tok/工具）、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`278` tok/工具）与 [Playwright MCP](../tools/playwright.md)（`242` tok/工具），总体积甚至反超了多达 `158` 个工具的 [GitHub MCP](../tools/github.md)（`48,589` Token，平均 `308` tok/工具）。

造成这种反常高密度膨胀的头号元凶不是入参，而是 **`outputSchema`**。Firecrawl 的 **`39/39` 个工具全部附带庞大输出结构定义，独占 `22,865` Token（占全服务原始体积的 `43.2%`）**，再加上 `8,569` Token 的长文案描述与 `1,300` Token 的 `annotations`。尽管 Firecrawl 在 4 个核心工具上标注了 `_meta: {"anthropic/alwaysLoad": true}` 试图配合延迟加载，但非 Anthropic 原生的 `stdio` 客户端（Cursor、Codex CLI、Antigravity）会直接忽略该标记，在 Turn 1 照单全收全部 `52,954` Token。接入 `hardfence mcp-diet` 折叠后，全套 39 个工具直接压缩至 **`387` tok/轮（`-99.3%`）**。

| 指标项 | 实测数值 | 工程说明 |
|---|---:|---|
| **数据来源边界** | `本机实测` | 本地 stdio 实测 `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`（`39` 个工具） |
| **注册工具数（`tools/list`）** | `39` | 打包 5 大产品线：抓取爬虫、Alexandria、监控任务、生物医学研究、垂类搜索 |
| **原始每轮 Schema 开销** | `52,954` tok/轮 | `22,865` tok `outputSchema`（`43.2%`）+ `8,569` tok 说明 + `1,300` tok `annotations` |
| **单工具平均体积** | `1,358` tok | 2A 浏览器与网页抓取组单工具平均 Token 最高 |
| **精简后 Schema 体积** | `16,174` tok | **`-69.5%`**（`minify_tool_schema()` 剔除 `outputSchema`、`annotations`、`_meta` 与冗余文案） |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | **`-99.3%`**（固定 `mcp_discover` + `mcp_invoke` 微内核） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `39/39` 全量 `outputSchema` + 5 套业务线单包耦合 |

---

## Schema 解剖、5 大工具集群与 `top_heavy_tools` 明细

核查带鉴权的 `firecrawl-mcp` `tools/list` 快照，可以清楚看到这 `52,954` Token 源于它将 **5 套独立业务能力** 塞进了同一个 MCP 服务里：

1. **核心抓取、爬取与交互（`11` 个工具）**：`firecrawl_scrape`、`firecrawl_map`、`firecrawl_search`、`firecrawl_crawl`、`firecrawl_check_crawl_status`、`firecrawl_agent`、`firecrawl_agent_status`、`firecrawl_interact`、`firecrawl_interact_stop`、`firecrawl_parse`、`firecrawl_credit_usage`。
2. **Alexandria 语义工具库与反馈（`5` 个工具）**：`alexandria_library_search`、`alexandria_library_read`、`firecrawl_save_skill`、`firecrawl_search_feedback`、`firecrawl_feedback`。
3. **监控与定时任务（`12` 个工具）**：`firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`、`firecrawl_job_{create,run,status,export}`。
4. **生物医学与学术检索（`5` 个工具）**：`firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`。
5. **垂直行业搜索与富化（`6` 个工具）**：`firecrawl_developer_search`、`firecrawl_gov_search`、`people_company_search`、`people_company_enrich`、`jobs_search`、`shopping_search`。

因为 `39/39` 个工具全部绑定了 `annotations`（`1,300` tok）与巨型 `outputSchema`（`22,865` tok），排名前五的重型工具大多是被“输出契约”拖垮的：

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 核心膨胀成因 |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3,562` | `535` | `-85.0%` | `14` 个入参；仅 **`outputSchema` 就占 `2,525` Token（占该工具 `70.9%`！）** |
| 2 | `firecrawl_search` | `3,114` | `1,367` | `-56.1%` | `15` 个入参含深层嵌套 `scrapeOptions`、`jsonOptions`、`screenshotOptions`、`sources` 联合数组、`categories` 枚举；`description` = `545` tok；`outputSchema` = `420` tok |
| 3 | `firecrawl_research_lookup_protein` | `2,987` | `164` | **`-94.5%`** | 入参明明只有 **`2` 个**（`protein`、`organism`），但 **`outputSchema` 高达 `2,246` Token** + `description` `450` Token |
| 4 | `shopping_search` | `2,918` | `513` | `-82.4%` | `13` 个入参；**`outputSchema` 独占 `1,980` Token（`67.9%`）** |
| 5 | `firecrawl_scrape` | `2,701` | `843` | `-68.8%` | `23` 个入参（`formats` 11 项枚举、`actions[]` 9 项动作枚举、`screenshotOptions`、`pdfOptions`、`location`、`profile`、`proxy`）；`outputSchema` = `1,350` tok |

看看第 3 名的 `firecrawl_research_lookup_protein`：哪怕你只是想让 AI 抓一篇普通技术文档，每轮也得硬背 `2,987` Token 的蛋白质查询工具定义（其中 `2,246` Token 是 `outputSchema`）；一旦 `minify_tool_schema()` 剥掉输出结构与长说明，它立刻从 `2,987` 暴跌 `94.5%` 到 `164` Token。

---

## 两层成本机制：为什么 `anthropic/alwaysLoad` 救不了标准 `stdio` 客户端？

### 第一层：`_meta["anthropic/alwaysLoad"]` 失效与多服务叠加雪崩
`firecrawl-mcp` 在 4 个主力工具（`firecrawl_scrape`、`firecrawl_search`、`alexandria_library_search`、`alexandria_library_read`）上写入了 `_meta: {"anthropic/alwaysLoad": true}`，意图配合 Anthropic 的延迟加载机制隐藏其余 35 个垂类/监控/学术工具。

但现实是：**标准 `stdio` MCP 客户端不识别 `_meta["anthropic/alwaysLoad"]`。** 在 Cursor、Codex CLI、Antigravity 或通用 SDK 宿主中，全部 `39` 个工具（`52,954` Token）会在 Turn 1 全部注入，几乎直接占满 Cursor 的 40 工具限额；一旦再与 [GitHub MCP](../tools/github.md)（`158` 工具 / `48,589` Token）或类似我们 5 服务常驻工作站基准（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合计 **`193` 工具 = `99,331` tok/轮 → 折叠后 `387` tok/轮，`-99.6%`**）并排挂载，冷启动开销立刻突破 10 万～15 万 Token。

### 第二层：`tools/call` 网页抓包膨胀与 `scrapeOptions` 放大效应
在运行时，Firecrawl 的 **Layer 2（`tools/call`）** 同样容易失控：
- **`firecrawl_scrape` 的多格式并选**：如果同时要求返回 `rawHtml`、`html`、`markdown` 和 `links`，HTML 导航栏、内联 SVG 与脚本标签会让输出暴涨 `3–10 倍`，并在后续每一轮对话中重复重播。
- **`firecrawl_search` 误开 `scrapeOptions`**：Firecrawl 在 Schema 说明里明确提醒，一旦在搜索时打开 `scrapeOptions`，系统会抓取并计费**每一条搜索结果的完整正文**，一次搜索瞬间把 5–10 篇整页文章灌入上下文。
- **无上限 `firecrawl_crawl`**：不设 `limit` 与 `maxDiscoveryDepth` 时，整站抓取会把几十个文档页面同时塞进会话历史。

**服务端预算机制 vs. 客户端兜底护栏**：`firecrawl_scrape` 的 `outputSchema` 显示其服务端内置了 `inlineTokenBudget` 保留机制（超限后切换为 `delivery: "retained"` + `workspaceId`）。但在实际调用中，10KB–50KB 的常规网页 Markdown 依然会直接回传上下文。实战务必坚持 `onlyMainContent: true`、`formats: ["markdown"]`、搜索初筛禁用 `scrapeOptions`，并由折叠代理的 `16KB` 截断护栏（或叠加 `Terse`）防止异常网页撑爆会话。

---

## 6 套 MCP 省 Token 方案公平对比

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 `firecrawl-mcp` 的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 服务端正则 / BM25（`tool_search_tool_bm25_20251119`） | 初始约省 **~85%** | 在 Claude 体系内可呼应 `anthropic/alwaysLoad`，但跨不出 Cursor / Codex CLI / Antigravity；不压缩 Layer 2 网页抓包 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多档压缩 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖编译态原生扩展；`--shrinkfit` 可兜底超长抓包，但缺少离线 `token-autopsy` 历史账单尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | 守护进程 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削减（突破 40/128 工具上限） | 混用第三方网页抓取插件时 TPA 隔离很稳，但守护进程对轻量脚本偏重；无 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离，支持单工具开关与描述覆盖 | 取决于人工工作区拆分粒度 | 可用后台开关手动关掉科研/招聘/监控等非必要工具，但需 Docker/DB 且工作区内不做按轮折叠；上游维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一层折叠（`52,954` tok 冷启动原封不动）；对 `jobs_search` 等 JSON 列表很强，对纯散文 Markdown 压缩有限 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截断 + `token-autopsy` | Firecrawl 降 **99.3%**（`52,954 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截断会裁掉超长网页正文尾部，需配合分页或精确抓取 |

---

## 60 秒本地自测与场景选型建议

用一分钟确认你的账单究竟是被 `52,954` Token 的 Schema 拖垮，还是被全页爬取后的对话重播烧穿：

```bash
# 1. 离线核算本地 stdio 配置的 Turn-1 Schema 体积（hardfence 全程 0 联网）
uvx hardfence mcp-audit

# 2. 拆解过去 7 天的会话账单（区分 Schema 税 vs. 网页正文重播）
uvx hardfence autopsy --days 7

# 3. 把 Firecrawl 39 个工具折叠至 387 tok/轮（随时可还原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 选型建议
1. **在 Cursor、Codex CLI、Antigravity 或多服务栈中使用 Firecrawl**：立即用 **`hardfence mcp-diet`**（`52,954 → 387` tok/轮，**`-99.3%`**）或 **`mcp-compressor`** 折叠，先将 `22,865` Token 的 `outputSchema` 从首轮上下文移出，同时为 `playwright`（25 工具 = 6,049 Token）、`chrome-devtools`（33 工具 = 9,165 Token）或 `github`（158 工具 = 48,589 Token）腾出工具配额。
2. **高频调用结构化垂类搜索（`jobs_search`、`shopping_search`、`people_company_search`）**：在第一层折叠代理下层叠加 **Terse**，把重复 JSON 字段无损压缩 `40%–80%+`，避免被 `16KB` 硬截断丢弃尾部记录。
3. **需要登录态、交互点击或实时 DOM 调试的动态 SPA**：改用 [Playwright MCP](../tools/playwright.md)（`25` 工具 / `6,049` Token）或 [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` 工具 / `9,165` Token），比云端爬虫更省且可控。
4. **纯 Claude Code 团队**：开启原生 **Anthropic Tool Search（`defer_loading: true`）**，可直接联动 Firecrawl 的 `anthropic/alwaysLoad` 元数据。

---

## 常见问答（FAQ）

### 1. 为什么 `firecrawl-mcp` 只有 39 个工具，单工具平均却高达 1,358 Token（总计 52,954 Token），甚至比 `cua-driver` 更密？
因为 Firecrawl 把抓取、Alexandria 工具库、监控任务、生物医学研究和行业垂直搜索 5 条业务线全塞进同一个 Server，而且为 **`39/39` 个工具全部生成了详尽的 `outputSchema`（`22,865` Token，占比 `43.2%`）**，外加 `8,569` Token 的长文案。相比之下，`CUA Driver MCP` 只在 `34/63` 个工具上带了 `outputSchema`（均值 `1,002` tok），[GitHub MCP](../tools/github.md) 虽然有 `158` 个工具但均值仅 `308` tok。

### 2. 为什么 `firecrawl_research_lookup_protein` 明明只有 2 个入参（`protein` 和 `organism`），却占用 2,987 Token？
它的输入结构非常短，但 **`outputSchema` 单项就占了 `2,246` Token**，`description` 占了 `450` Token。用 `minify_tool_schema()` 剥离输出定义与冗长说明后，它立刻暴跌 **`94.5%`** 至 `164` Token；接入 `mcp-diet` 则能彻底从 Turn 1 移除（全服务合计仅 `387` tok/轮）。

### 3. Firecrawl 自带的 `anthropic/alwaysLoad` 元数据能不能帮 Cursor、Codex CLI 或 Antigravity 用户省掉这 52,954 Token？
不能。`_meta: {"anthropic/alwaysLoad": true}`（挂在 `firecrawl_scrape`、`firecrawl_search`、`alexandria_library_search`、`alexandria_library_read` 4 个工具上）只对 Anthropic 原生延迟加载体系生效。其他标准 `stdio` 客户端会直接忽略 `_meta`，在 Turn 1 把全部 `39` 个工具（`52,954` Token）全量灌入上下文。

### 4. 如何通过 `onlyMainContent`、禁用 `scrapeOptions` 与 `hardfence mcp-diet` 的 16KB 护栏管住 Layer 2 网页抓取膨胀？
调用 `firecrawl_scrape` 时开启 `onlyMainContent: true` 并锁定 `formats: ["markdown"]`，可以把冗余 HTML 导航与脚本过滤在上下文之外；执行 `firecrawl_search` 初筛时关闭 `scrapeOptions`，防止每条搜索结果都顺带抓取整页正文；同时利用 `hardfence mcp-diet` 的 `16KB` 硬截断护栏，在 `firecrawl_crawl` 失控时及时刹车并提示分页。

---

## 相关实测与延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token 消耗实测](../tools/playwright.md)（`25` 工具 = `6,049` tok/轮）
- [Chrome DevTools MCP Token 消耗实测](../tools/chrome-devtools.md)（`33` 工具 = `9,165` tok/轮）
- [GitHub MCP Token 消耗实测](../tools/github.md)（`158` 工具 = `48,589` tok/轮）
