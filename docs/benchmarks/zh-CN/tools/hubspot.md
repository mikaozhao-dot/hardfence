# HubSpot MCP（`@hubspot/mcp-server`）Token 消耗评测：11,753 tok/轮与无分页读接口爆仓风险

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 专题横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

挂载官方 `@hubspot/mcp-server` 后，Claude Code、Cursor、Codex CLI 与 Antigravity 代理可以直接检索客户记录、批量创建关联对象、配置自定义 CRM 属性、写入沟通记录并查看自动化工作流。

我们在本地工作站实测 `tools/list` 显示，该服务器包含 **21 个工具**，每轮固定消耗 **11,753 tok/轮**（单工具平均 **560 tok**）。这不仅来自其独特的 Emoji 分段提示词工程描述、最深 **13 层** 的批量关联对象树与重复枚举，更棘手的是第二层风险——**12 个只读查询工具中有 8 个根本没有提供 `limit` 或 `page` 分页参数**。

---

## 数据来源与核心指标边界

| 评估维度 | 数值 / 结论 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | 本地工作站 `stdio` 探针直接抓取 `tools/list`（`mcp_probe.probe_server`） |
| **实测目标与命令** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **注册工具数量** | **21 个** | 覆盖对象检索、批量读写、关联关系、字段属性、沟通记录与工作流 |
| **原始 Schema 开销（第 1 轮）** | **11,753 tok/轮** | 按 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 确定性计算 |
| **单工具平均体积** | **560 tok/工具** | 由 `inputSchema`（`58.0%`）与分段式描述共同推高 |
| **深度精简后 Schema 体积** | **5,037 tok/轮** | 裁去模板化提示词与 `annotations` 后下降 **57.1%** |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮** | 降幅 **96.7%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀诊断标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | `inputSchema` 占 `6,816` tok；最大深度 `13`；`144` 属性；`10` 枚举（`57` 值） |

---

## 第一层账单拆解：Emoji 分段提示词与 13 层批量关联树

分析实测抓取的 21 个工具 Schema（全部 21 个工具均附带 `annotations` 元数据，并包含 18 个 `default` 默认值），第一层膨胀来自三处明显堆叠：

1. **描述中的结构化 Emoji 提示词块（3,576 tok）**：几乎每个工具的顶层 `description` 都塞入了多段式结构说明（涵盖目标用途、前置条件与数据修改安全警示），导致 `hubspot-search-objects` 描述长达 **1,439 字符**、`hubspot-create-property` 达 **1,073 字符**、`hubspot-create-engagement` 达 **1,043 字符**。
2. **13 层批量嵌套与 10 层搜索条件树（`inputSchema` 占 6,816 tok，占比 58.0%）**：`hubspot-batch-create-objects` 沿着批量关联数组一路嵌套到 **JSON 第 13 层**（`inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`）；而 `hubspot-search-objects`（**1,252 tok**）的过滤条件树深达 **10 层**，并携带包含 **13 项操作符枚举**（`EQ`、`NEQ`、`LT`、`LTE`、`GT`、`GTE`、`BETWEEN`、`IN` 等）。
3. **跨工具重复的属性类型枚举**：`hubspot-create-property`（**1,180 tok**）与 `hubspot-update-property`（**918 tok**）各自重复定义了一模一样的 6 项 `type` 与 10 项 `fieldType` 枚举。

### `@hubspot/mcp-server` 最重 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1,252** | 503 | 1,439 字符分段说明 + 10 层 `filterGroups` 搜索树（13 项操作符枚举） |
| 2 | `hubspot-create-property` | **1,180** | 624 | 1,073 字符说明 + 6 项 `type` 与 10 项 `fieldType` 属性枚举 |
| 3 | `hubspot-update-property` | **918** | 544 | 重复携带同一套 `type` 与 `fieldType` DDL 枚举 |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | 嵌套批量关联结构与警示长文本 |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | **13 层嵌套** `inputs -> associations -> types -> associationCategory` 结构树 |

