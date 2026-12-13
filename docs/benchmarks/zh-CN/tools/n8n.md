# n8n MCP（`czlonkowski/n8n-mcp`）Token 消耗实测：工作流节点图与 46 组枚举如何占满 13,530 Token，如何直降 97.1%？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（仅支持本地 `stdio`、要求 Python `3.11+`、超 `16KB` 返回体执行硬截断且无 Web UI 或远程 HTTP 代理），并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

通过 `czlonkowski/n8n-mcp` 让 AI 编程助手自动搭建 n8n 工作流、检索节点文档、套用社区模板并排查执行日志，确实能把自动化编排提速一个量级；但在 JSON Schema 里直接建模有向工作流图（`nodes[]` 与 `connections{}`）的代价同样不小。在对 `n8n-mcp@2.106.0` 进行 **公开仓库实查估算** 后，全库 **29 个工具** 每轮冷启动固定占用 **13,530 Token**（单工具平均 **467 Token**）。

由于其中 **75.2%**（`10,179` Token）是刚性嵌套结构与 **46 组枚举** 而非可删改的自然语言废话，单纯最小化剥离文字只能降到 `8,989` Token（仅 **-33.6%**）；必须通过 `hardfence mcp-diet` 折叠，才能把每轮前缀压平至 **387 Token/轮**（降幅 **97.1%**）。

---

## 数据来源与核心估算指标

| 指标项 | 估算数值 | 口径与证据说明 |
| :--- | :--- | :--- |
| **数据来源** | **公开仓库实查估算** | 基于公开代码仓库与 npm 构建产物静态提取 `tools/list` Schema |
| **目标仓库** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp`（commit `12fa823e7c5053fb3d739394ac2cb81400688846`，`n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`） |
| **注册工具总数** | `29` 个 | 覆盖节点检索、模板匹配、数据表管理与工作流版本控制 |
| **原始冷启动 Schema** | `13,530` tok/轮 | 顶层 `description` 占 `2,800`、`inputSchema` 占 `10,179`（75.2%），含 `236` 个属性 |
| **单工具平均体积** | `467` tok | 受工作流图结构与 `46` 组枚举（`213` 个枚举值）拉高 |
| **最小化压缩后体积** | `8,989` tok/轮 | `minify_tool_schema()` 仅省 **33.6%**，结构与枚举无法靠删字消解 |
| **折叠后微内核开销** | **`387`** tok/轮 | 经 `mcp_discover` + `mcp_invoke` 折叠后总降幅达 **97.1%** |
| **核心膨胀标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 7 层深工作流图 Schema + 13 动作数据表枚举 |

---

## 第一层账单拆解：`czlonkowski/n8n-mcp` 为什么难靠删字降本？

拆解 `dist/mcp/tools.js` 与 `tools-n8n-manager.js` 后，可以清楚看到三大 Schema 膨胀成因：

1. **工作流图与数据表动作树（`Deep schemas`，`inputSchema` 占 `10,179` Token）**：
   - `n8n_create_workflow`（原始 `845` / 最小化 `646` tok）嵌套深达 **7 层**、包含 **33 个属性**，完整定义了 `nodes[]`、`connections{}` 与执行 `settings` 枚举。
   - `n8n_manage_datatable`（原始 `987` / 最小化 `708` tok）同样深达 **7 层**，内部塞入 `21` 个属性、列类型枚举以及涵盖 **13 种操作动作的 `action` 枚举**（`createTable`、`listTables`、`getTable`、`updateTable`、`deleteTable`、`getRows`、`insertRows`、`updateRows`、`upsertRows`、`deleteRows` 等）。
   - `n8n_test_workflow`（原始 `995` / 最小化 `561` tok）携带 `16` 个属性与 `4` 组枚举（`14` 个值），用于模拟 Webhook、表单与对话触发测试。
2. **46 组枚举共计 213 个枚举值（`Redundant enums`）**：就连只读检索工具也带有重型枚举——`search_templates`（`792` tok）单工具就含 `4` 组共 **27 个枚举值**（`searchMode`、`fields`、`task`、`complexity`），而 `n8n_workflow_versions`（`846` tok）则内置 981 字符的 6 模式（`list`、`get`、`rollback`、`delete`、`prune`、`diff`）说明。
3. **文字精简天花板明显**：正因为 75.2% 体积都在结构树与枚举值里，`minify_tool_schema()` 只能从 `13,530` 减至 `8,989` Token；只有采用按需折叠（`mcp-diet`、`mcp-compressor`、`mcpproxy-go` 或 `defer_loading`），才能彻底压平冷启动底盘。

### `czlonkowski/n8n-mcp` 体积 Top 5 重型工具

| 工具名称 | 原始 Token | 最小化压缩后 Token | 主要膨胀成因 |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` 个触发与载荷参数 + `4` 组触发模式枚举（`14` 个值） |
| `n8n_manage_datatable` | `987` | `708` | 7 层嵌套、`21` 属性、**13 动作枚举**与字段类型枚举 |
| `n8n_workflow_versions` | `846` | `452` | 981 字符 6 模式（列表/回滚/清理/对比）说明 |
| `n8n_create_workflow` | `845` | `646` | 7 层深度工作流图（`nodes[]`、`connections{}` 与 33 个配置属性） |
| `search_templates` | `792` | `592` | `4` 组合计 `27` 个检索模式/字段/复杂度枚举值 |

