# Salesforce MCP（`@tsmztech/mcp-server-salesforce`）Token 消耗评测：7,351 tok/轮与企业级 SObject 爆仓拆解

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 专题横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

通过 `@tsmztech/mcp-server-salesforce` 将 AI 代理接入 Salesforce 后，研发与 RevOps 团队可以直接在 Claude Code、Cursor、Codex CLI 或 Antigravity 里查询标准/自定义对象、执行 SOQL/SOSL 检索、增改字段权限、部署 Apex 触发器并拉取调试日志。

在本机工作站实测中，这个包含 **15 个工具** 的服务器每轮固定消耗 **7,351 tok/轮**（单工具平均 **490 tok**），在第一层处于中等体量。但一旦连接真实企业级 Salesforce Org，它在 **第二层（`tools/call` 返回体）** 极易触发毁灭性爆仓——包含 300–800+ 自定义字段的 `describe` 全量字典、没有 `limit` 的 SOSL 全局搜索，以及数 MB 级的 Apex 调试日志。

---

## 数据来源与核心指标边界

| 评估维度 | 数值 / 结论 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | 本地工作站 `stdio` 探针直接抓取 `tools/list`（`mcp_probe.probe_server`） |
| **实测目标与命令** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **注册工具数量** | **15 个** | 覆盖对象检索、SOQL/SOSL、DML、字段/权限 DDL、Apex 与调试日志 |
| **原始 Schema 开销（第 1 轮）** | **7,351 tok/轮** | 按 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 确定性计算 |
| **单工具平均体积** | **490 tok/工具** | 顶层描述文本（`48.9%`）与 `inputSchema` 几乎各占一半 |
| **深度精简后 Schema 体积** | **3,685 tok/轮** | 裁去内联 JSON 示例与教学文案后下降 **49.9%** |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮** | 降幅 **94.7%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀诊断标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 顶层描述 `3,593` tok；含 `15` 组枚举（`72` 值）；最大深度 `7` |

---

## 第一层账单拆解：内联 SOQL/SOSL 教程与 17 项字段类型枚举

分析本机抓取的 15 个工具（合计 91 个参数属性，其中 7 个工具带有 `annotations` 元数据）可以看到两股主要膨胀来源：

1. **把 JSON 示例与 SOQL/SOSL 教程直接塞进描述（3,593 tok，占比 48.9%）**：5 个核心工具在顶层 `description` 里内嵌了上千字符语法说明与 JSON 示例，包括 `salesforce_aggregate_query`（1,989 字符）、`salesforce_manage_debug_logs`（1,471 字符含 JSON 示例）、`salesforce_execute_anonymous`（1,263 字符）、`salesforce_query_records`（1,121 字符）和 `salesforce_search_all`（1,076 字符含 SOSL 示例）。
2. **后台 DDL 枚举与 7 层 SOSL 结构（`inputSchema` 占 3,199 tok）**：`salesforce_manage_field`（**799 原始 / 673 精简 tok**）包含 20 个参数和一组 **17 项 Salesforce 字段 `type` 枚举**（覆盖复选框、货币、日期、下拉列表、关联、主从关系等）外加 `deleteConstraint` 枚举，因此即使做文本精简也仅缩水 `15.8%`；而 `salesforce_search_all` 嵌套深达 **7 层**并附带 7 项 `withClauses.type` 枚举。

### `@tsmztech/mcp-server-salesforce` 最重 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | 1,989 字符 SOQL 聚合语法教学与内联示例 |
| 2 | `salesforce_search_all` | **836** | 406 | 1,076 字符 SOSL 示例 + 7 层嵌套 `objects`/`withClauses` 结构 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 个参数 + **17 项** Salesforce DDL 字段 `type` 枚举 |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | 1,471 字符说明与嵌套 JSON 参数示例 |
| 5 | `salesforce_query_records` | **536** | 214 | 1,121 字符 SOQL 查询与排序/筛选规则文本 |

文本精简能去掉内联教程，将总量压到 `3,685` tok（`-49.9%`）；再通过 `hardfence mcp-diet` 折叠后，无论是否启用其他服务，每轮固定前缀统一收敛至 **387 tok/轮（`-94.7%`）**。

