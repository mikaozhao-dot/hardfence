# Redis MCP（`redis/mcp-redis`）Token 消耗实查评测：54 个工具与 57.2% 冗长文档字符串的代价

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

Redis 协议本身以短平快著称，但一旦接上官方 [`redis/mcp-redis`](https://github.com/redis/mcp-redis)，许多工程师都会意外发现它第 1 轮就吞掉 **`8,328` raw tokens**。原因在于它没有采用单一命令透传设计，而是按数据结构逐个拆出了 **`54` 个独立工具**。

从 `src/tools/*.py` 逐一提取完整 Schema 后可以看到极具代表性的膨胀结构：**全服 `57.2%` 的体积（`4,767 / 8,328` tok）来自 `description` 里的冗长英文说明与警告段落**，而真正的参数结构 `inputSchema` 只占 `2,566` tokens。使用 `hardfence mcp-diet` 折叠可把这 `54` 个工具压至 **`387` tok/轮（降幅 `95.4%`）**，同时靠 `>16KB` 截断护栏防住 `scan_all_keys`、`hgetall` 和浮点向量数组泄洪。

---

## 基准数据与溯源边界

| 指标项 | 实查数值 | 说明 |
| :--- | :--- | :--- |
| **评测目标** | `Redis MCP (redis/mcp-redis)` | Redis 官方 Python MCP，覆盖 8 类数据结构与向量检索（`src/tools/*.py`） |
| **数据来源** | **公开仓库实查估算** | 提取自 [`redis/mcp-redis`](https://github.com/redis/mcp-redis)（提交 `31b33bf82fef14bdd7121c08f75832d0b8d003d6`） |
| **注册工具数** | **54 个** | 覆盖 Hashes、JSON、Lists、Sets、Sorted Sets、Streams、Pub/Sub、向量与混合检索等 |
| **原始 `tools/list` 开销** | **8,328 tok/轮** | `description` 占 `4,767` tok（**57.2%**），`inputSchema` 占 `2,566` tok（均耗 `154` tok） |
| **Schema 精简后** | **4,262 tok/轮** | `minify_tool_schema()` 剥离长篇文档后立降 `-48.8%` |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | **节省 95.4%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀画像标签** | `Verbose prose`、`Deep schemas`、`Tool sprawl` | 54 个工具单独挂载即已突破 Cursor 的 40 工具上限 |

---

## 第一层拆解：按数据结构拆出 54 个工具与 57.2% 散文注释

`redis/mcp-redis` 为每一种 Redis 操作都注册了独立工具——哈希（`hset`、`hget`、`hdel`、`hgetall`、`hexists`）、JSON（`json_set`、`json_get`、`json_del`）、列表（`lpush`、`rpush`、`lpop`、`rpop`、`lrange`、`llen`、`lrem`）、集合与有序集合（`sadd`、`smembers`、`zadd`、`zrange`）、消息流（`xadd`、`xrange`、`xgroup_create`、`xreadgroup`、`xack`）、发布订阅以及 Redis 8 向量/混合检索，使得工具总数与文档注释双双膨胀：

| 工具名称 | 原始 Token | 精简后 Token | 描述 / `inputSchema` 占比 | 体积成因拆解 |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | 描述 `440` / Schema `62` | 围绕仅 3 个简单参数（`pattern`、`count`、`cursor`）写了 `440` tok 的使用警告与示例 |
| `hybrid_search` | **518** | 173 | 描述 `360` / Schema `132` | `360` tok 长文档 + 6 个混合检索参数（`query_vector`、`filter_expression`、`return_fields` 等，深度 6） |
| `create_vector_index_hash` | **351** | 130 | 描述 `236` / Schema `91` | `236` tok 文档说明 + 5 个向量索引建表参数（维度与距离度量） |
| `search_redis_documents` | **341** | 73 | 描述 `288` / Schema `28` | 仅含 1 个 `question` 字符串参数，却塞了 `288` tok 的 RediSearch 语法教程 |
| `vector_search_hash` | **288** | 165 | 描述 `152` / Schema `115` | 哈希向量近邻检索参数群（深度 6，含 `query_vector` 与 `return_fields`） |

这组数字背后有三个很直接的工程判断：
1. **单服即突破 Cursor 40 工具上限**：`54` 个工具直接裸挂进 Cursor 就会超过客户端 40 工具提示阈值，混挂其它服务更会直接触发截断或降智。
2. **仅做精简可砍近半，折叠才能砍掉 95.4%**：以 `scan_keys` 为例，精简后直接从 `530` 暴降到 `103` tok；但即使全服精简到 `4,262` tok，依然背着 54 个工具名占位，必须靠折叠（`8,328 → 387`）才算彻底压平。
3. **相似向量工具的注意力干扰**：`hybrid_search`、`vector_search_hash` 与 `search_redis_documents` 参数高度相似，全量平铺容易让模型在多轮对话中选错入参。

---

## 第二层拆解：`scan_all_keys`、`hgetall` 与向量浮点数组泄洪

把第一层压平之后，Redis 的 **第二层（`tools/call` 返回体）** 仍有三大高危出血点：

1. **`scan_all_keys` 与无界 `scan_keys`**：在包含数万个缓存 Key 的测试或预发环境里，传出通配符 `*` 扫描，会把成千上万个 Key 名称直接倒进历史记录。
2. **`hgetall`、`lrange`、`xrange` 与 `json_get`**：读取大哈希表、未截断 Stream 流或嵌套 RedisJSON 文档时，单次调用就会吐出数十 KB 甚至上 MB 的原始数据。
3. **向量检索漏传 `return_fields` 返回完整浮点数组**：调用 `vector_search_hash` 或 `hybrid_search` 时若未限定 `return_fields`，Redis 默认会把存进去的 `vector_field`（动辄每条 1,536 维浮点数 `[0.0124, -0.0491, ...]`）一并返回，几条召回就能直接烧掉上万 Token。

### 可落地的 Redis 防膨胀清单
- **向量查询必传 `return_fields`**：只取主键与短文本字段，明确排除向量嵌入列。
- **用分页 `scan_keys` 替代 `scan_all_keys`**：收窄 `pattern` 前缀（如 `session:user:*`），并将 `count` 控制在 `20–50`。
- **用精准读替代全量读**：优先 `hget` 替代 `hgetall`，为 `lrange`/`xrange` 设定严格的起止区间与条目上限。
- **保留传输层 `>16KB` 防呆护栏**：借助 `mcp-diet` 的 `16KB` 硬截断防止全量 Key 列表或浮点数组炸穿上下文；若需完整保留长哈希/列表数组，可叠加 `Terse` 无损压缩。

---

## 6 套主流 MCP 省 Token 方案对比（Redis 场景视角）

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API 与 Claude Code | 不跨 Cursor / Codex / Antigravity，不防向量返回炸弹 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层：Schema | 省 **70%–97%** Schema（`--shrinkfit` >20k 字符） | Rust 核心 + Python / TS / CLI（支持 `stdio` / HTTP / OAuth） | 通用 | 需原生绑定依赖，不具备离线账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + 防投毒隔离 | 第一层：Schema + 安全 | BM25 按需大幅削减 54 工具初始集 | 编译态 Go 守护进程 + Web UI | 通用 | 后台常驻守护进程对单机开发略重 |
| **MetaMCP** | 可视化网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于工作区拆分粒度 | Docker + Node.js + 后端数据库 + Web GUI | 通用 | 同一工作区内部不对 54 个 Redis 工具做自动折叠 |
| **Terse** | 无损结构化编码压缩返回体 | **第二层：返回体** | GitHub JSON 实测省 **59.1%**；列表类省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 通用（可与折叠代理叠加） | **不压缩第一层 `8,328` tok Schema** |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者项目)* | `<0.2ms` 本地 BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长截断 + 审计 | 本服 **95.4%**（`8,328 → 387`）；5 服务 193 工具基准 **99.6%**（`99,331 → 387`） | Python 3.11+ 标准库（0 外部依赖，0 联网） | 通用（标准 `stdio`） | 仅支持 `stdio`（无 Web UI / 远程 HTTP 与 OAuth），`>16KB` 走截断而非 Terse 无损压缩 |

### 客观优劣与边界说明
- **Anthropic Tool Search（`defer_loading`）**：在 Claude Code 中零代理即可砍掉约 `85%` 初始 Schema，适合纯 Claude 栈；但无法解决跨客户端问题，也拦截不了漏传 `return_fields` 引发的向量返回泄洪。
- **Atlassian `mcp-compressor`**：对于 `redis/mcp-redis` 这类文档占比高达 `57.2%` 的服务压缩率极高，且支持远程 Streamable HTTP / OAuth；短板在于需原生编译绑定的依赖包，且缺少离线会话账单尸检。
- **`mcpproxy-go`**：适合既想解决 Redis 超出 40 工具上限、又需要对社区开源工具做 TPA 防投毒与 SARIF 安全审查的团队；单人开发需权衡 Go 守护进程运维成本。
- **MetaMCP**：适合把 Redis 放进独立的「缓存排障工作区」，避免写前端时背着 54 个工具；但工作区内仍建议搭配折叠代理。
- **Terse**：当高频读取 `xrange` 流或 `json_get` 大对象数组时，Terse 能用 `__terse_table__` 无损砍掉 `40%–80%+` 第二层体积，和第一层折叠代理完全互补。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零依赖把 `54` 个 Redis 工具直接压平到 `387` tok/轮（`-95.4%`），并以 `16KB` 截断挡住失控的 `scan_all_keys`。**必须坦诚交代的短板**：当前仅支持本地 `stdio` 传输（无 Web UI、不支持远程 HTTP/OAuth），要求 Python `3.11+`，且超长返回采用 `>16KB` 分页提示截断而非 Terse 风格的 JSON 无损压缩。

---

## 60 秒本地自测与配置建议

```bash
# 1. 零联网核查 Redis 与同机其它 MCP 的冷启动占用
uvx hardfence mcp-audit

# 2. 复盘最近 7 天会话消耗，定位是否因向量/Key 扫描拖爆上下文
uvx hardfence autopsy --days 7
```

- **第一层必折**：把 `redis/mcp-redis`（`54` 工具 / `8,328` tok）放入 `hardfence mcp-diet`（`387` tok/轮）或 `mcp-compressor`，避开 Cursor 40 工具限制并消除 4,767 tok 冗长注释税。
- **第二层防泄洪**：向量检索必带 `return_fields`，键扫描用 `scan_keys` 加前缀与 `count`，并保留 `16KB` 截断护栏。

---

## 常见问题解答（FAQ）

### 1. 为什么 Redis MCP 的 Schema 高达 8,328 Token？
`redis/mcp-redis` 没有用通用命令行工具，而是按 Hashes、JSON、Lists、Sets、Sorted Sets、Streams、Pub/Sub 和向量检索拆出 **`54` 个细粒度工具**，且其中 **`4,767` Token（`57.2%`）都是大段英文 docstring 说明**（例如 `scan_keys` 单个工具描述就占了 `440` tok）。

### 2. 裸挂 `redis/mcp-redis` 会触发客户端工具数上限吗？
会。`54` 个工具本身就超过了 Cursor 的 40 工具限制；一旦再搭 [PostgreSQL MCP](./postgresql.md) 或 [MongoDB MCP](./mongodb.md)，很容易在客户端出现工具被静默隐藏或严重分散模型注意力的问题。

### 3. 为什么向量检索特别容易在第二层烧穿上下文？
因为 `vector_search_hash` 与 `hybrid_search` 若不传 `return_fields`，会把整条文档里的浮点嵌入向量数组（上千维数字）一并返给模型，单次就能吃掉数万 Token。

### 4. 只靠 Schema 精简（`8,328 → 4,262`）够用吗？
精简剥离文档后虽能砍掉近一半（`-48.8%`），但仍留有 54 个工具定义和 `4,262` tok 前缀负担；通过 `mcp-diet` 折叠至 `387` tok/轮（`95.4%` 降幅），才能同时解决 Token 税与 40 工具上限问题。

---

## 相关评测延伸
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 评测](./postgresql.md)
- [MongoDB MCP 评测](./mongodb.md)
- [Supabase MCP 评测](./supabase.md)
