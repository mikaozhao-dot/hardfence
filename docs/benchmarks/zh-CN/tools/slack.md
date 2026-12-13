# Slack MCP（`korotovsky/slack-mcp-server`）Token 消耗评测：5,744 tok/轮 Schema 拆账与 6 款省流方案对比

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 专题横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

通过 `korotovsky/slack-mcp-server` 将 Claude Code、Cursor、Codex CLI 或 Antigravity 接入团队 Slack 后，AI 代理可以直接检索故障排查串、汇总未读消息、解析成员列表并回写进度通知，无需在聊天客户端与终端之间来回复制粘贴。

从单服务器体量看，Slack MCP 注册了 **22 个工具**，原始 Schema 体积为 **5,744 tok/轮**，远小于动辄 4 万 Token 的视频或全套办公套件。但一旦与邮箱、CRM、浏览器或代码托管 MCP 并行挂载，这 5,744 Token 仍会在每次新会话冷启动与缓存失效时重复计费；更关键的是，它在 **第二层（`tools/call` 返回体）** 存在极高的未分页消息与附件爆炸风险。

---

## 数据来源与核心指标边界

| 评估维度 | 数值 / 结论 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源** | **公开仓库实查估算** | 基于公开源码定义提取原始工具 Schema，非连接线上工作区实抓 |
| **评测目标仓库** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524`（`pkg/server/server.go`） |
| **注册工具数量** | **22 个** | 覆盖频道列表、消息检索、回复串、未读汇总、表情回应、用户组与附件读取 |
| **原始 Schema 开销（第 1 轮）** | **5,744 tok/轮** | 按 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 确定性估算 |
| **单工具平均体积** | **261 tok/工具** | 主要由参数级说明文本驱动，而非深层 JSON 嵌套 |
| **深度精简后 Schema 体积** | **3,693 tok/轮** | 分层裁剪冗长参数说明后下降 **35.7%** |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮** | 降幅 **93.3%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀诊断标签** | `Verbose prose` | `inputSchema` 占 `4,224` tok（高达全量的 **73.5%**） |

---

## 第一层账单拆解：为什么没有枚举和深层嵌套仍占 5,744 Token？

与常见的 OpenAPI 自动生成型 MCP 不同，`korotovsky/slack-mcp-server` 的结构其实相当克制：全量 22 个工具包含 **0 个枚举（enum）**、**0 个 `anyOf` 联合分支**、**0 个 `annotations` 元数据字段**，78 个参数属性的最大 JSON 嵌套深度也只有 **3 层**（另有 24 个 `default` 默认值）。

真正推高其第一层 Schema 开销的，是**塞在 `inputSchema` 参数描述里的大量语法教学文本**：

- 顶层工具 `description` 总计仅 **1,110 tok**（平均每个工具约 50 tok），整体偏精炼。
- 但 `inputSchema` 内部高达 **4,224 tok（占全服务器 73.5%）**，原因在于作者把频道前缀格式（`#general`）、私信对象语法与日期格式规则直接写进了参数描述。
- 仅 `conversations_search_messages` 这一个工具，就在 12 个过滤参数（`search_query`、`filter_in_channel`、`filter_in_im_or_mpim`、`filter_users_with`、`filter_users_from`、`filter_date_before`、`filter_date_after`、`filter_date_on`、`filter_date_during`、`filter_threads_only`、`cursor`、`limit`）里塞进了 **1,920 个字符** 的参数说明。

### `korotovsky/slack-mcp-server` 最重 Top 5 工具拆解

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 个搜索过滤属性合计携带 1,920 字符语法示例与格式约束 |
| 2 | `conversations_unreads` | **414** | 257 | 多频道未读聚合参数（`include_messages`、`max_channels`、`max_messages_per_channel`） |
| 3 | `conversations_add_message` | **402** | 234 | 频道/线程定位参数与 `payload`、`content_type` 格式说明 |
| 4 | `conversations_replies` | **390** | 246 | 线程时间戳 `thread_ts`、`cursor` 游标与时间范围规则说明 |
| 5 | `channels_list` | **371** | 198 | `channel_types` 逗号拼接枚举规则与分页排序说明 |

如果只做 Schema 文本精简，体积会从 `5,744` 降到 `3,693` tok（`-35.7%`）；而通过 `mcp-diet` 按需折叠，每轮固定上下文税可直接压平至 **387 tok/轮（`-93.3%`）**。

