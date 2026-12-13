# BigQuery MCP（`googleapis/mcp-toolbox`）Token 消耗实查评测：第一层紧凑，第二层 `RECORD`/`STRUCT` 才是大头

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

谷歌云官方工具箱 [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)（预置 `bigquery.yaml`）在第一层 Schema 设计上相当克制。全服 **`9` 个数据仓库与机器学习分析工具** 合计只占 **`1,964` raw tokens/轮**——其中全部 `description` 文本加起来竟然只有 **`144` tokens**。通过 `hardfence mcp-diet` 折叠可将第一层压低 **`80.3%`**（`1,964 → 387` tok/轮）。

但只要真在生产数仓上用过 BigQuery MCP 就会明白，`1,964` Token 的 Schema 只是毛毛雨。**真正决定 BigQuery 会话账单的是第二层（`tools/call` 返回体）**：调用一次 `get_table_info` 拉取上百个嵌套 `RECORD`/`STRUCT` 列的宽表结构，或是跑一次没设 `prefix` 的 `list_table_ids` / 宽表 `execute_sql`，单轮膨胀就是第一层的十几倍到几十倍。

---

## 基准数据与溯源边界

| 指标项 | 实查数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `BigQuery MCP (googleapis/mcp-toolbox)` | 预置 BigQuery 工具集（`internal/prebuiltconfigs/tools/bigquery.yaml` 与 `internal/tools/bigquery/*/*.go`） |
| **数据来源** | **公开仓库实查估算** | 提取自 [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)（提交 `a06773c5df4df550eec0bc52e43f3d336a70c5b5`） |
| **注册工具数** | **9 个** | `analyze_contribution`、`search_catalog`、`ask_data_insights`、`forecast`、`list_table_ids`、`list_dataset_ids`、`get_table_info`、`execute_sql`、`get_dataset_info` |
| **原始 `tools/list` 开销** | **1,964 tok/轮** | `description` 仅 `144` tok，`inputSchema` `1,660` tok（均耗 `218` tok） |
| **Schema 精简后** | **1,529 tok/轮** | `minify_tool_schema()` 仅降 `-22.1%`（文档文本本就极短） |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | **节省 80.3%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀画像标签** | `Compact`（紧凑型） | 第一层体积克制；**第二层嵌套结构定义与宽表 SQL 结果占主导** |

---

## 第一层拆解：极简描述下的 9 个数仓与 BI 工具

与充斥大段注释的 [Redis MCP](./redis.md)（`57.2%` 散文）或超深语法树的 [MongoDB MCP](./mongodb.md)（`34,827` tok）不同，`googleapis/mcp-toolbox` 把 `84.5%`（`1,660` tok）的重量集中放在结构化分析参数上：

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | 描述 `27` / Schema `498` | 多维指标归因分析参数（`input_data`、`contribution_metric`、`is_test_col`、`dimension_id_cols`、`pruning_method` 等 6 个属性） |
| `search_catalog` | **305** | 275 | 描述 `20` / Schema `267` | Dataplex 目录检索过滤参数（`prompt`、`datasetIds`、`projectIds`、`types`、`pageSize` 等 8 个属性） |
| `ask_data_insights` | **217** | 151 | 描述 `36` / Schema `163` | 自然语言洞察问句与 `table_references` 表引用数组 |
| `forecast` | **202** | 202 | 描述 `12` / Schema `174` | BigQuery ML 时序预测参数（`history_data`、`timestamp_col`、`data_col`、`id_cols`、`horizon`） |
| `list_table_ids` | **184** | 154 | 描述 `8` / Schema `158` | `project`、`dataset`、`limit` 与 `prefix` 前缀过滤 |

其余 4 个核心读写工具——`list_dataset_ids`（`155` tok）、`get_table_info`（`127` tok）、`execute_sql`（`118` tok）与 `get_dataset_info`（`112` tok）都非常轻巧。当 BigQuery 与云原生、浏览器或其它重型数据库 MCP 同机挂载时（参考 5 服务工作站基准：`193` 个工具合计 `99,331` → `387` tok/轮，降幅 `99.6%`），通过 `hardfence mcp-diet` 并入统一微内核可再砍掉这 `1,964` Token（降幅 `80.3%`）。

---

## 第二层拆解：数仓场景真正烧穿上下文的三个操作

在 BigQuery 数仓分析中，**第二层（`tools/call` 返回体）** 远比第一层致命：

1. **巨型 `RECORD` / `STRUCT` 宽表的 `get_table_info`**：GA4 事件导出表、账单明细表或埋点大宽表动辄拥有 **100–400+ 列及多层嵌套 `RECORD` / `STRUCT` 子字段**。调用一次 `get_table_info` 返回的完整列树 JSON 轻则 `15KB`、重则超过 `80KB`。
2. **按日分片数据集上的 `list_table_ids` / `search_catalog`**：对包含数千张 `events_YYYYMMDD` 分片表的数据集，如果不加 `prefix` 与较小 `limit`（或 `pageSize`），一次列表就把上千个表名全塞进历史上下文。
3. **不带 `dry_run` 校验的宽表 `execute_sql`**：既可能一次性扫描数 TB 数据产生高昂云费用，又会把成百行宽列结果直接灌进模型消息栈反复重播。

