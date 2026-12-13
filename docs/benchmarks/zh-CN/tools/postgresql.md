# PostgreSQL MCP（`crystaldba/postgres-mcp`）Token 消耗实查评测与优化指南

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

把 Claude Code、Cursor、Codex CLI 或 Antigravity 通过 [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) 接到 PostgreSQL，AI 就不再只是盲写 SQL 的代码补全器，而是能直接读取库表结构、用 HypoPG 虚拟索引预演执行计划、排查 `pg_stat_statements` 慢查询热点与数据库健康状态的 DBA 诊断助手。

与动辄数万 Token 的大型云服务 MCP 不同，`crystaldba/postgres-mcp` 的初始 Schema 控制得非常克制：`8` 个工具合计仅 `1,286` raw tokens。但在真实排障会话里，真正让人意外的是成本结构——用 `hardfence mcp-diet` 折叠可将第一层压到 `387` tok/轮（降幅 `69.9%`），而**第二层（`tools/call`）返回的 `EXPLAIN` JSON 执行树、`pg_stat_statements` 长 SQL 与宽表对象详情**，往往两轮对话就会反超整个初始 Schema。

---

## 基准数据与溯源边界

| 指标项 | 实测 / 提取数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | DBA 诊断与索引调优 MCP（`src/postgres_mcp/server.py`） |
| **数据来源** | **公开仓库实查估算** | 提取自 [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp)（提交 `03c9b31684c178dff0a4139811626411083cebf6`） |
| **注册工具数** | **8 个** | `list_schemas`、`list_objects`、`get_object_details`、`explain_query`、`analyze_workload_indexes`、`analyze_query_indexes`、`analyze_db_health`、`get_top_queries` |
| **原始 `tools/list` 开销** | **1,286 tok/轮** | `description` 占 `311` tok，`inputSchema` 占 `825` tok（单工具均耗 `161` tok） |
| **Schema 精简后** | **899 tok/轮** | `minify_tool_schema()` 剥离说明文档后降幅 `-30.1%` |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | **节省 69.9%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀画像标签** | `Compact`（紧凑型） | 第一层负担较轻，主要风险集中在第二层诊断结果膨胀 |

作为架构对照，Anthropic 早年归档的单工具版本 `@modelcontextprotocol/server-postgres`（仅含 `query` 一个只读工具）实测仅 `42` raw tokens；`crystaldba/postgres-mcp` 多出的 `1,244` Token 换来了完整的执行计划分析、HypoPG 虚拟索引模拟与健康巡检能力。

---

## 第一层拆解：`postgres-mcp` 虽紧凑，重量集中在哪些工具？

`crystaldba/postgres-mcp` 共 `8` 个工具、`1,286` raw tokens（均耗 `161` tok/工具），没有出现 [MongoDB MCP](./mongodb.md)（`34,827` tok）或 [Supabase MCP](./supabase.md)（`10,500` tok）那种数百属性或几十个工具的泛滥问题。但拆开单工具分布后，重量高度集中在两项 DBA 工具上：

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | 描述 `34` / Schema `300` | `sql`、`analyze` 开关及面向 HypoPG 虚拟索引模拟的 `hypothetical_indexes` 嵌套数组（深度 4） |
| `analyze_db_health` | **238** | 60 | 描述 `177` / Schema `40` | `177` Token 长文档字符串，逐条列举索引、连接、清理、序列、复制、缓存与约束检查项 |
| `get_top_queries` | **159** | 133 | 描述 `29` / Schema `112` | 查询 `pg_stat_statements` 的 `sort_by` 排序维度与 `limit` 限制参数 |
| `analyze_query_indexes` | **152** | 152 | 描述 `19` / Schema `113` | `queries` 查询数组（深度 4）、`max_index_size_mb` 与 2 选 1 的索引建议方法枚举 |
| `get_object_details` | **132** | 132 | 描述 `14` / Schema `99` | 按 `schema_name`、`object_name`、`object_type` 读取列、索引与约束详情 |
| `analyze_workload_indexes` | **116** | 116 | 描述 `22` / Schema `74` | 全局负载索引建议参数（`max_index_size_mb` 与方法枚举） |
| `list_objects` | **100** | 100 | 描述 `7` / Schema `76` | 按模式与对象类型枚举库内对象 |
| `list_schemas` | **38** | 38 | 描述 `9` / Schema `11` | 无参枚举全部数据库 Schema |

