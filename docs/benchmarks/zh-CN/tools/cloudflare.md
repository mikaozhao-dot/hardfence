[English](../../en/tools/cloudflare.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗评测：172 个工具、结构化枚举膨胀与 Code Mode 演进

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 开源协议；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。下文对所有同类方案均如实列出优势与适用边界，也坦诚写明 `hardfence` 的真实短板：目前仅支持本地 `stdio`（无 Web GUI、无远程 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `>=3.11`，且对超长返回体执行 `16KB`（`16,384` 字节）硬截断而非无损 JSON 压缩。所有指标均可通过 `uvx hardfence mcp-audit` 在本地离线复核。

> **数据来源边界——公开仓库实查估算（`public_repo_extracted`）**：鉴于 Cloudflare 各域 MCP Worker 依赖账号令牌与远程 OAuth 鉴权，本文全部数据均提取自上游公开仓库 [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare)（commit `a21972e219289337731a066befb5c66886b9ce7b`，路径 `apps/*/src/tools/*.tools.ts`、`apps/demo-day/src/demo-day.app.ts` 与 `packages/mcp-common/src/shared-tools/*.tools.ts`），并严格使用 `hardfence` 确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 测算，非带凭证本机实时探针输出。

---

## 核心结论与评测快照

将 [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) 旗下各个业务域 Worker 汇总统计，全套服务共计注册了 **`172` 个独立工具**，涵盖 Workers、KV、R2、D1、DNS/Zones、Hyperdrive、Containers、Browser Rendering、Radar、DEX、AI Gateway、AutoRAG、Audit Logs、Logpush、GraphQL 与 URL Scanner。

这 **`172` 个工具每轮冷启动固定吞掉 `55,112` 个原始 Token**（单工具平均 `320` Token），不仅直接**击穿 Cursor 的 40 工具上限（4.3 倍）与 OpenAI/VS Code 的 128 上限（1.34 倍）**，更揭示了一个反直觉的现象：Cloudflare 的膨胀**并不是靠长篇大论写出来的**。例如 `get_http_data` 的描述字段总共只有 **29 个字符**，却因为深层嵌套数组、全目录 **`584` 个枚举值**（单个枚举最长 `47` 项）以及重复 Schema 元数据，单工具体积照样高达 **`1,496` 原始 Token**。

| 指标项 | 实查数值 | 说明 |
|---|---:|---|
| **数据来源边界** | `公开仓库实查估算` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **注册工具数（`tools/list`）** | `172` | 汇总全仓库域 Worker 与共享工具模块 |
| **原始每轮 Schema 开销** | `55,112` tok/轮 | 远超 Cursor 40 与 OpenAI / VS Code 128 工具上限 |
| **单工具平均体积** | `320` tok | 深层嵌套数组、584 个枚举项与重复顶层描述推高体积 |
| **精简后 Schema 体积** | `30,560` tok | 仅降 `-44.5%`，仍保留 172 个工具与超 3 万 Token 开销 |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | `mcp_discover` + `mcp_invoke` 固定微内核（**`-99.3%`**） |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 即便只有 29 字符描述照样吃掉近 1,500 Token |

以真实工作站基准做横向参照：我们本机 5 个常驻服务（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`）合计 **`193` 个工具 = `99,331` tok/轮**（经 `hardfence mcp-diet` 折叠后降为 **`387` tok/轮，`-99.6%`**）。仅这一套完整 Cloudflare MCP 目录就超过了整台 5 服务工作站的一半体量——也正因如此，Cloudflare 后来推出了全新的 [`cloudflare/mcp`](https://github.com/cloudflare/mcp) 仓库，主动把上百个端点收敛成 **2 工具的 Code Mode 门面**。

---

## 架构特征、Code Mode 演进与 `top_heavy_tools` 明细

`cloudflare/mcp-server-cloudflare` 中开销最大的前 5 个工具如下，精准呈现了“极短描述 + 重型参数树”的典型特征：

| 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 描述字符数 | 核心膨胀成因 |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1,997` | `745` | `-62.7%` | `1,597` 字符 | 内嵌 ClickHouse 风格 JSON 查询示例 + 深层 `query` 对象 |
| `get_bots_data` | `1,506` | `694` | `-53.9%` | `148` 字符 | 13 个嵌套过滤数组（`bot*`、`asn`、`dimension`）+ 长枚举 |
| `get_http_data` | `1,496` | `558` | `-62.7%` | **`29` 字符** | 9 组嵌套数组与枚举属性驱动的纯结构化膨胀 |
| `get_netflows_data` | `1,477` | `503` | `-65.9%` | `151` 字符 | 11 个 Radar 嵌套参数（`product`、`normalization`、`dimension` 等） |
| `observability_keys` | `1,385` | `486` | `-64.9%` | `344` 字符 | 深层 `keysQuery` 参数树 + 键值过滤枚举 |

直接拆解 TypeScript / Zod 提取出的 Schema 快照，可以定位四个硬核膨胀源：

1. **没有废话照样膨胀的纯结构化开销**：`get_http_data` 只有 29 个字符描述，但 `dateRange`、`dateStart`、`dateEnd`、`asn`、`continent`、`location`、`geoId`、`dimension`、`normalization` 这 9 个复合数组/枚举属性依然把它推到了 `1,496` 原始 Token（精简后仍达 `558`）。全目录累计包含 **`584` 个枚举条目**（最长单个枚举含 **`47`** 项），而 Radar 系列 17–34 个接口又在反复复制相同的位置参数说明。
2. **46 个工具在顶层 `inputSchema.description` 重复粘贴属性文案**：在 **46 / 172 个工具**（例如 `auditlogs_by_account_id`、`search`、`ai_search`）中，Zod 转换产物把最后一个字段的说明（如 `"Pagination cursor for fetching the next set of results."` 或 `"Query to search for. Can be a URL, a title, or a snippet."`）一字不差地复制到了 `inputSchema` 根节点上，导致同一句话在一个工具里交两遍钱。
3. **工具数墙与精简手段的天花板**：对 Cloudflare 执行 `minify_tool_schema()` 虽能把 `55,112` 压至 `30,560` Token（`-44.5%`），但每轮依然要交超 3 万 Token，且 **`172` 个工具数量纹丝不动**——Cursor（40 上限）和 OpenAI/VS Code（128 上限）照样拒载或截断。
4. **新版 `cloudflare/mcp` 的 2 工具 Code Mode 共识**：Cloudflare 随后推出的新一代 `cloudflare/mcp` 放弃了一接口一工具的旧范式，改用极简的 2 工具 Code Mode 门面——这与代理层将 172 个工具折叠为 `mcp_discover` + `mcp_invoke`（`387` tok/轮）在第一性原理上完全一致。

---

## 两层成本机制：Radar 枚举矩阵与 HAR / HTML 返回体

### 第一层：跨服务叠加与 5 分钟缓存失效放大
在边缘计算与全栈运维中，Cloudflare 常与 [AWS MCP](../tools/aws.md)、[Azure MCP](../tools/azure.md) 或 [Docker MCP](../tools/docker.md) 联用。哪怕只启用 Workers + Browser Rendering + Radar + Audit Logs 几个子应用，工具数也会迅速跨过 40 个、体积直奔 1.5 万–3 万 Token。只要部署 Workers、等待 DNS 生效或执行浏览器爬取超过 5 分钟，Prompt Caching 就会失效，迫使下一轮重新按数万 Token 全额计费。

### 第二层：`tools/call` 返回体雪崩（`get_url_scan_har`、`auditlogs_by_account_id`、`query_worker_observability`）
一旦调用浏览器渲染或日志接口，第二层成本的破坏力远大于第一层：
- **Browser Rendering 与 URL Scanner**：`get_url_html_content`、`get_url_markdown`、`get_url_snapshot` 与 `get_url_scan_har` 单次调用即可吐出整棵网页 DOM 树、大段 HTML 或完整 HAR 网络请求瀑布流 JSON，动辄数十至数百 KB。
- **审计日志与 Worker 日志**：`auditlogs_by_account_id` 单次 `limit` 最高允许拉取 **`1000` 条记录**；加上 `query_worker_observability`、`workers_get_worker_code`、`workers_builds_get_build_logs` 与 `get_post`，单次返回就会污染整段会话历史并在后续每一轮被反复重播。

---

## 6 套 MCP 省 Token 方案公平对比表

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 Cloudflare 团队的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初始约省 **~85%** | 仅限 Claude 生态；无法绕开 Cursor 40 / OpenAI 128 上限；不压缩 Layer 2 返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；可调压缩档位 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖原生编译二进制；缺乏离线非 MCP 会话账单尸检与缓存崩溃排查 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | BM25 检索（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例 BM25 削减（轻松绕开 40/128 上限） | 常驻守护进程与隔离审批较重；无 Layer 2 无损 JSON 结构化压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker Compose + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离服务组，支持单工具开关与覆盖 | 取决于人工拆分 Worker 粒度 | 需运行 Docker 与数据库；**同一 Cloudflare 工作区内部不做单轮 BM25 折叠**；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：工具返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一层折叠（172 个工具与 55,112 Token 原样保留）；须与第一层折叠代理叠加 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截断 + `token-autopsy` | Cloudflare 降 **`99.3%`**（`55,112 → 387`）；5 项工作站降 **`99.6%`**（`99,331 → 387`） | **仅支持 `stdio`**（无法直连远程 Streamable HTTP / OAuth Worker）；要求 Python `>=3.11`；`16KB` 硬截断 |

### 关键传输协议提醒：远程 OAuth Worker vs. 本地 `stdio`
许多 Cloudflare MCP 应用直接以**带 OAuth 的远程 Streamable HTTP / SSE Worker** 形式运行。这一传输差异直接决定了你的工具选型：
- **`hardfence` 的明确边界**：因为 `hardfence mcp-diet` 目前**仅支持本地 `stdio`**（依赖 `.mcp.json` 中的 `"command"` 子进程），它能够无缝折叠本地 `stdio` 服务或通过 `mcp-remote` 桥接的本地进程，但**无法直接代理远程 Streamable HTTP 端点或接管 OAuth 登录流**。
- **什么时候 `mcp-compressor` 与 `mcpproxy-go` 更合适**：如果你直接连接 Cloudflare 托管的远程 Streamable HTTP / SSE 端点与 OAuth 鉴权，`mcp-compressor`（支持 Streamable HTTP、SSE 与 OAuth，且提供 `--shrinkfit` 压缩 >20k 字符返回）或 `mcpproxy-go`（支持 HTTP/SSE 聚合与 TPA 防投毒隔离）明显比纯 `stdio` 的 `hardfence` 更适配。
- **什么时候选 `hardfence` + `Terse`**：对于本地通过 `stdio` 运行 Cloudflare、Docker、AWS 多服务栈的工程师，`hardfence mcp-diet` 能把 `55,112` Token 压至 `387` tok/轮（`-99.3%`）并配 `token-autopsy` 复盘账单；需要无损保留 `query_worker_observability` 或 `auditlogs` 大 JSON 时，再在底层叠加 **Terse**。

---

## 60 秒本地自测与场景选型矩阵

```bash
# 1. 扫描本地配置中全部 stdio MCP Server 的冷启动 Token 分布（0 联网）
uvx hardfence mcp-audit

# 2. 排查近 7 天真实会话究竟烧在冷启动缓存失效还是大返回体上
uvx hardfence autopsy --days 7

# 3. 将本地 stdio 大型目录折叠至固定 387 tok/轮（随时可一键还原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Cloudflare 团队选型清单
1. **已迁移至新版 `cloudflare/mcp` 2 工具 Code Mode**：冷启动已经极轻，重点把控 `tools/call` 返回体与查询分页即可。
2. **直连远程 Streamable HTTP / OAuth 版 `cloudflare/mcp-server-cloudflare`**：优先选用 **`Atlassian mcp-compressor`**（HTTP + OAuth + `--shrinkfit`）或 **`mcpproxy-go`**（HTTP/SSE + TPA 安全隔离 + 突破 40/128 工具上限）。
3. **本地 `stdio` 多云栈（Cloudflare + Docker + AWS），在 Cursor / Claude / Codex 间混用**：使用 **`hardfence mcp-diet`**（`55,112 → 387` tok/轮，`-99.3%`）并配合 `token-autopsy` 做会话复盘。
4. **高频查询 `query_worker_observability` 或 `auditlogs_by_account_id` 大列表**：在第一层折叠代理下叠加 **Terse**，无损压小重复结构化 JSON 40%–80%+。
5. **纯 Claude Code 用户**：开启 **Anthropic Tool Search（`defer_loading: true`）**，零额外进程。

---

## 常见问答（FAQ）

### 1. 为什么 `get_http_data` 描述只有 29 个字符，却依然消耗 1,496 Token？
因为 `cloudflare/mcp-server-cloudflare` 的体积大户不是文案，而是**嵌套 Schema 结构**。`get_http_data` 包含 `dateRange`、`dateStart`、`dateEnd`、`asn`、`continent`、`location`、`geoId`、`dimension`、`normalization` 共 9 组嵌套数组与枚举参数（全目录共 `584` 个枚举值，单枚举最长 `47` 项），原始体积高达 `1,496` Token（精简后仍为 `558`）。

### 2. 为什么精简 Schema（`minify_tool_schema`）在 Cloudflare 上只省了 44.5%（`55,112 → 30,560`）？
精简能剥掉 `query_worker_observability` 的 `1,597` 字符说明以及 46 个工具顶层重复粘贴的 `inputSchema.description`，但无法删掉嵌套数组字段、584 个枚举条目以及全部 **172 个工具槽位**——每轮仍要白交 3 万多 Token，且照样撞上 Cursor 40 与 OpenAI/VS Code 128 工具上限。

### 3. `hardfence` 能直接代理 Cloudflare 的远程 OAuth HTTP Worker 吗？
不能直接代理纯远程 HTTP/OAuth 端点。`hardfence mcp-diet` 目前**仅支持本地 `stdio` 传输**。如果未通过 `mcp-remote` 等本地 `stdio` 桥接运行、而是直接配置远程 Streamable HTTP / SSE 与 OAuth，建议选用支持 HTTP 与 OAuth 的 **`mcp-compressor`** 或 **`mcpproxy-go`**。

### 4. Cloudflare MCP 哪些工具最容易触发 Layer 2 上下文爆炸？
`get_url_scan_har`、`get_url_html_content`、`get_url_markdown`、`get_url_snapshot`、`auditlogs_by_account_id`（`limit` 最高 `1000`）、`query_worker_observability`、`workers_get_worker_code` 与 `workers_builds_get_build_logs`。建议优先拉取 Markdown 而非整份 HTML/HAR、严格收紧 `limit`，并结合 `--shrinkfit`、`Terse` 或 `16KB` 截断护栏。

---

## 相关评测延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [浏览器、开发与云基础设施 MCP Token 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP（`awslabs/mcp`）Token 消耗评测](../tools/aws.md)
- [Azure MCP（`Azure/azure-mcp`）Token 消耗评测](../tools/azure.md)
- [Docker MCP（`ckreiling/mcp-server-docker`）Token 消耗评测](../tools/docker.md)