即使经过 Schema 精简压掉 `57.1%`，残留的 `5,037` tok 在多服务并开时仍然很重；通过 `hardfence mcp-diet` 折叠后，全库 21 个工具直接降至 **387 tok/轮（`-96.7%`）**。

---

## 第二层隐患：12 个读接口中有 8 个无分页（单次属性字典超 50KB）

HubSpot MCP 在 **第二层（`tools/call` 返回体）** 隐藏着一个非常危险的 Schema 设计缺口——**12 个只读查询工具中，有 8 个根本没有定义 `limit` 或 `page` 参数**：

1. **无分页门户字典与工作流全量倾泻（`hubspot-list-properties`、`hubspot-get-schemas`、`hubspot-list-associations`、`hubspot-get-workflow`）**：在客户字段丰富的成熟 CRM 门户里，调一次 `hubspot-list-properties` 就会一次性吐出全部自定义属性定义与下拉选项数组（**轻松超过 50KB**）；调 `hubspot-get-workflow` 则会把整棵自动化分支动作树灌进对话。
2. **未传 `properties` 投影的对象查询（`hubspot-search-objects`、`hubspot-list-objects`、`hubspot-batch-read-objects`）**：一旦漏传精简后的 `properties` 字段白名单，每条记录都会夹带大量时间戳、`archived` 标记与关联数组，并在后续每轮重播放大。

### HubSpot MCP 实操控流建议

- **用单属性查询替代全量列表**：已知属性名时优先调 `hubspot-get-property`，尽量避开 `hubspot-list-properties`。
- **搜索务必带投影与分页**：调用 `hubspot-search-objects` 和 `hubspot-list-objects` 时，固定传入 3–5 个必需 `properties` 字段、较小的 `limit`（如 `10`–`25`）及 `after` 游标。
- **启用 `16KB` 返回上限兜底**：通过代理层的 `16KB` 截断护栏防止无分页读接口意外把 50KB+ JSON 塞入上下文。

---

## 6 款主流 MCP 省 Token 方案全景对比

在重度工作站多服务基准下（5 项常驻共 **193 个工具 = 99,331 tok/轮**，折叠后降至 **387 tok/轮**，降幅 **99.6%**），或者将 HubSpot 与研发/营销服务并排部署时，6 款真实方案各有定位：

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外本地代理** | 仅限 Anthropic API 与 Claude Code | 绑定 Claude 生态，无法拦截 50KB+ 无分页属性返回 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心压缩代理 + 可选 `--shrinkfit` | 第一层 + 可选超长回收 | 省 **70%–97%** Schema | Rust 核心 / Python / TS 包 | 通用（支持 `stdio` / HTTP / OAuth） | 含编译态依赖，无离线会话账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + TPA 防投毒 | 第一层：Schema + 安全 | 按需暴露，大幅压低初始集 | Go 编译二进制守护进程 + Web UI | 通用 | 常驻进程偏重，不压缩 CRM 列表重复键 |
| **MetaMCP** | Docker / Node.js 网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于人工拆分粒度 | Docker + Node.js + 数据库 + Web GUI | 通用（集中分发） | 工作区内部不做自动逐轮折叠 |
| **Terse** | `__terse_dict__` / `__terse_table__` 无损压缩 | **第二层：返回体** | 大 JSON 省 **40%–80%+**（GitHub 实测 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 客户端） | **不压缩初始 Schema**，单独使用仍背负 11,753 tok 税 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长保护 + 审计 | HubSpot 11,753 → **387** tok/轮（**-96.7%**） | 纯 Python 3.11+ 标准库（0 外部依赖） | 通用（标准 `stdio` 客户端） | 仅支持 `stdio`（无 Web UI / 远程 HTTP），`>16KB` 走硬截断而非无损重编码 |

### 各方案适用边界与 `hardfence` 诚实短板