从实查数据可以得出两条关键工程判断：
1. **`explain_query` 与 `analyze_db_health` 两项就占去全服 45.8% 的体积（`589 / 1,286` tok）。** 其中 `analyze_db_health` 精简后暴降 `74.8%`（`238 → 60` tok），因为它把大量巡检类型说明写进了 `description`；而 `explain_query` 几乎全是硬结构（`300` tok 在 `inputSchema`），用于在真正建索引前先用 HypoPG 模拟验证。
2. **单挂与混挂的成本账完全不同。** 如果你的工作区**只挂** `postgres-mcp` 一个服务，单独折叠仅省下 `899` tok/轮（`1,286 → 387`）；但开发团队通常会同时挂载 [Redis MCP](./redis.md)（`8,328` tok）、[Supabase MCP](./supabase.md)（`10,500` tok）或浏览器与代码工具（参考 5 服务工作站基准：`193` 个工具合计 `99,331` → `387` tok/轮，降幅 `99.6%`）。把 `postgres-mcp` 并入统一折叠总线后，这 `8` 个工具的边际冷启动税直接归零。

---

## 第二层拆解：PostgreSQL MCP 会话真正的烧钱黑洞

当 Agent 开始排查一条慢 SQL 时，**第二层（`tools/call` 返回体）** 才会瞬间放大上下文消耗：

