# SQLite MCP（`jparkerweb/mcp-sqlite`）Token 消耗本机实测与优化指南

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

SQLite 是本地原型开发、桌面应用缓存、测试夹具与轻量数据脚本最常用的嵌入式数据库，因此也是开发者最早接入 Claude Code、Cursor、Codex CLI 或 Antigravity 的数据库 MCP 之一。在本次 `stdio` 实测过程中我们还踩出一个生态兼容性细节：Anthropic 官方早期 Python 包 `mcp-server-sqlite==2025.4.25` 在 Python 3.14 / `mcp` 2.x 环境下会直接报错崩溃（`AttributeError` 提示缺少 `list_resources` 属性），因此当前可稳定运行的活跃 `stdio` 基线是 JS/TS 实现 [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite)（`npx -y mcp-sqlite :memory:`）。

经工作站本地真实拉起 `tools/list` 实测，`jparkerweb/mcp-sqlite` 暴露 **`8` 个工具**，原始开销为 **`962` tok/轮**。用 `hardfence mcp-diet` 折叠可降至 `387` tok/轮（降幅 `59.8%`）；而进一步拆解 Schema 与调用行为会发现，它带有 `7.5%` 的 MCP 2025 `execution` 协议元数据噪声，真正容易爆上下文的则是**第二层 `read_records` 与 `query` 的无分页全表返回**。

---

## 基准数据与溯源边界

| 指标项 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `SQLite MCP (mcp-sqlite)` | 活跃 JS/TS 版 `jparkerweb/mcp-sqlite` |
| **数据来源** | **本机实测** | 本地 `stdio` 探针实测：`npx -y mcp-sqlite :memory:` |
| **注册工具数** | **8 个** | `db_info`、`query`、`list_tables`、`get_table_schema`、`create_record`、`read_records`、`update_records`、`delete_records` |
| **原始 `tools/list` 开销** | **962 tok/轮** | `description` `150` tok + `inputSchema` `577` tok + `execution` 元数据 `72` tok（均耗 `120` tok） |
| **Schema 精简后** | **742 tok/轮** | `minify_tool_schema()` 剥离 `execution` 与冗余词后降幅 `-22.9%` |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | **节省 59.8%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀画像标签** | `Metadata noise`（元数据噪声） | 全服 8 个工具均携带 MCP 2025 `execution` 元数据块，占 `7.5%`（`72` tok） |

---

## 第一层拆解：CRUD 拆分与 `execution` 协议元数据噪声

与单工具极简派 [MySQL MCP](./mysql.md)（仅 `mysql_query`，`77` tok）不同，`jparkerweb/mcp-sqlite` 把结构化增删改查（`create_record`、`read_records`、`update_records`、`delete_records`）和原生 SQL（`query`）、库表自省（`db_info`、`list_tables`、`get_table_schema`）明确拆开：

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | 描述 `15` / Schema `133` | `table`、`data` 更新对象与 `conditions` 条件对象（深度 5） |
| `read_records` | **152** | 124 | 描述 `19` / Schema `103` | `table`、`conditions`、`limit`、`offset` 分页参数（深度 5） |
| `delete_records` | **135** | 108 | 描述 `16` / Schema `89` | `table` 与 `conditions` 条件对象（深度 5） |
| `create_record` | **130** | 103 | 描述 `15` / Schema `86` | `table` 与 `data` 插入对象（深度 5） |
| `query` | **116** | 89 | 描述 `21` / Schema `68` | 参数化 `sql` 与 `values` 数组（深度 5） |
| `get_table_schema` | **95** | 67 | 描述 `20` / Schema `44` | 单参数 `tableName` 表结构查询 |
| `db_info` | **80** | 53 | 描述 `25` / Schema `27` | 无参库路径、文件大小与表数量概览 |
| `list_tables` | **75** | 47 | 描述 `19` / Schema `27` | 无参枚举用户业务表 |

实测 Schema 揭示了两个细节：
1. **MCP 2025 `execution` 字段贡献了 `72` Token 纯协议噪声（占比 `7.5%`）**：8 个工具全部附带相同的 `execution: {"taskSupport": "forbidden"}`（每个约 `9` tok），对模型传参没有任何帮助。剥离这些字段后，精简体积立降 `22.9%`（`962 → 742` tok）。
2. **单服折叠收益中等，合挂收益显著**：单独折叠 `sqlite` 可省 `575` tok/轮（`962 → 387`，降幅 `59.8%`）；但若把它放进多服务 `.mcp.json`（参照 5 服务工作站基准：`193` 个工具合计 `99,331` → `387` tok/轮，降幅 `99.6%`），它能和 [MongoDB MCP](./mongodb.md)、[Redis MCP](./redis.md) 共享同一个 `387` tok 微内核，边际冷启动成本归零。

---

## 第二层拆解：`read_records` 漏传分页与大字段 `TEXT` 炸弹

在本地排障中，SQLite 会话真正把上下文撑爆的原因几乎都在 **第二层（`tools/call` 返回体）**：

1. **漏传 `limit` / `offset` 的 `read_records`**：虽然 `read_records` 定义了 `limit` 和 `offset`，但并非必填。模型一旦直接读表，本地缓存库里的上千行记录会一次性灌入上下文并逐轮重播。
2. **`TEXT` 列里的嵌套 JSON / HTML 快照**：本地 SQLite 经常把抓包 HTML、序列化 JSON 或长日志塞进 `TEXT` 列；一条 `SELECT * FROM events LIMIT 25` 就可能带出 `30KB–100KB` 的转义长文本。
3. **多表库的重复 Schema 探测**：面对 30 张表的应用库，Agent 连续调用 `list_tables` + 十几次 `get_table_schema`，也会平白堆积几十轮冗余元数据。