---

## 第二层隐患：为什么聊天协作 MCP 会在会话中段突然爆仓？

对于 Slack 而言，**第二层（`tools/call` 返回体）** 往往比第一层 5,744 tok 的 Schema 更危险，实查 Schema 可以看出三个明确风险点：

1. **跨频道未读一次拉满（`conversations_unreads`）**：该工具支持同时开启 `include_messages`、`max_channels` 与 `max_messages_per_channel`。如果在活跃工作区未收紧上限，单次调用就会回吐包含海量重复字段（频道 ID、发送者、时间戳、Block Kit 结构）的消息数组，并在后续每轮对话中反复重播。
2. **故障串与机器人告警倾泻（`conversations_search_messages`、`conversations_history`、`conversations_replies`）**：工程群里常见成百上千行的报错日志、CI 机器人附件与 CSV 片段，只要没加 `limit` 与时间过滤，一两条回复串就能吃掉数万 Token。
3. **无尺寸保护的附件读取（`attachment_get_data`）**：实查提取出的 Schema 显示，`attachment_get_data` **没有任何分页参数或字节数上限参数**——一旦模型按附件 ID 直接拉取大日志文件，几十 KB 乃至上百 KB 文本会毫无阻拦地灌入上下文。

### Slack MCP 实操控流建议

- **收紧检索边界**：调用 `conversations_search_messages` 与 `conversations_history` 时，务必显式传入 `filter_in_channel`、`filter_date_after` 与较小的 `limit`（如 `10`–`20`），按需用 `cursor` 翻页。
- **分段读取未读汇总**：先用 `include_messages=false` 扫描未读频道清单，再针对特定频道拉取线程，避免一次性展开全局消息正文。
- **兜底附件体积**：谨慎调用 `attachment_get_data`，并在代理层配置 `16KB` 硬截断或返回体结构压缩。

---

## 6 款主流 MCP 省 Token 方案全景对比

在重度工作站多服务混挂基准下（5 项常驻合计 **193 个工具 = 99,331 tok/轮**，折叠后降至 **387 tok/轮**，降幅 **99.6%**），或者将 Slack 与邮件、CRM、文档库并排挂载时，6 款真实方案各有明确分工：

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外本地代理** | 仅限 Anthropic API 与 Claude Code | 无法迁移到 Cursor / Codex / Antigravity，不管返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心压缩代理 + 可选 `--shrinkfit` | 第一层 + 可选超长回收 | 省 **70%–97%** Schema | Rust 核心 / Python / TS 包 | 通用（支持 `stdio` / HTTP / OAuth） | 含编译态外部依赖，无离线会话账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + TPA 防投毒 | 第一层：Schema + 安全 | 按需暴露，大幅压低初始集 | Go 编译二进制守护进程 + Web UI | 通用 | 常驻守护进程对单机轻量工作流偏重，不压缩大 JSON |
| **MetaMCP** | Docker / Node.js 网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于人工分组粒度 | Docker + Node.js + 数据库 + Web GUI | 通用（集中分发） | 不做单工作区内部的自动逐轮 BM25 折叠 |
| **Terse** | `__terse_dict__` / `__terse_table__` 无损压缩 | **第二层：返回体** | 大 JSON 省 **40%–80%+**（GitHub 实测 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 客户端） | **不折叠初始 Schema**，单独使用仍背负 5,744 tok 税 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长保护 + 审计 | Slack 5,744 → **387** tok/轮（**-93.3%**） | 纯 Python 3.11+ 标准库（0 外部依赖） | 通用（标准 `stdio` 客户端） | 仅支持 `stdio`（无 Web UI / 远程 HTTP），`>16KB` 走硬截断而非无损重编码 |

### 各方案适用边界与 `hardfence` 诚实短板