1. **`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 嵌套执行树**：一旦开启 `analyze: true` 分析多表连接或复杂子查询，PostgreSQL 返回的 JSON 执行计划包含多层 `Plans` 子节点、共享缓存命中块数、排序方法与过滤条件文本。一个 15 节点的复杂计划动辄 `6KB–25KB`，且会随每轮追问在对话历史里反复重播。
2. **`get_top_queries` 拉回未截断的 ORM 巨型 SQL**：生产环境 ORM（Prisma、Drizzle、SQLAlchemy 等）生成的 SQL 常带有七八十个列投影和超长 `IN (...)` 参数列表。若一次拉取 Top 20 慢查询，原始 SQL 字符串与 I/O 统计会把上下文迅速撑爆。
3. **大库下的 `list_objects` 与 `get_object_details`**：在包含数百张业务表与历史分区的 `public` 模式下全量调用 `list_objects`，或读取近百列宽表及十几个部分索引、外键约束时，单次返回就是密集的冗余 JSON 字典。

### 可落地的 PostgreSQL 防膨胀清单
- **严格限制 `get_top_queries` 的 `limit`**：优先设为 `3–5`，先定位前几条核心热点，不要动辄拉 20 条。
- **先跑估算计划再跑真实执行**：对高耗时 SQL 先将 `explain_query` 的 `analyze` 设为 `false`，结合 `hypothetical_indexes` 验证索引命中，再决定是否采集真实 `ANALYZE` 统计。
- **给 `list_objects` 传入精确 `schema_name` 与 `object_type`**：避免把全库视图、序列和无关分区一次性拉进对话。
- **在传输层加硬护栏**：配合 `hardfence mcp-diet` 的 `>16KB` 超长返回截断护栏防止失控爆窗；如果业务需要无损保留长列清单与统计数组，可在下游叠加 `Terse`。

---

## 6 套主流 MCP 省 Token 方案对比（PostgreSQL 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API 与 Claude Code | 无法跨 Cursor / Codex / Antigravity 复用，也不压返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 省 **70%–97%** Schema | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用（任意 MCP 客户端） | 偏重单点代理压缩，无离线会话账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | BM25 按需大幅削减初始集 | 编译态 Go 守护进程 + Web UI | 通用 | 独立后台进程对单人本地数据库调试偏重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用（集中管理） | 依赖重型容器栈，同一工作区内不做单轮自动折叠 |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；列表类省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用（可与第一层代理叠加） | **不压缩初始 Schema**，需与折叠类工具组合 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | 本服 **69.9%**（`1,286 → 387`）；5 服务基准 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（无 Web UI / 远程 HTTP 与 OAuth），`>16KB` 走截断而非 Terse 无损压缩 |

### 客观优劣与边界说明
- **Anthropic Tool Search（`defer_loading`）**：纯 Claude Code / Anthropic API 用户最省心，零额外进程即可保留缓存前缀；但跨端切换到 Cursor 或 Antigravity 时不生效，且管不住第二层慢查询返回体。
- **Atlassian `mcp-compressor`**：如果团队需要同时代理本地 `stdio` 数据库和远程 Streamable HTTP / OAuth 企业 MCP，它的 Rust 内核与可选 `--shrinkfit`（超出 20,000 字符截断）非常实用；短板是存在编译/原生绑定依赖，且不提供跨会话 Token 消耗尸检。
- **`mcpproxy-go`**：适合将 `postgres-mcp` 与第三方社区 MCP 混装、且重视 Tool Poisoning Attack（TPA）投毒隔离与 SARIF 扫描的安全敏感团队；个人本地开发时守护进程略重。
- **MetaMCP**：擅长在 Web GUI 中把「数据库排障」与「前端/设计」隔离开，减少跨场景误挂载；但需要运行 Docker/Node.js 与数据库底座，且单工作区内部不会自动按轮折叠。
- **Terse**：面对 `get_top_queries`、`list_objects` 返回的大批量同构 JSON 行数组时效果极佳，通过 `__terse_table__` 与 `__terse_dict__` 无损压缩 40%–80%+；它与第一层折叠方案完全互补。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依赖、AST 审计零联网，能把整个 `stdio` 工具栈统一压平至固定 `387` tok/轮。**必须坦诚交代的短板**：当前仅支持本地 `stdio` 传输（无 Web UI、不支持远程 HTTP/OAuth），硬性依赖 Python `3.11+`，且超长返回体采用 `>16KB` 分页提示截断而非 Terse 风格的 JSON 无损重编码。

---

## 60 秒本地自测与配置建议

在决定是否启用代理之前，先用两条只读离线命令算清你的真实账单分布：

```bash
# 1. 零联网扫描本地 MCP 冷启动 Schema 占用
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话账单（区分 Schema 前缀膨胀与 Layer 2 返回体膨胀）
uvx hardfence autopsy --days 7
```

- **仅单挂 `postgres-mcp`（1,286 tok）**：是否折叠属于可选项（省 `899` tok/轮），更优先把精力放在控制 `get_top_queries` 的 `limit` 和 `EXPLAIN` 采样粒度上。
- **与其它重型 MCP 混挂**：建议直接用 `hardfence mcp-diet`（或 `mcp-compressor` / `defer_loading`）把 [MongoDB MCP](./mongodb.md)、[Redis MCP](./redis.md)、[Supabase MCP](./supabase.md) 与 `postgres-mcp` 一起折进 `387` tok/轮微内核。

---

## 常见问题解答（FAQ）

### 1. `crystaldba/postgres-mcp` 只有 1,286 Token，还有必要放进 `mcp-diet` 吗？
如果工作区只挂它一个服务，单服折叠省 `69.9%`（`899` tok/轮），收益有限；但在真实多服务 `.mcp.json` 里，它往往和 Redis、Supabase、浏览器或云基建 MCP 同时开启。放进 `hardfence mcp-diet` 后，这 `8` 个诊断工具可免费摊薄在同一个 `387` tok 微内核内，不额外增加每轮前缀税。

### 2. 为什么 `explain_query`（351 tok）比其他 PostgreSQL 工具更重？
因为它的 `inputSchema` 占了 `300` Token，专门定义了 `sql`、`analyze` 以及面向 HypoPG 扩展的 `hypothetical_indexes` 结构化数组，让模型能先验证虚拟索引再改动真实库。

### 3. 它和早期的 `@modelcontextprotocol/server-postgres` 有什么区别？
Anthropic 归档版只暴露一个 `query` 工具（`42` raw tokens），所有目录探测、慢查询统计和执行计划都得靠模型手写 `pg_catalog` SQL；`crystaldba/postgres-mcp` 用 `1,286` Token 提供了开箱即用的索引顾问与健康检查，结构化可靠性高得多。

### 4. 使用 PostgreSQL MCP 时最容易被忽略的翻车点是什么？
不是第一层 `1,286` Token，而是第二层 `tools/call`：在几百张表的大库里无过滤运行 `list_objects`，或对复杂多表连接 SQL 直接运行 `explain_query(analyze=true)`，一次返回几十 KB JSON 并随后续对话不断重播。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [MySQL MCP 评测](./mysql.md)
- [SQLite MCP 评测](./sqlite.md)
- [Supabase MCP 评测](./supabase.md)
