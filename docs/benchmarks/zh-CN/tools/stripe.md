# Stripe MCP（`@stripe/mcp@0.2.5`）Token 消耗实测：22 个支付工具为什么每轮烧掉 6,357 Token，如何直降 93.9%？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（仅支持本地 `stdio`、要求 Python `3.11+`、对超 `16KB` 返回体执行硬截断且无 Web UI 或远程 HTTP 代理），并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

把 AI 编程或财务运维 Agent 接入 Stripe MCP，确实能让查客户、对账单、改订阅和处理争议单变得立等可取；但很多团队在账单监控里很快会发现冷启动开销并不低。在工作站对 `@stripe/mcp@0.2.5 --tools=all` 进行 **本机实测** 后，仅 **22 个工具**每轮对话就会固定注入 **6,357 Token**（单工具平均 **289 Token**）。经过 `hardfence mcp-diet` 折叠后，该前缀税可压低至 **387 Token/轮**（降幅 **93.9%**）。

更值得工程团队注意的版本分水岭是：`@stripe/mcp@0.2.5` 是该官方包**最后一个本地 `stdio` 版本**；从 `@stripe/mcp@0.3.x` 开始，Stripe 将工具定义迁至托管远程端点 `https://mcp.stripe.com`，这直接决定了你的代理选型路线。

---

## 数据来源与核心实测指标

| 指标项 | 实测数值 | 口径与证据说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | 基于 `mcp_probe.probe_server` 抓取本地 `stdio` 握手返回的完整 `tools/list` |
| **实测命令** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | 按统一公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算 |
| **注册工具总数** | `22` 个 | `@stripe/mcp@0.2.5` 在 `--tools=all` 下的全量支付与文档工具 |
| **原始冷启动 Schema** | `6,357` tok/轮 | 顶层 `description` 占 `1,796`、`inputSchema` 占 `2,970`、`annotations`/`execution` 占 `1,591` |
| **单工具平均体积** | `289` tok | 受参数文档双写与全量元数据拖累，高于常规轻量 REST 工具 |
| **最小化压缩后体积** | `3,031` tok/轮 | 仅剥离冗余说明与元数据（`minify_tool_schema()`）即可降 **52.3%** |
| **折叠后微内核开销** | **`387`** tok/轮 | 通过 `mcp_discover` + `mcp_invoke` 折叠后降幅达 **93.9%** |
| **核心膨胀标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 参数说明正反双写 + 全量挂载 `annotations` 与 `execution` 键 |

---

## 第一层账单拆解：为什么 22 个 Stripe 工具能占到 6,357 Token？

与动辄上百个端点的 OpenAPI 自动转换器不同，`@stripe/mcp@0.2.5` 只注册了 `22` 个核心支付与文档查询工具，但它的第一层 `tools/list` 仍达到 `6,357` Token，底层原因集中在三个具体设计特征：

1. **参数说明“双写”冗余（顶层描述合计 `1,796` Token）**：每个工具的顶层 `description` 都用自然语言逐条列举了全部入参和类型（例如在 `create_coupon` 中顶层说明达 665 字符），紧接着在 `inputSchema.properties[*].description` 里又完整重复一遍（`create_coupon` 参数描述再占 643 字符）；`update_subscription` 的顶层说明更是长达 885 字符。
2. **`annotations` 与 `execution` 元数据净占 25.0%（`1,591` Token）**：全部 `22` 个工具都附带了 MCP `annotations`（`readOnlyHint` 等提示字段）以及 `execution` 块。这两项非入参元数据合计吞掉 `1,591` Token，占去整套服务器四分之一的冷启动税。
3. **订阅多层嵌套与状态枚举（`Deep schemas`、`Redundant enums`）**：`update_subscription` 的 JSON Schema 嵌套深度达 `6` 层（深入到 `items.items.properties.id.type`）并内置 4 值 `proration_behavior` 枚举；`list_subscriptions` 含 8 值 `status` 枚举；`search_stripe_documentation` 也带有 8 值文档分类枚举。

### `@stripe/mcp@0.2.5` 体积 Top 5 重型工具