### 可落地的 SQLite 防膨胀清单
- **查询优先带 `limit` 与列白名单**：调用 `read_records` 必传 `limit: 20`；涉及大 `TEXT` 列时改用 `query` 明确列出需要的标量字段，禁用 `SELECT *`。
- **先测长度再读原文**：对未知日志表先查 `SELECT id, length(payload) FROM events LIMIT 10`，避免盲拉巨型长字段。
- **传输层截断与压缩兜底**：保持 `hardfence mcp-diet` 的 `>16KB` 截断护栏防止单次返回炸穿窗口；如果频繁拉取大批结构一致的轻量行数组，可叠加 `Terse` 无损压平重复键名。

---

## 6 套主流 MCP 省 Token 方案对比（SQLite 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 大型目录初始省约 **85%** | **0 额外代理** | 仅限 Claude API 与 Claude Code | 无法跨 Cursor / Codex / Antigravity，不压查询返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 省 **70%–97%** Schema（`--shrinkfit` >20k 字符） | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用 | 需原生编译绑定依赖，无离线会话尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | BM25 按需大幅削减初始集 | 编译态 Go 守护进程 + Web UI | 通用 | 独立后台进程对轻量本地 SQLite 偏重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用 | 仅管本地 SQLite 时容器与数据库底座过重 |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；行数组省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用（可与折叠代理叠加） | **不折叠第一层 `962` tok Schema** |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | 本服 **59.8%**（`962 → 387`）；5 服务基准 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（无 Web UI / 远程 HTTP 与 OAuth），`>16KB` 走截断而非 Terse 无损压缩 |

### 客观优劣与边界说明
- **Anthropic Tool Search（`defer_loading`）**：纯 Claude 用户无需起本地代理即可按需延迟加载；但换到 Cursor 或 Codex CLI 就会失效，也无法阻止 `read_records` 拉回超大 JSON。
- **Atlassian `mcp-compressor`**：支持 `stdio`、Streamable HTTP 与 OAuth，并通过 `--shrinkfit` 截断超长返回；代价是需要 Rust/PyO3/napi-rs 依赖，不带历史会话账单归因。
- **`mcpproxy-go`**：适合将本地 SQLite 与大量第三方社区 MCP 混装并启用 TPA 防投毒扫描；单人只接本地库时略重。
- **MetaMCP**：擅长用 Web GUI 隔离「本地数据库」与「视频/前端」工作区，但 Docker 容器栈偏重且工作区内不做每轮自动折叠。
- **Terse**：在第二层用 `__terse_table__` 无损压平 `read_records` 与 `query` 的重复列名，能省 `40%–80%+`；但它不会帮你省掉第一层的 `962` tok。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零依赖标准库即可把 `mcp-sqlite` 连同全机其它 `stdio` MCP 统一压进 `387` tok/轮微内核并附带 `16KB` 防爆截断。**必须坦诚交代的短板**：当前仅支持本地 `stdio`（无 Web UI、不支持远程 HTTP/OAuth），硬性要求 Python `3.11+`，且超长返回采用 `>16KB` 分页提示截断而非 Terse 风格的 JSON 无损编解码。

---

## 60 秒本地自测与配置建议

```bash
# 1. 零联网扫出 SQLite 与同机其它 MCP 的真实冷启动 Schema 体积
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话账单（排查是否被无限制 read_records 拖垮）
uvx hardfence autopsy --days 7
```

- **单挂 SQLite（962 tok）**：`mcp-diet` 可直接砍掉 `59.8%` 第一层开销，同时获得 `16KB` 截断保护；别忘了在提示词里约束 `read_records` 必传 `limit`。
- **多服合挂场景**：统一并入 `hardfence mcp-diet`（`387` tok/轮）或 `mcp-compressor`，彻底消除本地工具链的边际冷启动税。

---

## 常见问题解答（FAQ）

### 1. 为什么实测的是 JS/TS 版 `jparkerweb/mcp-sqlite`，而不是 Python 版 `mcp-server-sqlite`？
本机探针实测时，PyPI 发布的 `mcp-server-sqlite==2025.4.25` 在 Python 3.14 + `mcp` 2.x 环境下会因服务端 API 变更直接崩溃；而 `npx -y mcp-sqlite :memory:` 能稳定通过 `stdio` 握手并返回完整 8 个工具定义。

### 2. 画像里的 `Metadata noise`（元数据噪声）具体指什么？
`jparkerweb/mcp-sqlite` 的全部 `8` 个工具都附带了 MCP 2025 规范的 `execution` 元数据块（标记任务不支持异步执行），仅这一项冗余字段就占了 `72` tokens（全服的 `7.5%`）。

### 3. 只有 962 Token，用 `mcp-diet` 折叠值不值得？
单独看可省 `575` tok/轮（`59.8%`）外加 `>16KB` 超长返回截断护栏；更重要的是在多服务 `.mcp.json` 中，它直接白嫖共享 `387` tok 微内核，不占额外前缀额度。

### 4. `read_records` 和 `query` 哪个更容易省第二层 Token？
简单条件分页优先用带明确 `limit`/`offset` 的 `read_records`；只要表里含有长 `TEXT` / JSON 列，就改用 `query` 写明具体列名投影，避免 `SELECT *`。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 评测](./postgresql.md)
- [MySQL MCP 评测](./mysql.md)
- [MongoDB MCP 评测](./mongodb.md)