---

## 第二层风险：20–80KB 节点图全量回传与执行日志滚雪球

接入 n8n 后的第二层（`tools/call`）消耗往往比冷启动还要凶猛：

- **缺少字段投影与条数限制的整图读取（`n8n_get_workflow`、`get_template`）**：Schema 实查发现，`n8n_get_workflow` 与 `get_template` 均未提供 `limit` 或 `fields` 裁剪参数。只要拉取一个包含 30 个节点的生产工作流或模板，服务端就会返回**整张节点 JSON 图**（包括每个节点的 `parameters`、凭证引用、便签 Markdown、画布坐标与 `typeVersions`），单次即可高达 **20KB–80KB**，随后在每一轮改节点对话里持续重播。
- **未限流的执行明细与节点文档（`n8n_executions`、`get_node`、`n8n_manage_datatable`）**：不加限制调用 `n8n_executions` 会吐出完整运行期每节点输入输出 JSON；`get_node` 会返回庞大节点属性字典；`n8n_manage_datatable(action="getRows")` 也可能一次倾泻整张数据表。

### 第二层实操降本建议

1. **改工作流优先用局部补丁（`n8n_update_partial_workflow`）**：避免反复拉取并全量重写整张工作流 JSON，尽量只发送局部 Diff 补丁。
2. **给所有查询接口套上硬边界**：调用 `n8n_executions` 时务必传 `limit`、`itemsLimit` 与 `errorItemsLimit`；调用 `get_node` 时限制 `detail` 与 `maxPropertyResults`；调用 `search_templates` 时限定 `fields` 与 `limit`；调用 `n8n_manage_datatable` 时多用 `returnType="id"` 或 `"count"` 配合分页游标。
3. **配合 `16KB` 截断或 **Terse** 防护**：用 `hardfence mcp-diet` 把冷启动压到 `387` Token（`-97.1%`）的同时，利用 `>16KB` 硬截断挡住意外全量拉图；若业务必须在上下文里无损处理多行数据表或执行数组，建议叠加 **Terse** 做结构体去重压缩。

---

## 6 套主流 MCP 省 Token 方案横向对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 无法跨 Cursor / Codex 复用，也不管 80KB 工作流 JSON |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 + HTTP | 第一层 + 可选 `--shrinkfit` | 省 **70%–97%** Schema | Rust/Python/TS 原生包 | 通用 | 若团队连接远程 HTTP 版 n8n MCP 时适用，但不含本地日志尸检 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 防投毒 | 第一层 + 安全隔离 | 按需发现大幅降初始体积 | Go 守护进程 + Web UI | 通用 | 兼顾安全隔离与按需发现，个人轻度编排后台进程略偏重 |
| **MetaMCP** | Docker + Web UI 按 Workspace 分组隔离 | 工作区级物理隔离 | 取决于人工分组粒度 | Node.js + Docker + 数据库 | 通用 | 工作区内部不做自动折叠，打开自动化工作区依然吃满 1.35 万 |
| **Terse** | 无损结构化编码压缩 JSON 返回体 | **第二层：返回体** | 大 JSON 压小 **40%–80%+**（GitHub 实测 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可串联） | **不压缩初始 Schema**，挡不住 `13,530` Token 冷启动税 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** | `<0.2ms` 标准库 BM25 折叠 + `16KB` 截断 + 会话尸检 | 第一层 + 截断 + 审计 | n8n 降 **97.1%**（`13,530 → 387`）；5 项工作站基准 `193` 工具 `99,331 → 387`（**-99.6%**） | Python `3.11+` 标准库（0 外部依赖） | 通用 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP 代理），超 `16KB` 做硬截断而非无损编码 |