| 工具名称 | 原始 Token | 最小化压缩后 Token | 主要膨胀成因 |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | 顶层说明（665 字符）与字段描述（643 字符）逐参双写 + 折扣校验字段 |
| `update_subscription` | `599` | `239` | 885 字符长描述 + 6 层嵌套 `items` 结构 + `proration_behavior` 枚举 |
| `update_dispute` | `570` | `268` | 683 字符顶层说明 + 争议举证嵌套字段 + 完整 `annotations` 块 |
| `list_subscriptions` | `366` | `201` | 8 值订阅状态 `status` 枚举 + 客户与价格过滤参数说明 |
| `list_disputes` | `323` | `159` | 分页游标与 `payment_intent` 过滤说明 + 权限元数据 |

正因为非结构性冗余（双写文档 + 元数据）占比高达一半以上，纯 Schema 精简即可把 `6,357` Token 压到 `3,031` Token（`-52.3%`）；而通过 `mcp-diet` 折叠成双元工具后，每轮固定前缀彻底降至 **387 Token**（`-93.9%`）。若同时还挂载了 [HubSpot MCP](./hubspot.md) 或 [n8n MCP](./n8n.md)，`387` Token 的固定入口可由多套工具共同摊薄。

---

## 第二层风险：`tools/call` 财务对象返回体雪崩

即使把第一层 `tools/list` 压到 387 Token，接入 Stripe 后的第二层运行时返回体膨胀同样致命：

- **多层嵌套财务 JSON（`list_invoices`、`list_payment_intents`、`list_subscriptions`、`list_customers`、`list_disputes`）**：Stripe 的订单、发票与支付意图对象天然带有深层嵌套结构（如 `lines.data[]`、`automatic_tax`、`payment_method_details`、`status_transitions` 与 `metadata`）。一次默认 `limit: 10` 的 `list_invoices` 或 `list_payment_intents` 调用，返回体就极易突破 **16KB–40KB**，随后在每一轮多轮排障对话里反复重播。
- **文档检索缺少条数上限（`search_stripe_documentation`）**：实测 Schema 显示该工具**没有暴露 `limit` 参数**，宽泛提问一次可能灌入多段大篇幅 API 文档块。
- **排障停顿引发 Prompt 缓存击穿**：财务或支付联调时，工程师常常需要暂停 5 分钟以上去 Stripe Dashboard 看日志或本地重放 Webhook，导致前缀缓存 TTL 过期，下一轮提问重新全额计入冷启动前缀与历史大 JSON 重播费用。

### 第二层实操降本建议

1. **严控分页与精确过滤**：调用 `list_invoices`、`list_payment_intents`、`list_subscriptions` 时主动传入 `limit: 5`～`10`，并先用 `customer`、`status` 或 `payment_intent` 过滤。
2. **窄化文档检索问题**：调用 `search_stripe_documentation` 时把 `question` 限定到单一错误码或单个资源对象。
3. **截断兜底与无损压缩二选一**：单人排障可直接依赖 `hardfence mcp-diet` 的 `>16KB` 硬截断保护防止单次列表拉爆上下文；若需在多轮对话里无损保留大批量账单明细表的全部字段，建议在第二层叠加 **Terse** 做结构体去重编码。
4. **区分 0.2.5 本地 `stdio` 与 0.3.x 远程托管**：固定使用 `@stripe/mcp@0.2.5 --tools=all`（或精简 `--tools` 白名单）时，所有本地 `stdio` 代理均可直接包裹；若已升级到托管版 `https://mcp.stripe.com`，则需选择支持远程 HTTP/OAuth 的方案（如 Atlassian `mcp-compressor`、`mcpproxy-go` 或 Anthropic `defer_loading`）。

---

## 6 套主流 MCP 省 Token 方案横向对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 无法跨 Cursor / Codex 复用，也不压缩 `list_invoices` 返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 + HTTP/OAuth | 第一层 + 可选 `--shrinkfit` | 省 **70%–97%** Schema | Rust/Python/TS 原生包 | 通用 | 专注代理压缩，不含本地会话账单尸检与缓存失效分析 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 防投毒 | 第一层 + 安全隔离 | 按需发现大幅降初始体积 | Go 单二进制守护进程 + Web UI | 通用 | 个人仅接少量支付工具时常驻守护进程偏重 |
| **MetaMCP** | Docker + Web UI 按 Workspace 分组隔离 | 工作区级物理隔离 | 取决于手工分组粒度 | Node.js + Docker + 数据库 | 通用 | 不做单工作区内自动 BM25 折叠，且需维护容器栈 |
| **Terse** | 无损结构化编码（`__terse_table__`） | **第二层：返回体** | 大 JSON 压小 **40%–80%+**（GitHub 实测 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可串联） | **不压缩初始 Schema**，单独使用仍缴 `6,357` Token 前缀税 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** | `<0.2ms` 标准库 BM25 折叠 + `16KB` 截断 + 会话尸检 | 第一层 + 截断 + 审计 | Stripe 降 **93.9%**（`6,357 → 387`）；5 项工作站基准 `193` 工具 `99,331 → 387`（**-99.6%**） | Python `3.11+` 标准库（0 外部依赖） | 通用 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP 代理），超 `16KB` 做硬截断而非无损编码 |