---

## 第二层隐患：800 字段对象字典、无 `limit` 搜索与 MB 级 Apex 日志

在成熟企业的 Salesforce 环境中，**第二层（`tools/call` 返回体）** 才是真正打穿预算的元凶：

1. **超宽 SObject 结构全量倾泻（`salesforce_describe_object`、`salesforce_search_objects`）**：大中型企业的 `Account`、`Opportunity`、`Contact` 对象通常拥有 **300–800+ 个自定义字段**。调用一次 `salesforce_describe_object` 会把所有字段定义、选项列表值和关联元数据一口气吐出，单次返回轻松突破几十 KB。
2. **`salesforce_search_all` 缺少 `limit` 参数与巨型 Apex 日志**：核验 Schema 可确认 **`salesforce_search_all` 没有顶层 `limit` 限制参数**；而 `salesforce_manage_debug_logs` 一旦传 `includeBody=true`，单条 Apex 调试日志就可能达到数兆字节，直接撑爆当前会话。
3. **未裁剪字段的 SOQL 行数组（`salesforce_query_records`）**：如果查询未做最小化 `fields` 投影，大量重复 CRM 记录会在后续轮次不断滚雪球重播。

### Salesforce MCP 实操控流建议

- **先聚合再查明细**：优先调用 `salesforce_aggregate_query` 统计量级，再用 `salesforce_query_records` 配合最小 `fields` 列表与小 `limit` 精确拉取。
- **调试日志两步走**：先用 `includeBody=false` 列出 `logId` 摘要，定位单条异常日志后再按需读取，并确保 `16KB` 截断护栏处于开启状态。
- **防范 `describe` 字典爆仓**：尽量避免对核心大表连续反复执行 `salesforce_describe_object`，并在返回链路搭配截断或无损结构压缩。

---

## 6 款主流 MCP 省 Token 方案全景对比

在多服务工作站基准下（5 项常驻共 **193 个工具 = 99,331 tok/轮**，折叠后降至 **387 tok/轮**，降幅 **99.6%**），或者将 Salesforce 与开发、文档类 MCP 协同挂载时，6 款真实工具的表现与边界如下：

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外本地代理** | 仅限 Anthropic API 与 Claude Code | 绑定 Claude 生态，不管 800 字段 `describe` 大返回 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心压缩代理 + 可选 `--shrinkfit` | 第一层 + 可选超长回收 | 省 **70%–97%** Schema | Rust 核心 / Python / TS 包 | 通用（支持 `stdio` / HTTP / OAuth） | 含编译态依赖，无离线会话账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + TPA 防投毒 | 第一层：Schema + 安全 | 按需暴露，大幅压低初始集 | Go 编译二进制守护进程 + Web UI | 通用 | 常驻进程偏重，不压缩 SOQL 重复 JSON 键 |
| **MetaMCP** | Docker / Node.js 网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于人工拆分粒度 | Docker + Node.js + 数据库 + Web GUI | 通用（集中分发） | 工作区内部不做自动逐轮折叠 |
| **Terse** | `__terse_dict__` / `__terse_table__` 无损压缩 | **第二层：返回体** | 大 JSON 省 **40%–80%+**（GitHub 实测 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 客户端） | **不压缩初始 Schema**，单独使用仍每轮交 7,351 tok |
| **`hardfence`**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长保护 + 审计 | Salesforce 7,351 → **387** tok/轮（**-94.7%**） | 纯 Python 3.11+ 标准库（0 外部依赖） | 通用（标准 `stdio` 客户端） | 仅支持 `stdio`（无 Web UI / 远程 HTTP），`>16KB` 走硬截断而非无损重编码 |

### 各方案适用边界与 `hardfence` 诚实短板

