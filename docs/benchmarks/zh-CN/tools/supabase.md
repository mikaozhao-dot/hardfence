# Supabase MCP（`@supabase/mcp-server-supabase`）Token 消耗本机实测：7 大业务域、562 Token 教程与 12.6% 注解税

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

官方 `@supabase/mcp-server-supabase@latest` 绝不只是一个 PostgreSQL 壳。本机通过 `stdio` 探针真实拉取工具列表后，发现它一口气暴露了 **`37` 个工具，横跨 7 个完全不同的业务域**——组织与计费、Postgres SQL 与迁移、ClickHouse 日志分析（`query_logs`）、GraphQL 文档检索（`search_docs`）、边缘函数（Edge Functions）、类 Git 数据库分支（Branching）以及分析型 Notebook，每轮冷启动开销高达 **`10,500` raw tokens**。

拆解这批本机实测数据可以看到**三重叠加的膨胀成因**：支持多单元格 `oneOf` 语法树的 `create_notebook`（单工具 `1,414` tok）、总重 `3,397` tok 的内嵌教程型文档字符串（`search_docs` 单独塞了 `562` tok 的 GraphQL 语法课），以及铺满 37 个工具、占比高达 **`12.6%`（`1,319` tok）的 MCP `annotations` 元数据**。通过 `hardfence mcp-diet` 折叠可将第一层从 **`10,500` 压至 `387` tok/轮（降幅 `96.3%`）**，再结合原生 `--features` 参数即可从源头裁掉闲置域。

---

## 基准数据与溯源边界