### 对 `hardfence` 在 Stripe 场景下的坦诚边界说明

- **不支持 `0.3.x` 托管 HTTP/OAuth 代理**：`hardfence mcp-diet` 目前仅支持本地 `stdio` 传输、无 Web UI，也不能代理 Stripe 新版托管地址 `https://mcp.stripe.com` 的远程 OAuth 流。如果你已经迁移至远程托管版，请优先选用支持 HTTP/OAuth 的 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **Anthropic `defer_loading`**。
- **Python `3.11+` 与 `16KB` 硬截断取舍**：本机需具备 Python `3.11+`；对于超过 `16KB` 的超长发票列表返回体，它会给出分页提示并硬截断，而不像 **Terse** 那样保留全量明细行。

---

## 60 秒本地自测与落地建议

在修改 `.mcp.json` 之前，先用离线只读命令确认你的 Stripe 与关联工作流到底烧在第一层还是第二层：

```bash
# 1. 离线扫描本地所有 stdio MCP 的冷启动 Schema 体积（0 联网调用）
uvx hardfence mcp-audit

# 2. 回溯过去 7 天会话日志，定位 Prompt 缓存失效与超大工具返回体
uvx hardfence autopsy --days 7
```

- **仅挂载 `@stripe/mcp@0.2.5` 时**：若不需要全部 `22` 个工具，可先通过官方 `--tools` 参数裁剪权限，或用 `mcp-diet` 直接把 `6,357` Token 折叠至 **387 Token**。
- **同时挂载电商与 CRM 矩阵时**：把 `@stripe/mcp@0.2.5`（`6,357` tok）、[Shopify Dev MCP](./shopify.md)（`7,459` tok）与 [HubSpot MCP](./hubspot.md)（`11,753` tok）统一收入同一个 `mcp-diet` 入口，三套共 `25,569` Token 的前缀可直接合并压平为 **387 Token/轮**。

---

## 常见问题解答（FAQ）

### Q1：Stripe MCP 只有 22 个工具，为什么冷启动就要 6,357 Token？
主要源于两点可优化开销：第一，几乎所有工具都在顶层 `description` 与 `inputSchema` 字段描述里把每个参数写了两遍（合计 `1,796 + 2,970` Token）；第二，22 个工具全部附带了 `annotations` 与 `execution` 元数据块，这部分纯元数据就占了 `1,591` Token（25.0%）。

### Q2：`@stripe/mcp@0.2.5` 和 `@stripe/mcp@0.3.x` 在省 Token 方案选择上有什么区别？
`@stripe/mcp@0.2.5` 是最后一个把 22 个工具 Schema 打包在本地 `stdio` 进程里的版本，适合用 `hardfence mcp-diet`、**Terse** 等任意 `stdio` 代理治理；而 `@stripe/mcp@0.3.x` 将工具定义迁至远程 `https://mcp.stripe.com`，需要使用支持远程 Streamable HTTP / OAuth 的 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **Anthropic `defer_loading`**。

### Q3：如果单独只用 Stripe MCP，折叠到 387 Token 还划算吗？
划算。`6,357 → 387` Token 本身就能削减 **93.9%** 的冷启动税；更常见的情况是 Stripe 还会和 [Shopify Dev MCP](./shopify.md) 或 [WordPress MCP](./wordpress.md) 同屏挂载，此时 `387` Token 的微内核成本由多个服务共享摊销，边际成本接近于零。

### Q4：为什么折叠 Schema 后，`list_invoices` 依然很快撑爆上下文？
Schema 折叠只管第一层 `tools/list`；`list_invoices` 与 `list_payment_intents` 单次返回 10 条记录就能带出大量嵌套税务、明细行与元数据 JSON，在后续对话里不断重播。务必配合 `limit: 5` 与精确过滤条件，并开启 `16KB` 截断保护或串联 **Terse** 压缩返回体。

---

## 相关评测与索引导航

- [评测首页（简体中文）](../index.md)
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS 类 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类工具评测：[Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
