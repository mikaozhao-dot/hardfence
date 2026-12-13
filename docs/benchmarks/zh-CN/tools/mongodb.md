# MongoDB MCP（`mongodb-js/mongodb-mcp-server`）Token 消耗实查评测：34,827 Token 的深层嵌套 AST 黑洞

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

在全部 7 款数据库类 MCP 中，官方 [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)（`mongodb-mcp-server@3.5.0`）的体积完全不在一个量级。完整挂载时它注册 **`49` 个工具**，每轮冷启动就要吞掉 **`34,827` raw tokens**——单工具均耗高达 **`711` tokens**，是 [PostgreSQL MCP](./postgresql.md)（`161` tok/工具）与 [Redis MCP](./redis.md)（`154` tok/工具）的 **4.4 倍以上**，几乎相当于把近 18 个 [BigQuery MCP](./bigquery.md)（`1,964` tok）一起塞进上下文。

对 `@modelcontextprotocol/server` 序列化出的真实 JSON Schema 做深度拆解后会发现，MongoDB 的膨胀根源和 [Redis MCP](./redis.md) 截然不同：**全服高达 `91.0%` 的体积（`31,700 / 34,827` tok）硬嵌在 `inputSchema` 语法树本身**，而非可读文档字符串。哪怕做完规则级精简，它依然重达 **`16,233` tokens/轮**——因此对 MongoDB 而言，必须走 `hardfence mcp-diet` 等第一层按需折叠方案，才能把它直接压平到 **`387` tok/轮（降幅 `98.9%`）**。

---

## 基准数据与溯源边界

| 指标项 | 实查数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | `npm mongodb-mcp-server@3.5.0` 全量 `AllTools` 序列化 Schema |
| **数据来源** | **公开仓库实查估算** | 提取自 [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)（提交 `e4e0374936e6a3f087a88993513828a758cb71f4`） |
| **注册工具数** | **49 个** *(无 Atlas 凭证时默认 27 个核心工具)* | 含 MongoDB 核心 + Atlas + Atlas Local + Assistant（`49` 已超 Cursor `40` 工具上限） |
| **原始 `tools/list` 开销** | **34,827 tok/轮** | `description` 仅 `2,228` tok，**`inputSchema` 高达 `31,700` tok（91.0%）**（均耗 `711` tok） |
| **Schema 精简后** | **16,233 tok/轮** | `minify_tool_schema()` 仅砍掉 `-53.4%`，`oneOf`/`anyOf` 深树仍超 `1.6 万` tok |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | **节省 98.9%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀画像标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 单工具 `atlas-streams-build` 独占 `5,495` tok |

运行模式提示：如果本地未配置 Atlas API 凭证，`mongodb-mcp-server` 默认只注册 `27` 个核心库操作工具；一旦配上 Atlas、Atlas Local 与 Assistant，工具数立刻涨至 `49` 个（`34,827` tok），突破 Cursor 40 工具提示限制。

---

## 第一层拆解：89 属性流处理巨兽与嵌套 21 层的查询 AST

在 `mongodb-mcp-server` 中，仅前 6 个重型工具就吃掉了全服 **64% 以上（`22,313 / 34,827` tok）** 的预算：

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5,495** | 2,180 | 描述 `197` / Schema `5,279` | **89 个嵌套属性**、**15 组枚举（62 个枚举值）**、5 组 `anyOf` 多云连接体（Kafka、Cluster、S3、Https、AWSKinesisDataStreams、Databricks OAuth） |
| `export` | **3,590** | 954 | 描述 `19` / Schema `3,556` | `exportTarget` 的 `oneOf` 分支把完整的 `find`、`aggregate` 管道与 `$vectorSearch` 语法树全量内联（JSON 深度 21） |
| `explain` | **3,578** | 1,017 | 描述 `56` / Schema `3,507` | `method` 的 `oneOf` 分支同样全量嵌套 `find`、`aggregate`、`count` 与 `$vectorSearch` AST（35 属性，深度 21） |
| `atlas-streams-manage` | **3,440** | 1,820 | 描述 `107` / Schema `3,314` | **79 个属性**、**11 组枚举（45 值）**、5 组 `anyOf` 覆盖扩缩容、检查点与死信队列 |
| `create-index` | **3,311** | 941 | 描述 `9` / Schema `3,285` | `27` 个属性、`oneOf` 兼容传统索引与 Atlas Search / Vector Search 索引定义（深度 14） |
| `aggregate` | **2,899** | 595 | 描述 `13` / Schema `2,869` | `22` 个属性与完整 `$vectorSearch`/`$search` 阶段联集（深度 14） |