### 对 `hardfence` 在 n8n 场景下的坦诚边界说明

- **仅覆盖本地 `stdio` 模式**：`hardfence mcp-diet` 需要 Python `3.11+`，没有 Web UI，也不支持远程 Streamable HTTP / OAuth 网关；如果你的 `n8n-mcp` 部署在远端服务器并以 HTTP 模式提供给客户端，建议改用 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **MetaMCP**。
- **超 `16KB` 工作流 JSON 会被硬截断**：遇到超过 `16KB` 的 `n8n_get_workflow` 大图，`hardfence` 会截断并给出缩小范围提示，而不是像 **Terse** 那样做无损压缩后整张放进对话；因此复杂工作流请优先配合 `n8n_update_partial_workflow` 或串联 **Terse**。

---

## 60 秒本地自测与配置建议

```bash
# 1. 核查本地 n8n-mcp 与关联工具的冷启动总开销（0 联网）
uvx hardfence mcp-audit

# 2. 回溯过去 7 天会话，排查是否因 n8n_get_workflow 大图重播烧穿额度
uvx hardfence autopsy --days 7
```

- **跨系统自动化全家桶**：如果同时挂了 `czlonkowski/n8n-mcp`（`13,530` tok）、[Home Assistant MCP](./home-assistant.md)（`88,301` tok）、[HubSpot MCP](./hubspot.md)（`11,753` tok）与 [Stripe MCP](./stripe.md)（`6,357` tok），合计 **`159` 个工具达 `119,941` Token**；统一交给 `mcp-diet` 后，整套前缀每轮稳定停留在 **387 Token**。

---

## 常见问题解答（FAQ）

### Q1：n8n MCP 只有 29 个工具，为什么冷启动就要 13,530 Token？
因为其中 **75.2%**（`10,179` Token）是深度高达 7 层的 `inputSchema`（如 `n8n_create_workflow` 的 `nodes[]` / `connections{}`）以及 **46 组共 213 个枚举值**，而非普通的文字说明。

### Q2：为什么对 `n8n-mcp` 做文字精简只省了 33.6%？
因为删掉描述文字后，依然有 `8,989` Token 的刚性 JSON 图结构与枚举参数留在上下文里。要彻底减负，必须用折叠代理（如 `hardfence mcp-diet` 直降 **97.1%** 至 `387` Token）把未使用的工具定义移出第一轮系统提示。

### Q3：为什么调用 `n8n_get_workflow` 后上下文涨得特别快？
`n8n_get_workflow` 与 `get_template` 在 Schema 中没有提供 `fields` 或 `limit` 参数，拉取一次复杂工作流就会注入 20KB～80KB 的全节点配置 JSON 并不断重播。修改既有工作流时应尽量改用 `n8n_update_partial_workflow`。

### Q4：高频调试 n8n 执行日志和数据表时，最稳妥的组合是什么？
第一层用 `hardfence mcp-diet`、**Atlassian `mcp-compressor`** 或 Anthropic `defer_loading` 压平 `13,530` Token 冷启动税；第二层严格传入 `limit` / `itemsLimit` / `detail` 过滤参数，并在需要无损保留大表格返回体时叠加 **Terse**。

---

## 相关评测与索引导航

- [评测首页（简体中文）](../index.md)
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS 类 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类工具评测：[Home Assistant MCP](./home-assistant.md) | [HubSpot MCP](./hubspot.md) | [Stripe MCP](./stripe.md) | [Shopify Dev MCP](./shopify.md)