| 指标项 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `Supabase MCP (@supabase/mcp-server-supabase)` | 官方全功能 7 域 MCP Server |
| **数据来源** | **本机实测** | 本地 `stdio` 探针实测：`npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **注册工具数** | **37 个** | 覆盖组织/计费、SQL/迁移、ClickHouse 日志、文档检索、边缘函数、分支与 Notebook |
| **原始 `tools/list` 开销** | **10,500 tok/轮** | `description` `3,397` tok + `inputSchema` `4,967` tok + **`annotations` `1,319` tok（12.6%）**（均耗 `284` tok） |
| **Schema 精简后** | **5,215 tok/轮** | `minify_tool_schema()` 剥离 `annotations` 与长教程后降幅 `-50.3%` |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | **节省 96.3%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀画像标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 同时具备 `oneOf` 深树、562-tok 内嵌教程与 12.6% 注解噪声 |

---

## 第一层拆解：7 大业务域里的三重膨胀源

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1,414** | 1,156 | 描述 `200` / Schema `1,156` | **40 个属性**、**7 组枚举（18 值）**、`oneOf` 多单元格（SQL / Markdown / 图表）嵌套树（JSON 深度 15） |
| `query_logs` | **808** | 410 | 描述 `203` / Schema `549` | ClickHouse 统一日志表结构指南与起止时间戳、SQL 查询参数 |
| `run_notebook` | **712** | 185 | 描述 `479` / Schema `176` | **`479` Token 长文档字符串**，详细约定多单元格执行状态规则 |
| `search_docs` | **685** | 81 | 描述 `562` / Schema `66` | 围绕唯一一个 `graphql_query` 字符串参数，硬塞了 **`562` Token GraphQL 教程**（精简立降 `88.2%`） |
| `deploy_edge_function` | **560** | 269 | 描述 `141` / Schema `353` | 多文件数组 `files[]` 上传结构、`entrypoint_path`、`import_map_path` 与 JWT 校验开关（深度 6） |

实测结果暴露了三个极具对比价值的事实：
1. **`search_docs` 与 `run_notebook` 是典型的文本教程膨胀**：仅这两项 `description` 就占 `1,041` tok，精简剥离教程后 `search_docs` 直接从 `685` 跌到 `81` tok。
2. **`create_notebook` 则是硬结构深树**：和 [MongoDB MCP](./mongodb.md) 一样，它的 `40` 属性 `oneOf` 单元格结构在精简后依然重达 `1,156` tok，必须靠折叠解决。
3. **光是 `annotations` 就比一整个 [PostgreSQL MCP](./postgresql.md) 还重**：37 个工具上的 `readOnlyHint`、`destructiveHint` 等标注合计 **`1,319` tok（`12.6%`）**，已经超过了 `postgres-mcp` 全服的 `1,286` tok。放在多服务环境里（对照 5 服务工作站基准：`193` 个工具合计 `99,331` → `387` tok/轮，降幅 `99.6%`），折叠是性价比最高的动作。

---

## 第二层拆解：ClickHouse 日志、全库 `.d.ts` 生成与 Notebook 爆窗

压平第一层 `10,500` Token 后，Supabase 的 **第二层（`tools/call` 返回体）** 仍有三大隐患：

1. **`query_logs`（ClickHouse 边缘/鉴权/数据库统一日志）**：如果不严格限制 `iso_timestamp_start`、`iso_timestamp_end` 和 SQL `LIMIT`，一条日志查询会把大量请求头、UA 与 JWT 元数据 JSON 塞爆历史上下文。
2. **`generate_typescript_types`**：在 60 张表的生产库上生成全库 TypeScript 类型文件，会把数万字节的 `.d.ts` 接口定义整段写进对话消息并逐轮重播。
3. **无过滤的 `list_tables` 与 `run_notebook`**：`list_tables` 若不限定 `schemas` 且开启 `verbose`，会连 `auth`、`storage` 内部表一并吐出；`run_notebook` 单次最多可打包 50 个单元格输出。

### 可落地的 Supabase 防膨胀清单
- **先用 `--features` 与 `--read-only` 原生裁剪**：如果当前只跑数据库查询与查文档，启动时传入 `--features database,docs --read-only`，直接不加载 Notebook、分支与边缘函数域。
- **`query_logs` 必加双时间边界与 `LIMIT 20`**：绝不跨天无限制扫日志。
- **`list_tables` 显式指定 `schemas: ["public"]`**：除非调试鉴权或存储触发器，避免顺带拉出底层系统表。
- **第二层防呆与无损压缩**：`hardfence mcp-diet` 的 `>16KB` 截断护栏能防止全库 `.d.ts` 或 ClickHouse 日志炸穿窗口；若经常拉取规整的日志/SQL 结果数组，可叠加 `Terse` 无损压平重复键名。

---

## 6 套主流 MCP 省 Token 方案对比（Supabase 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API 与 Claude Code | 无法跨 Cursor / Codex / Antigravity，不管日志大返回 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 省 **70%–97%** Schema（`--shrinkfit` >20k 字符） | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用 | 需原生绑定依赖，无离线账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | BM25 按需大幅削减 37 工具初始集 | 编译态 Go 守护进程 + Web UI | 通用 | 后台 Go 守护进程对轻量全栈开发略重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用 | 切入 Supabase 工作区后仍全量加载 `10,500` tok |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；数组省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用（可与折叠代理叠加） | **不压缩第一层 `10,500` tok Schema** |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | 本服 **96.3%**（`10,500 → 387`）；5 服务基准 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（远程托管版 HTTP Supabase 需换代理），`>16KB` 走截断而非 Terse 无损压缩 |

### 客观优劣与边界说明
- **Anthropic Tool Search（`defer_loading`）**：纯 Claude 用户免代理立省约 85%，但跨客户端无效，也拦不住 `generate_typescript_types` 的长文本返回。
- **Atlassian `mcp-compressor`**：如果团队连的是 Supabase 官方远程 HTTP/OAuth 托管端点而非本地 `stdio`，`mcp-compressor` 配合 `--shrinkfit` 非常适合；短板是有编译绑定依赖且缺乏会话尸检。
- **`mcpproxy-go`**：支持本地与远程端点的 BM25 发现及 TPA 防投毒，适合企业级多云栈，但需维护 Go 常驻守护进程。
- **MetaMCP**：适合把 Supabase 放进独立的「后端运维工作区」，写前端 UI 时零开销；但在该工作区内仍需叠加折叠策略。
- **Terse**：对 `query_logs` 与 `execute_sql` 返回的大量同构行对象能通过 `__terse_table__` 无损压缩 40%–80%+，前提是先用第一层工具砍掉那 `10,500` tok。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零依赖把本地 `37` 个 Supabase 工具直接压进 `387` tok/轮（`-96.3%`），并用 `16KB` 截断兜底。**必须坦诚交代的短板**：`hardfence` 目前仅支持本地 `stdio` 传输（无 Web UI，不支持远程 HTTP/OAuth 托管版 Supabase 端点），硬性要求 Python `3.11+`，且超长返回采用 `>16KB` 分页提示截断而非 Terse 风格的 JSON 无损压缩。

---

## 60 秒本地自测与配置建议

```bash
# 1. 零联网扫描本地 Supabase 与同机其它 MCP 的实际 Schema 体积
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话消耗，定位是否被 query_logs 或 .d.ts 拖垮
uvx hardfence autopsy --days 7
```

- **先裁剪再折叠**：给 `@supabase/mcp-server-supabase` 加上 `--features database,docs` 砍掉闲置域，再用 `hardfence mcp-diet` 把剩余服务与 `annotations` 统一折到 `387` tok/轮（最多省 `96.3%`）。
- **管住第二层返还**：`query_logs` 必限时间戳和 `LIMIT`，并尽量把 `.d.ts` 生成放到终端 CLI 里做而不是直接打进对话历史。

---

## 常见问题解答（FAQ）

### 1. 同样接 Postgres，为什么 Supabase MCP 要 10,500 Token，是 `postgres-mcp` 的 8 倍？
[PostgreSQL MCP](./postgresql.md)（`1,286` tok）只专注 `8` 个 DBA 诊断工具；而 `@supabase/mcp-server-supabase` 横跨 **7 大域共 `37` 个工具**，光 `create_notebook`（`1,414` tok）、`search_docs` 里的 `562`-tok GraphQL 教程与全服 `1,319` tok 的 `annotations` 就拉开了数量级差距。

### 2. 不装任何代理能给 Supabase MCP 减负吗？
可以减一部分：利用官方 `--features`（比如仅开 `database,docs`）和 `--read-only` 能直接关闭 Notebook、分支与边缘函数域；但剩余工具的 `annotations` 和长文档仍建议配合 `hardfence mcp-diet`（`387` tok/轮）或 `defer_loading` 进一步压平。

### 3. 如果连的是 Supabase 托管的远程 HTTP MCP 端点，`mcp-diet` 还能用吗？
不能直接代理远程 HTTP 端点——`hardfence mcp-diet` 目前仅支持本地 `stdio`（例如 `npx -y @supabase/mcp-server-supabase`）。若必须走远程 Streamable HTTP / OAuth，请选用 **Atlassian `mcp-compressor`** 或 **`mcpproxy-go`**。

### 4. Supabase 会话里最容易踩的第二层大坑是什么？
无时间范围、无 `LIMIT` 的 ClickHouse `query_logs` 查询，以及在多表生产库上直接调用 `generate_typescript_types` 把整份 `.d.ts` 塞进上下文历史反复重播。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 评测](./postgresql.md)
- [Redis MCP 评测](./redis.md)
- [MongoDB MCP 评测](./mongodb.md)