这组数字揭示了三条硬教训：
1. **`34,827` Token 极易击穿 Prompt 缓存**：哪怕只搭配 Postgres 与 GitHub，只要出现 5 分钟缓存 TTL 过期、重连或派生子代理，每次重建前缀都会立刻重付三万多 Token；且 49 个深层嵌套工具同时暴露，会明显抬高 `aggregate` 与 `create-index` 的参数幻觉率。
2. **仅靠精简远不够用**：哪怕剥光冗余文本，MongoDB 仍剩 **`16,233` tok/轮**——比很多人的整套工作站工具加起来还重（对照 5 服务工作站基准：`193` 个工具合计 `99,331` → `387` tok/轮，降幅 `99.6%`）。必须靠按需折叠。
3. **先裁剪闲置模块再折叠更稳**：若业务不用 Atlas Streams，可在配置层面关闭流处理与云集群运维工具集，只保留核心 CRUD 再接入折叠总线。

---

## 第二层拆解：无投影 BSON 文档与 `explain` 执行计划树

虽然部分 MongoDB 工具 Schema 里内置了 `responseBytesLimit`，但 **第二层（`tools/call` 返回体）** 依然暗藏四大烧钱陷阱：

1. **未做 `projection` 的 `find` 与 `aggregate`**：生产文档常内嵌长数组、审计流水、第三方回调载荷甚至向量数组；一旦不传 `projection` 与 `$limit`，几条 EJSON 文档就能吐出数十 KB。
2. **多态集合上的 `collection-schema` 大样本采样**：对字段高度异构的历史集合传大 `sampleSize`，会生成极度臃肿的嵌套类型合并树。
3. **`explain` 开启 `allPlansExecution`**：最高详尽度会同时返回胜出计划、所有被淘汰的候选执行计划、索引扫描区间与分阶段统计，体积是常规计划的数倍。
4. **误用 `export` 把大批量数据回传上下文**：把批量导出结果直接吐进模型对话而非写入本地文件，会瞬间挤爆 200k 窗口。

### 可落地的 MongoDB 防膨胀清单
- **每次 `find` / `aggregate` 必传投影与上限**：写明 `projection`（或 `$project`）、`limit`（或 `$limit`）与 `responseBytesLimit`。
- **收紧 `collection-schema` 的 `sampleSize`**：默认先抽样 `10–25` 条，确认结构后再按需放大。
- **`explain` 默认只用 `queryPlanner` 或 `executionStats`**：除非排查索引选择抖动，否则别开 `allPlansExecution`。
- **保留传输层防线**：开启 `hardfence mcp-diet` 的 `>16KB` 截断护栏防止失控爆窗；若需要无损读取大批量同构 BSON 结果数组，可在上游叠加 `Terse`。

---

## 6 套主流 MCP 省 Token 方案对比（MongoDB 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API 与 Claude Code | 不跨 Cursor / Codex / Antigravity，不压 BSON 返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 省 **70%–97%** Schema（`--shrinkfit` >20k 字符） | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用 | 需原生绑定依赖，无离线会话账单尸检 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | BM25 按需大幅削减 49 工具初始集 | 编译态 Go 守护进程 + Web UI | 通用 | 常驻 Go 守护进程对个人单机略重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用 | 进入数据库工作区后仍全量加载 `34,827` tok |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；数组省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用（可与折叠代理叠加） | **不压缩第一层 `34,827` tok Schema** |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | 本服 **98.9%**（`34,827 → 387`）；5 服务基准 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（无 Web UI / 远程 HTTP 与 OAuth），`>16KB` 走截断而非 Terse 无损压缩 |

