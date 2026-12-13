# MySQL MCP（`benborla/mcp-server-mysql`）Token 消耗实查评测：为什么极简单工具独立折叠反呈 `-402.6%` 负收益？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

大多数 MCP Token 评测都在盯着动辄四五十个工具的重型套件，而 [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) 恰好提供了最值钱的反面工程样本：**当上游 MCP 本身已经极度精简时，单独给它套一层 Schema 折叠代理反而会倒贴 Token。**

直接从仓库源码提取定义（`index.ts` 第 51–180 行）可知，`benborla/mcp-server-mysql` 只暴露了 **1 个只读工具** `mysql_query`，每轮原始开销仅 **`77` tokens**。而 `hardfence mcp-diet` 的双元工具微内核本身固定占用 `387` tokens——因此**单独折叠 `mysql` 会让每轮固定开销净增 `+310` tokens（降幅为 `-402.6%`）**。写实测不能只报喜不报忧：这个极简只读服务**严禁单独折叠**，只有在与其它重型服务共同挂载进多服务捆绑包时，才有必要把它顺手并入同一折叠总线。

---

## 基准数据与溯源边界

| 指标项 | 实测 / 提取数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `MySQL MCP (benborla/mcp-server-mysql)` | 单工具只读 SQL 执行器（`index.ts:51-180`） |
| **数据来源** | **公开仓库实查估算** | 提取自 [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql)（提交 `b9c714e182422b9f18437242b80cf003adf1c7ea`） |
| **注册工具数** | **1 个** | `mysql_query`（仅含 `sql` 字符串参数） |
| **原始 `tools/list` 开销** | **77 tok/轮** | `description` 占 `22` tok，`inputSchema` 占 `38` tok（均耗 `77` tok） |
| **Schema 精简后** | **77 tok/轮** | 降幅 `0%`（结构已极简） |
| **单独套 `hardfence mcp-diet`** | **387 tok/轮** | **-402.6%（单挂反增 `+310` tok 负收益！）** |
| **膨胀画像标签** | `Compact`（紧凑型） | 第一层无需单折；真实风险在第二层宽表查询返回体 |

---

## 第一层拆解：单工具 77 Token 为什么是折叠代理的盈亏分水岭？

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | 描述 `22` / Schema `38` | 仅定义 1 个必填 `sql` 字符串属性（深度 3，无枚举） |

所有第一层 Schema 折叠代理都有固定底噪（`mcp-diet` 为 `387` tok，`mcp-compressor` 与 `mcpproxy-go` 同理具备元工具外壳）。这就决定了清晰的数学边界：
- **只挂 `benborla/mcp-server-mysql` 单服**：原始直连只需 `77` tok/轮，单独套 `mcp-diet` 变成 `387` tok/轮——**每轮倒贴 `310` tokens（`-402.6%`）**，还会多出一次 `mcp_discover` 调用往返。**千万不要对单工具小服务单独开折叠。**
- **混挂在多服务 `.mcp.json` 捆绑包内**：当你的工作区同时挂载了 [MongoDB MCP](./mongodb.md)（`34,827` tok）、[Redis MCP](./redis.md)（`8,328` tok）或 5 服务重型工作站栈（`193` 个工具合计 `99,331` → `387` tok/轮，降幅 `99.6%`）时，那 `387` Token 的微内核成本已经由大户摊销完毕。此时把 `mysql_query` 一并纳入同一 BM25 索引，边际冷启动成本为 `0`，在不用 MySQL 的轮次还能顺手省下那 `77` Token。
- **注意不同开源实现的体积差异**：`googleapis/mcp-toolbox` 里的 `mysql.yaml` 定义了 `11` 个强类型 MySQL 工具（含 `execute_sql`、`list_tables` 等），第一层体积与 [PostgreSQL MCP](./postgresql.md)（`1,286` tok）或 [BigQuery MCP](./bigquery.md)（`1,964` tok）同一量级，并不适用这组 `77` Token 的极简假设。

---

## 第二层拆解：极简 MySQL MCP 真正烧钱的地方在 `tools/call`

由于 `benborla/mcp-server-mysql` 把所有查表结构、看索引、拉数据都塞进了唯一一个 `mysql_query` 工具里（Schema 里没有独立的 `describe_table` 或必填 `limit` 字段），**该工具几乎 100% 的 Token 浪费都发生在第二层返回体**：

1. **无约束的 `SELECT *` 全表扫描**：模型在探索阶段经常顺手执行 `SELECT * FROM orders`，一次性把几百行宽表记录全部塞进会话历史，随后每轮对话都会全量重播。
2. **`INFORMATION_SCHEMA.COLUMNS` 冗余元数据风暴**：因为没有专用表结构工具，Agent 习惯执行 `SELECT * FROM INFORMATION_SCHEMA.COLUMNS`，把每列的字符集、排序规则、权限、生成表达式等十几个冗余列全部打印出来，轻易突破十几 KB。
3. **长 JSON 数组键名重复**：返回 50 行记录时，所有列名要在 JSON 里重复出现 50 遍。

### 可落地的 MySQL 防膨胀清单
- **约束元数据查询投影**：在项目规则里要求检索表结构时只查 `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY`，禁止对 `INFORMATION_SCHEMA` 使用 `SELECT *`。
- **强制 `LIMIT` 与列白名单**：任何探索性 `mysql_query` 默认加上 `LIMIT 20` 和明确字段列表。
- **用好第二层护栏**：多服务捆绑时 `mcp-diet` 自带 `>16KB` 截断护栏防爆窗；若单挂运行且经常拉取大批同构结果行，推荐直接叠加 `Terse` 无损压平重复键名。