1. **Anthropic Tool Search（`defer_loading`）**：纯 Claude Code 环境下可把 `salesforce_manage_field` 与 Apex 工具按需延迟挂载，零额外进程立省约 85%；但跨不到 Cursor，且无法压住大对象返回体。
2. **Atlassian Labs `mcp-compressor`**：精简内联 SOQL 教程效果显著，且可通过 `--shrinkfit`（>20,000 字符）对大型 `describe` 返回做可恢复截断；代价是需要外部编译态包且缺少本地历史账单尸检。
3. **`mcpproxy-go`**：企业安全要求高、需混合接入社区第三方 MCP 时，其 **TPA 防投毒隔离与 SARIF 扫描** 很实用；但个人/小团队维护 Go 守护进程相对繁重。
4. **MetaMCP**：适合把「CRM 管理工作区」和「纯代码研发工作区」在 Web UI 中完全隔开；但切进 CRM 区后 7,351 tok 仍全部常驻，不做工作区内按需折叠。
5. **Terse**：正中 Salesforce **第二层** 痛点——无论是 `salesforce_describe_object` 的上百个重复字段结构，还是 `salesforce_query_records` 的 CRM 记录数组，Terse 都能用 `__terse_table__` 无损消去冗余键名；只是冷启动必须搭配第一层折叠方案。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依赖纯 Python 3.11+ 标准库运行，将 Salesforce 15 个工具从 **7,351 → 387 tok/轮（-94.7%）**，并在代理层用 `16KB`（`16,384` B）硬上限截住失控的 `includeBody=true` Apex 日志与 800 字段 `describe` 倾泻。**诚实短板**：当前**仅支持本地 `stdio`**（无 Web UI、不支持远程 Streamable HTTP 或 OAuth 代理）、要求 **Python 3.11+**，且超 `16KB` 返回直接截断加分页提示，不做 Terse 式无损压缩。

---

## 60 秒本地自测与 Salesforce 落地建议

```bash
# 第 1 步：离线探测本机 Salesforce 与共存 MCP 的真实 Schema 占比（0 联网）
uvx hardfence mcp-audit

# 第 2 步：回溯近 7 天账单，判断烧钱主因是 Schema 还是大对象/Apex 日志返回
uvx hardfence autopsy --days 7
```

- **把 DDL 与教程文本移出第 1 轮**：用 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**）折叠后，`salesforce_manage_field`（`799` tok）与 `salesforce_aggregate_query`（`899` tok）仅在实际调用时按需展开。
- **稳住企业级大数据量**：查询走 `salesforce_aggregate_query` 先行探测、调试日志固定 `includeBody=false`，并在高频拉取宽表记录时叠加 **Terse**。

---

## 常见问题 FAQ

### Q1：Salesforce MCP 只有 15 个工具，为什么每轮仍占 7,351 Token？
因为其中 **48.9%（3,593 tok）** 来自写进顶层描述的 SOQL/SOSL 语法教程与 JSON 示例（仅 `salesforce_aggregate_query` 就有 1,989 字符），另外 `inputSchema`（`3,199` tok）里还嵌了 7 层嵌套搜索树与 17 项字段 `type` 枚举。

### Q2：为什么在生产环境调用 `salesforce_describe_object` 很容易把会话拖垮？
企业级 `Account`、`Opportunity` 或 `Contact` 表常带有 300–800+ 个自定义字段及冗长的下拉选项字典。一次不加防备的 `describe` 调用就会往上下文灌入数十 KB JSON，并在后续每轮重播。

### Q3：`salesforce_search_all` 是否支持分页或 `limit` 参数？
实测其 `inputSchema` 不含顶层 `limit` 参数。如果需要稳定控制返回条数，建议改用支持 `limit` 与 `fields` 投影的 `salesforce_query_records`，并搭配 `16KB` 截断护栏兜底。

### Q4：什么时候值得把 `hardfence mcp-diet` 和 `Terse` 叠在一起用？
当你的工作流既挂载多个重型工具、又频繁用 `salesforce_query_records` 拉取大批量 CRM 记录时，用 `mcp-diet` 把第 1 轮压到 `387` tok（`-94.7%`），再用 `Terse` 无损压缩 `16KB`–`50KB` 级别的重复记录数组，双层收益最显著。

---

## 相关评测与延伸阅读

- [MCP Token 评测总索引](../index.md)
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 专题横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类 CRM 与研发工具评测：[HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