### 可落地的 BigQuery 防膨胀清单
- **养成先 `dry_run: true` 再跑真 SQL 的习惯**：`execute_sql` 原生提供 `dry_run` 布尔字段，先验语法与扫描字节数再真正执行。
- **巨型宽表改查 `INFORMATION_SCHEMA.COLUMNS`**：只查 `column_name, data_type` 并用 `WHERE` 过滤目标字段，代替盲调全量 `get_table_info`。
- **列表查询必加 `prefix`、`limit` 与 `pageSize`**：避开按天分片表刷屏。
- **保留第二层护栏**：本地 `stdio` 模式可用 `hardfence mcp-diet` 的 `>16KB` 截断护栏防爆窗；若经常需要完整保留大批量 `execute_sql` 统计行，推荐叠加 `Terse`（`__terse_table__`）做无损键值去重。

---

## 6 套主流 MCP 省 Token 方案对比（BigQuery 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 大型目录初始省约 **85%** | **0 额外代理** | 仅限 Claude API 与 Claude Code | 仅限 Claude 体系，不管 SQL 大返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 省 **70%–97%** Schema（`--shrinkfit` >20k 字符） | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用 | 需原生绑定依赖，无离线账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | BM25 按需缩减初始工具集 | 编译态 Go 守护进程 + Web UI | 通用 | 常驻 Go 后台服务对轻量级单库略重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用 | 不压单工作区内工具，也不压数仓返回 JSON |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；表格式行省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用（可与折叠代理叠加） | **不压缩第一层 `1,964` tok Schema** |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | 本服 **80.3%**（`1,964 → 387`）；5 服务基准 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（远程 HTTP 版 `mcp-toolbox` 需改用其它代理），`>16KB` 走截断而非 Terse 无损压缩 |

### 客观优劣与边界说明
- **Anthropic Tool Search（`defer_loading`）**：适合纯 Claude Code 数据分析团队，免额外代理；但跨客户端不通用，也解决不了宽表查询返还的巨型 JSON。
- **Atlassian `mcp-compressor`**：如果你们将 `googleapis/mcp-toolbox` 部署成远程 Streamable HTTP / OAuth 网关，`mcp-compressor` 是最顺手的代理之一（配合 `--shrinkfit` 截断 >20k 字符返回）；代价是需要原生绑定依赖且无离线账单尸检。
- **`mcpproxy-go`**：同样支持远程 HTTP/SSE 托管和 TPA 防投毒，适合企业级多云数仓路由，但需维护后台 Go 守护进程。
- **MetaMCP**：能用 Web UI 切出独立的「BI 数仓工作区」防止平时写代码背着分析工具；但引入 Docker + 数据库底座，且不管工作区内部省流。
- **Terse**：最精准命中 BigQuery 痛点——把 `execute_sql` 返回的大批指标行与 `get_table_info` 重复键结构用 `__terse_table__` 无损砍掉 `40%–80%+`，适合与第一层折叠器串联。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零依赖把本地 `stdio` 版 BigQuery 压进 `387` tok/轮（`-80.3%`），并用 `16KB` 护栏兜底。**必须坦诚交代的短板**：`hardfence` 目前仅支持本地 `stdio` 传输（无 Web UI，不支持直连远程 Streamable HTTP / OAuth 版 `mcp-toolbox`），要求 Python `3.11+`，且超长返回采用 `>16KB` 分页提示截断而非 Terse 风格的 JSON 无损压缩。

---

## 60 秒本地自测与配置建议

```bash
# 1. 离线核算本地 BigQuery 与同机其它 MCP 的第一层占用
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话账单，确认是否被 get_table_info / execute_sql 返还炸穿
uvx hardfence autopsy --days 7
```

- **本地 `stdio` 启动 `mcp-toolbox`**：直接挂入 `hardfence mcp-diet`（`1,964 → 387` tok/轮），并在高频出数场景叠加 **Terse** 压缩 `execute_sql` 结果行。
- **远程 Streamable HTTP / OAuth 连接 `mcp-toolbox`**：优先选用 **Atlassian `mcp-compressor`** 或 **`mcpproxy-go`**，并在提示词中强制开启 `dry_run: true` 先验成本。

---

## 常见问题解答（FAQ）

### 1. 为什么 BigQuery MCP 第一层只有 1,964 Token，实际用起来还是觉得很费？
因为 `googleapis/mcp-toolbox` 把第一层描述压到了极致（`144` tok），真正的消耗全在 **第二层（`tools/call`）**：企业级 BigQuery 表动辄数百列含深层 `RECORD`/`STRUCT`，一次 `get_table_info` 或宽表 `execute_sql` 就能吐出几十 KB JSON。

### 2. 用 BigQuery MCP 最立竿见影的省钱习惯是什么？
执行 `execute_sql` 前先把 `dry_run` 设为 `true` 估算字节数与语法；查宽表结构改用精简版 `INFORMATION_SCHEMA.COLUMNS` 投影，少用全量 `get_table_info`；调用 `list_table_ids` 时必带 `prefix` 与 `limit`。

### 3. 如果公司部署的是远程 HTTP 版 `mcp-toolbox`，还能用 `hardfence mcp-diet` 吗？
不能直接代理远程 HTTP——`hardfence mcp-diet` 目前只支持本地 `stdio` 传输。远程 HTTP / OAuth 场景请改用 **Atlassian `mcp-compressor`** 或 **`mcpproxy-go`**，或者在本地以 `mcp-toolbox --stdio` 方式接入 `mcp-diet`。

### 4. `Terse` 和折叠代理在 BigQuery 场景下要一起用吗？
如果经常拉取 `20–100+` 行结构一致的分析报表，建议叠加：折叠代理先把 `1,964` tok（及同机其它重型服务）压到 `387` tok，**Terse** 再把第二层重复列名无损压缩 `40%–80%+`。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 评测](./postgresql.md)
- [MySQL MCP 评测](./mysql.md)
- [MongoDB MCP 评测](./mongodb.md)