---

## 6 套主流 MCP 省 Token 方案对比（MySQL 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 大型目录省约 **85%**（77 tok 无需延迟） | **0 额外代理** | 仅限 Claude API 与 Claude Code | 不跨 Cursor / Codex / Antigravity，不压 SQL 返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 大目录省 **70%–97%**（可选 `--shrinkfit`） | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用 | 单包 77 tok 时同样不适合单独开压缩代理 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | 多服合挂时大幅削减初始集 | 编译态 Go 守护进程 + Web UI | 通用 | 独立常驻进程对单个 SQL 工具过重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用 | 仅跑 MySQL 时容器底座维护成本高 |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；行数组省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用 | **纯 MySQL 场景唯一单挂正收益方案**，但不压第一层 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | **单挂 -402.6%**（`77 → 387`）；5 服务合挂 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（无 Web UI / 远程 HTTP 与 OAuth），对 `<387` tok 小服单挂倒贴成本 |

### 客观优劣与边界说明
- **为什么纯 MySQL 场景首推 `Terse`**：`benborla/mcp-server-mysql` 第一层只有 `77` tok，几乎没有压缩空间；**Terse**（`terse-mcp`）在不增加 387-token 折叠外壳的前提下，用 `__terse_table__` 把 `mysql_query` 返回的多行重复键名无损压小 `40%–80%+`，是唯一能单挂跑出正收益的方案。
- **Anthropic Tool Search（`defer_loading`）**：在 Claude Code 里可以把 `mysql_query` 保留在默认常驻集，仅对同机其它大体积 MCP 开启 `defer_loading: true`；跨客户端场景则无法复用。
- **Atlassian `mcp-compressor` 与 `mcpproxy-go`**：与 `mcp-diet` 遵守同一道盈亏平衡线——只在挂载多套重型 `stdio` 或远程 HTTP/OAuth 服务时再把 `mysql` 一并折入。
- **MetaMCP**：适合通过 Web UI 切出一个极净的「纯 SQL 工作区」避免背负无关工具，但引入 Docker + 数据库底座对个人开发略重。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：`uvx hardfence mcp-audit` 能一眼帮你识别出像 `mysql` 这种「低于 `387` tok、不宜单折」的轻量服务。**必须坦诚交代的短板**：`mcp-diet` 当前仅支持本地 `stdio`（无 Web UI、无远程 HTTP/OAuth 代理），要求 Python `3.11+`，单挂 `mysql` 会倒贴 `+310` tok，且超长结果走 `>16KB` 硬截断而非 Terse 无损压缩。

---

## 60 秒本地自测与配置建议

```bash
# 1. 零联网扫出各 MCP 的真实 Schema 体积（确认是否低于 387 tok 盈亏线）
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话账单（排查是否被 SELECT * 返回体拖垮）
uvx hardfence autopsy --days 7
```

- **单挂 `benborla/mcp-server-mysql`（77 tok）**：保持第一层直连不要套折叠壳；如果频繁拉取几十行以上的查询结果，可考虑在前端透明叠加 **Terse**。
- **与重型 MCP 合挂**：将其纳入统一的 `hardfence mcp-diet`（`387` tok/轮）配置中，做到 `0` 边际第一层增量，同时拿到 `16KB` 截断防呆护栏。

---

## 常见问题解答（FAQ）

### 1. 为什么表格里写 `hardfence mcp-diet` 对 `mysql` 的降幅是 `-402.6%`？
因为 `benborla/mcp-server-mysql` 只有 1 个 `mysql_query` 工具、原始仅 `77` tokens，而 `mcp-diet` 的 `mcp_discover` + `mcp_invoke` 微内核固定需要 `387` tokens。如果只包装这一个服务，Token 反而从 `77` 涨到 `387`（多出 `310` tok，即 `-402.6%`）。只有当它和其它大体积 MCP 共享同一个 `387` tok 微内核时才划算。

### 2. 所有 MySQL MCP 都只有 77 Token 吗？
不是。`benborla/mcp-server-mysql` 走的是单工具极简路线；而 `googleapis/mcp-toolbox` 的 `mysql.yaml` 等多工具实现暴露了 `11` 个独立工具，Schema 体积接近 [PostgreSQL MCP](./postgresql.md) 或 [BigQuery MCP](./bigquery.md)。

### 3. 只用一个极简 MySQL MCP 时，哪款工具最能省钱？
**Terse**（`inth3shadows/terse`）。因为在单工具 SQL 服务器里，`100%` 的膨胀都在第二层返回体（重复列名 JSON 数组与 `INFORMATION_SCHEMA` 宽表），Terse 专门压缩这一层而不增加第一层微内核负担。

### 4. 如何防止 AI 调 `mysql_query` 时一口气把整张表扫进上下文？
在项目提示词里强制要求查元数据只投影核心列、业务查询必须带 `LIMIT`；并在多服场景开启 `mcp-diet` 的 `>16KB` 截断护栏或 `mcp-compressor --shrinkfit` 兜底。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 评测](./postgresql.md)
- [SQLite MCP 评测](./sqlite.md)
- [BigQuery MCP 评测](./bigquery.md)