### 客观优劣与边界说明
- **Anthropic Tool Search（`defer_loading`）**：纯 Claude 用户无需额外进程即可延迟加载 `49` 个 MongoDB 工具，但跨客户端失效，且管不住无 `projection` 的查询返回体。
- **Atlassian `mcp-compressor`**：能把 `31,700` Token 的深层 `inputSchema` 隐去，并支持远程 Streamable HTTP / OAuth 及 `--shrinkfit` 截断；短板是需要 Rust/PyO3/napi-rs 编译依赖，且缺乏离线账单尸检。
- **`mcpproxy-go`**：适合将 MongoDB 与多套第三方社区 MCP 混合托管，用 BM25 规避 40 工具上限并开启 TPA 投毒隔离；代价是维护 Go 后台进程与 Web UI。
- **MetaMCP**：适合把 MongoDB 隔离进独立的「NoSQL 运维工作区」避免污染日常前端开发，但该工作区内部仍需配合折叠代理。
- **Terse**：在 `find` 或 `aggregate` 拉回大量字段一致的 BSON 文档数组时，能通过 `__terse_table__` 无损压缩 40%–80%+；前提是先用第一层工具砍掉那 `34,827` tok。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零依赖把 `34,827` tok 压至 `387` tok/轮（`-98.9%`），并用 `16KB` 截断护栏兜底。**必须坦诚交代的短板**：当前仅支持本地 `stdio` 传输（无 Web UI、不支持远程 HTTP/OAuth），硬性依赖 Python `3.11+`，且超长返回采用 `>16KB` 分页提示截断而非 Terse 风格的 JSON 无损编解码。

---

## 60 秒本地自测与配置建议

```bash
# 1. 检查当前生效的是 27 工具核心模式还是 49 工具全量 Atlas 模式
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话消耗，定位 BSON 大文档重播与缓存雪崩
uvx hardfence autopsy --days 7
```

- **第一层必须折叠**：严禁把 `34,827` tok 直接裸挂进默认对话；使用 `hardfence mcp-diet`（`387` tok/轮）、`mcp-compressor`、`mcpproxy-go` 或 `defer_loading` 按需加载。
- **第二层双重约束**：关闭不用的 Atlas Streams 工具集，并在查询规则中写死 `projection` + `limit` + `responseBytesLimit`。

---

## 常见问题解答（FAQ）

### 1. 为什么 `mongodb-mcp-server` 高达 34,827 Token，远超 PostgreSQL 和 Redis？
不同于主要靠文本注释膨胀的 [Redis MCP](./redis.md)（`8,328` tok）或紧凑的 [PostgreSQL MCP](./postgresql.md)（`1,286` tok），MongoDB 有 **`31,700` Token（`91.0%`）来自极其复杂的 `inputSchema` 语法树**：仅 `atlas-streams-build` 就占了 `5,495` tok（`89` 属性 + `15` 枚举），`export`（`3,590` tok）与 `explain`（`3,578` tok）则在 `oneOf` 里把整套查询与向量检索 AST 重复嵌套。

### 2. 只做 Schema 精简能压住 MongoDB 的 Token 税吗？
不能。即使跑完 `minify_tool_schema()`，MongoDB 仍剩 **`16,233` tok/轮**（`49` 个工具），依然超过 Cursor 40 工具限制，还是 `hardfence mcp-diet` 折叠态（`387` tok/轮）的 40 倍以上。

### 3. `mongodb-mcp-server` 每次启动都会暴露 49 个工具吗？
`49` 个工具（`34,827` tok）是包含 Atlas、Atlas Local 与 Assistant 的全量目录；若未配置 Atlas API 凭证，默认会注册 `27` 个核心库工具——其中依然包含 `export`、`explain`、`create-index`、`aggregate` 等千 Token 级重型工具，同样建议折叠。

### 4. 如何避免 `find` 与 `aggregate` 在第二层撑爆上下文？
务必在查询中显式传入 `projection`（或 `$project`）、`limit`（或 `$limit`）与 `responseBytesLimit`，并开启 `mcp-diet` 的 `16KB` 截断护栏（或叠加 `Terse` 无损压缩重复键名）。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 评测](./postgresql.md)
- [Redis MCP 评测](./redis.md)
- [Supabase MCP 评测](./supabase.md)