1. **Anthropic Tool Search（`defer_loading`）**：纯 Claude Code 环境下可把属性 DDL 与工作流工具设为延迟加载，零额外代理省约 85%；但无法跨到 Cursor，且不限制无分页返回体积。
2. **Atlassian Labs `mcp-compressor`**：支持跨客户端并可清理 Emoji 描述模板，同时其 `--shrinkfit`（>20,000 字符）能对超长 `hubspot-list-properties` 做可恢复截断；代价是包含编译态外部依赖且无离线账单尸检。
3. **`mcpproxy-go`**：适合多部门共用并接入社区插件的团队，兼具 BM25 检索与 **Tool Poisoning Attack（TPA）隔离**；缺点是个人场景下维护 Go 守护进程偏重。
4. **MetaMCP**：适合在 Web UI 里把「增长与 HubSpot CRM 工作区」与「研发代码区」完全分离；但激活 CRM 区后 11,753 tok 仍全量载入。
5. **Terse**：对 `hubspot-search-objects` 返回的同构客户记录数组或属性字典极为有效，通过 `__terse_table__` 无损消去重复 JSON 键；但必须叠加在第一层折叠代理之后。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依赖纯 Python 3.11+ 标准库运行，将 HubSpot 21 个工具从 **11,753 → 387 tok/轮（-96.7%）**，用 `16KB`（`16,384` B）硬上限兜底拦截 `>50KB` 的 `hubspot-list-properties` 与 `hubspot-get-workflow` 倾泻，并通过 `token-autopsy` 复盘缓存雪崩。**诚实短板**：目前**仅支持本地 `stdio`**（无 Web UI 面板，不支持远程 Streamable HTTP 或 OAuth 代理）、要求 **Python 3.11+**，且超 `16KB` 直接截断提示分页，不做 Terse 式无损重编码。

---

## 60 秒本地自测与 HubSpot 调优清单

```bash
# 第 1 步：离线查看 HubSpot 与共存 MCP 的首轮 Schema 占比（0 联网）
uvx hardfence mcp-audit

# 第 2 步：分析近 7 天账单，排查属性字典倾泻与前缀缓存击穿
uvx hardfence autopsy --days 7
```

- **先把 11,753 tok 的初始税压到 387 tok**：通过 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**）折叠，把 13 层批量关联树与属性 DDL 移出每轮系统前缀。
- **管住无分页读接口**：用 `hubspot-get-property` 取代 `hubspot-list-properties`、查询固定传 `properties` 投影与 `limit`，需要频繁拉取大批量记录时再叠加 **Terse**。

---

## 常见问题 FAQ

### Q1：为什么 HubSpot MCP 只有 21 个工具却消耗 11,753 Token？
主要由两项因素叠加：工具描述里普遍嵌有多段式 Emoji 操作指南与警示块（占 `3,576` tok），且 `inputSchema`（`6,816` tok，占 58.0%）包含 13 层嵌套批量关联对象、10 层搜索过滤树以及在建表/改表工具间重复出现的属性类型枚举。

### Q2：为什么说 HubSpot 的只读工具在第二层特别容易爆仓？
实查 Schema 可见，**12 个读工具里有 8 个完全没有 `limit` 或 `page` 参数**（如 `hubspot-list-properties`、`hubspot-get-schemas`、`hubspot-list-associations`、`hubspot-get-workflow`）。在字段繁多的正式门户上，调用一次 `hubspot-list-properties` 就能回吐超过 50KB JSON。

### Q3：`hubspot-search-objects` 支持哪些控量参数？
`hubspot-search-objects` 支持 `filterGroups`、`properties`、`limit` 与 `after` 游标。务必只传业务所需的少数 `properties` 字段名并限制 `limit`，避免拉回整套关联与元数据字段。

### Q4：HubSpot 场景下该选 `Terse` 还是 `hardfence mcp-diet`？
建议优先用 `mcp-diet`（或 `mcp-compressor` / `defer_loading`）把第 1 轮固定税降 **96.7%**（`11,753 → 387` tok）并用 `16KB` 截断挡住无分页字典爆炸；如果日常还要高频读取 `16KB`–`50KB` 级别的重复 CRM 记录列表，再在下游串联 `Terse` 做无损压缩。

---

## 相关评测与延伸阅读

- [MCP Token 评测总索引](../index.md)
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 专题横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类 CRM 与协作工具评测：[Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