1. **Anthropic Tool Search（`defer_loading`）**：在 Claude Code 或直连 Anthropic API 时无需额外进程即可按需拉取 Slack 工具。局限在于**强绑定 Claude 生态**，换用 Cursor 或 Codex CLI 即失效，且无法压缩长线程返回体。
2. **Atlassian Labs `mcp-compressor`**：适合同时需要 `stdio` 与远程 Streamable HTTP / OAuth 的工程团队；其 `--shrinkfit`（默认 `20,000` 字符阈值）能在 Slack 搜索返回过长时提供可恢复截断。局限在于依赖编译态包且不提供历史会话缓存击穿分析。
3. **`mcpproxy-go`**：如果工作区混挂了大量社区开源 MCP，担心消息内容或工具描述里的提示词注入，其 **Tool Poisoning Attack（TPA）隔离与 SARIF 扫描**非常有价值；代价是需要维护本地 Go 守护进程。
4. **MetaMCP**：适合通过浏览器 Web GUI 把「沟通与 CRM 工作区（Slack + Gmail + HubSpot）」和「研发工作区」物理隔开；但在同一工作区内部，它不会自动做逐轮 BM25 折叠。
5. **Terse**：最精准命中 Slack 第二层痛点的互补工具——`conversations_search_messages` 与 `conversations_replies` 返回的大批量同构 JSON 消息阵列，经 Terse 无损编码可大幅瘦身而不丢字段；但它**必须与第一层折叠代理叠加**才能省下冷启动 Schema。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：将 Slack 22 个工具压到 **387 tok/轮（-93.3%）**，零外部依赖且纯离线运行；对 `attachment_get_data` 等失控输出实施 `16KB`（`16,384` 字节）硬拦截并给出分页提示。**必须交代的真实短板**：第一，当前**仅支持本地 `stdio` 传输**，没有 Web UI 可视化面板，也不支持远程 Streamable HTTP 或 OAuth 代理；第二，强制依赖 **Python 3.11+**；第三，对超过 `16KB` 的返回体采用直接截断而非 Terse 式无损结构编码。

---

## 60 秒本地自测与落地建议

无需改动现有 `.mcp.json`，先用两行纯本地命令确认账单大头到底在 Schema 还是聊天历史重播：

```bash
# 第 1 步：离线统计本机所有 stdio MCP 的冷启动 Schema 体积（0 联网）
uvx hardfence mcp-audit

# 第 2 步：回溯最近 7 天会话记录，排查缓存击穿与大返回体雪球
uvx hardfence autopsy --days 7
```

- **单挂 Slack 且高频拉长对话**：优先用 **Terse** 压第二层消息 JSON，并强制限制 `limit` 与 `filter_date_after`。
- **Slack 与办公/CRM/开发套件并开**：用 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**）统一压到 `387` tok/轮，同时保留 `16KB` 截断护栏防止大附件拖垮上下文。

---

## 常见问题 FAQ

### Q1：Slack MCP 只有 5,744 Token，单独挂载有必要做折叠吗？
如果单次只开 Slack 且会话很短，影响相对有限；但实际工作流通常同时挂载 [飞书 / Lark MCP](./feishu-lark.md)（`14,153` tok）、[Gmail MCP](./gmail.md)（`14,167` tok）或 [HubSpot MCP](./hubspot.md)（`11,753` tok）。将其并入 `mcp-diet` 共享的 `387` tok 微内核后，每轮可稳定净省 5,357 tok，且本地 BM25 检索耗时低于 `0.2ms`。

### Q2：为什么 `korotovsky/slack-mcp-server` 没有任何枚举，单工具还是能到 821 Token？
因为它的 `conversations_search_messages` 在 `inputSchema` 的 12 个参数描述里内嵌了 1,920 个字符的频道前缀、日期语法与过滤规则说明。深度文本精简可将其压到 `464` tok，而延迟折叠则能在不搜索消息时实现零加载。

### Q3：为什么调用 `attachment_get_data` 容易引发上下文暴涨？
实查提取出的 Schema 中，`attachment_get_data` 没有定义 `limit`、`offset` 或 `max_bytes` 上限参数。模型一旦直接拉取大型日志附件，整份文本会直接写入对话历史并在后续每一轮重复计费。

### Q4：`hardfence mcp-diet` 可以和 `Terse` 串联使用吗？
可以。将 `Terse` 作为透明返回体压缩层置于 `mcp-diet`（或 `mcp-compressor`）下游，既能把第一层 Schema 锁死在 `387` tok/轮，又能对 `16KB` 以内的大量结构化 Slack 消息数组做无损紧凑序列化。

---

## 相关评测与延伸阅读

- [MCP Token 评测总索引](../index.md)
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 专题横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类协作与 CRM 工具评测：[飞书 / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
