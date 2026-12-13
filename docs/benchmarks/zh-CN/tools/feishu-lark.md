# 飞书 / Lark MCP（`@larksuiteoapi/lark-mcp`）Token 消耗评测：19 工具预设 14,153 tok/轮与 18 层 OpenAPI 深度拆解

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 专题横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

接入飞书 / Lark 官方 `@larksuiteoapi/lark-mcp` 后，Claude Code、Cursor、Codex CLI 与 Antigravity 代理可以直接读写多维表格（Bitable）、飞书文档（Docx）、知识库（Wiki）、即时消息与云文档权限，是国内及双语研发团队的高频办公入口。

很多团队以为使用默认的 **19 个精简预设工具** 就很轻量，但我们在工作站本机实测 `tools/list` 后发现：即便只开默认 19 工具预设，每轮固定 Schema 开销仍高达 **14,153 tok/轮**（单工具平均 **745 tok**），罪魁祸首是高达 **18 层嵌套** 的 OpenAPI `inputSchema` 结构；一旦开启 `-t preset.all` 全量 OpenAPI 模式，工具数会暴涨至 **100+ 个**，单轮税突破 ~7.5 万 Token。

---

## 数据来源与核心指标边界

| 评估维度 | 数值 / 结论 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | 本地工作站 `stdio` 探针直接抓取 `tools/list`（`mcp_probe.probe_server`） |
| **实测目标与命令** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **注册工具数量** | **19 个** *（默认预设）* | 开启 `-t preset.all` 或扩展接口后可达 **100+ 个工具** |
| **原始 Schema 开销（第 1 轮）** | **14,153 tok/轮** | 按 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 确定性计算 |
| **单工具平均体积** | **745 tok/工具** | 在本批即时通讯与办公协作 MCP 中 Schema 密度最高 |
| **深度精简后 Schema 体积** | **6,190 tok/轮** | 裁剪冗长描述与元数据后仍剩 6,190 tok（降幅 **56.3%**） |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮** | 降幅 **97.3%**（无论 19 工具预设还是 100+ 全量模式均收敛为 387 tok） |
| **膨胀诊断标签** | `Deep schemas`、`Redundant enums`、`Metadata noise` | `inputSchema` 单项高达 `12,830` tok（占全量 **90.7%**） |

---

## 第一层账单拆解：为什么 19 个预设工具就吃掉 14,153 Token？

拆解实测抓回的 19 个工具 Schema JSON 可以看到，它的顶层工具 `description` 总共只有 **701 tok**，真正把体积推到 1.4 万以上的是三股叠加力量：

1. **`inputSchema` 占全量 90.7%（12,830 tok）**：几乎所有工具都直接映射飞书 OpenAPI 的三段式外框（`path` + `params` + `data`），19 个工具累计塞入 **209 个字段属性**、**31 个枚举（合计 135 个枚举值）**，同时还附带 `execution` 额外元数据键（`Metadata noise`）。
2. **18 层超深 JSON 嵌套（`bitable_v1_appTable_create`）**：仅这一个建表工具就占 **2,142 tok**，包含 43 个属性与 4,152 字符参数说明，沿着多维表格字段定义一路嵌套到 **第 18 层**（`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`）。
3. **群组配置与权限矩阵枚举爆炸**：`im_v1_chat_create` 高达 **2,299 tok**（30 个属性、9 组枚举共 19 个枚举值、5,630 字符参数说明）；`drive_v1_permissionMember_create` 占 **1,055 tok**，单个工具就携带 5 组枚举（30 个枚举值，覆盖 8 种 `member_type` 与 7 种 `type`）。
4. **`-t preset.all` 陷阱**：如果嫌默认 19 个工具不够用而打开全量 OpenAPI 预设，工具数量超过 100 个，不仅会直接撞破 Cursor 的 40 工具上限，还会让每轮固定前缀飙升至 7.5 万 Token 以上。

### `@larksuiteoapi/lark-mcp`（19 工具预设）最重 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2,299** | 853 | 30 个属性、9 组枚举（19 值）与 5,630 字符嵌套参数文档 |
| 2 | `bitable_v1_appTable_create` | **2,142** | 782 | **18 层嵌套**多维表格字段树（43 属性、4,152 字符说明） |
| 3 | `im_v1_message_create` | **1,262** | 271 | 内嵌超长富文本/消息卡片格式说明与约束文本 |
| 4 | `bitable_v1_appTableRecord_search` | **1,087** | 561 | **11 层嵌套**检索条件 AST（含 12 种过滤操作符枚举） |
| 5 | `drive_v1_permissionMember_create` | **1,055** | 494 | 5 组权限与成员类型枚举（合计 30 个枚举值） |

即便通过深度精简把 `14,153` 压到 `6,190` tok（`-56.3%`），残留的深层嵌套结构依然非常沉重；只有通过第一层按需折叠，才能把 **19 工具预设或 100+ 全量模式** 统统固定到 **387 tok/轮（`-97.3%`）**。

---

## 第二层隐患：嵌套分页盲区与 500 行多维表格整表倾泻

`@larksuiteoapi/lark-mcp` 在 **第二层（`tools/call` 返回体）** 同样藏着极易被忽略的爆仓点：

1. **分页参数隐藏在嵌套对象内**：实查 10 个读取/列表工具的顶层参数发现，**0 个工具在顶层直接暴露 `limit` 或 `page`**，分页字段 `page_size` 与 `page_token` 全部藏在 `params` 或 `data` 二级对象里。例如 `bitable_v1_appTableRecord_search` 提示单次最多可返回 **500 条记录**——如果模型漏填 `params.page_size` 与 `data.field_names` 投影，一次查询就会返回包含富文本块、人员对象与附件链接的庞大 JSON 数组。
2. **长文档与消息流整段回吐**：`docx_v1_document_rawContent` 会一次性返回整篇飞书长文档的原始正文，而 `im_v1_message_list` 在高频工作群内拉取的卡片与回复串，会在后续每一轮对话中反复重播。

### 飞书 / Lark MCP 实操控流建议

- **多维表格必须带投影与小分页**：调用 `bitable_v1_appTableRecord_search` 时显式指定 `params.page_size`（建议 `20`–`50`）、`data.field_names` 仅取必需字段，并配合 `filter` 过滤。
- **收紧群消息时间窗**：调用 `im_v1_message_list` 务必传入 `page_size` 与 `start_time`/`end_time`。
- **保护长文档读取**：对 `docx_v1_document_rawContent` 启用 `16KB` 返回体截断兜底，避免万字需求文档一次性塞满窗口。

---

## 6 款主流 MCP 省 Token 方案全景对比

无论是挂载多服务重型工作站（5 项常驻基准 **193 个工具 = 99,331 tok/轮**，折叠后降至 **387 tok/轮**，降幅 **99.6%**），还是单独治理飞书与团队文档套件，6 款真实方案各有侧重：

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外本地代理** | 仅限 Anthropic API 与 Claude Code | 无法覆盖 Cursor / Codex / Antigravity，不管长文档返回 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心压缩代理 + 可选 `--shrinkfit` | 第一层 + 可选超长回收 | 省 **70%–97%** Schema | Rust 核心 / Python / TS 包 | 通用（支持 `stdio` / HTTP / OAuth） | 含编译态依赖，缺乏离线会话账单尸检能力 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + TPA 防投毒 | 第一层：Schema + 安全 | 按需暴露，突破 40/128 上限 | Go 编译二进制守护进程 + Web UI | 通用 | 常驻进程偏重，不做第二层 Bitable JSON 去重 |
| **MetaMCP** | Docker / Node.js 网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于人工拆分粒度 | Docker + Node.js + 数据库 + Web GUI | 通用（集中分发） | 工作区内部不做逐轮折叠，激活飞书区仍载入 14,153 tok |
| **Terse** | `__terse_dict__` / `__terse_table__` 无损压缩 | **第二层：返回体** | 大 JSON 省 **40%–80%+**（GitHub 实测 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 客户端） | **不压缩初始 Schema**，单独使用仍每轮交 14,153 tok |
| **`hardfence`**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长保护 + 审计 | 飞书预设 14,153 → **387** tok/轮（**-97.3%**） | 纯 Python 3.11+ 标准库（0 外部依赖） | 通用（标准 `stdio` 客户端） | 仅支持 `stdio`（无 Web UI / 远程 HTTP），`>16KB` 走硬截断而非无损重编码 |

### 各方案适用边界与 `hardfence` 诚实短板

1. **Anthropic Tool Search（`defer_loading`）**：纯 Claude Code 团队无需部署本地代理即可延迟加载 `bitable_*` 与 `drive_*` 工具。短板在于绑定 Anthropic 生态，跨客户端无法复用，且不限制 `docx_v1_document_rawContent` 返回长度。
2. **Atlassian Labs `mcp-compressor`**：如果团队把飞书 MCP 部署成远程 Streamable HTTP / OAuth 服务，或需要 `--shrinkfit`（>20k 字符可恢复截断），它是很成熟的选择；代价是需引入原生编译依赖且缺少本地会话账单诊断。
3. **`mcpproxy-go`**：当开启 `-t preset.all`（100+ 工具）并同时接入社区第三方 MCP 时，Go 守护进程的 BM25 检索与 **Tool Poisoning Attack（TPA）隔离** 非常实用；缺点是维护常驻进程心智较高，也不压缩 Bitable 重复键名。
4. **MetaMCP**：适合通过 Web GUI 把「飞书办公工作区」与「纯代码开发工作区」物理隔开；但它不做单工作区内部的逐轮折叠，切入飞书工作区后 14,153 tok 仍全量加载。
5. **Terse**：当高频检索多维表格大批量记录或长消息列表时，Terse 的 `__terse_table__` 能无损消除重复 JSON 键名；但它需要叠加在第一层折叠代理之后。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依赖、纯 Python 3.11+ 标准库运行，把 `@larksuiteoapi/lark-mcp` 从 **14,153 → 387 tok/轮（-97.3%）**，即使切到 `-t preset.all`（100+ 工具）仍只占 **387 tok/轮**，并强制提供 `16KB`（`16,384` B）截断护栏。**必须如实交代的局限**：当前**仅支持本地 `stdio` 传输**（无 Web UI 面板，也不支持远程 Streamable HTTP 与 OAuth 代理）、硬性要求 **Python 3.11+**，且对超长返回体走硬截断而非 Terse 式无损紧凑编码。

---

## 60 秒本地自测与飞书接入建议

先用离线命令量化你当前 `.mcp.json` 里的飞书配置到底占多少前缀：

```bash
# 第 1 步：离线探测本机 stdio MCP 列表的真实首轮 Schema 开销（0 联网）
uvx hardfence mcp-audit

# 第 2 步：分析近 7 天历史会话（定位是 Schema 缓存失效还是长文档/多维表格返回雪球）
uvx hardfence autopsy --days 7
```

- **需要开启 `-t preset.all` 全量百余接口，又不想撞 Cursor 40 工具上限**：用 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`mcpproxy-go`**）折叠后，常驻前端始终只有 **387 tok**。
- **高频批量拉取多维表格行记录**：在折叠层下叠加 **Terse**，并强制传 `params.page_size` 与 `data.field_names`。

---

## 常见问题 FAQ

### Q1：飞书官方 MCP 默认预设只有 19 个工具，为什么就要消耗 14,153 Token？
因为其中 **90.7%（12,830 tok）** 来自 OpenAPI 自动生成的深层 `inputSchema`：例如 `bitable_v1_appTable_create` 深达 **18 层**（`2,142` tok），`im_v1_chat_create` 达 `2,299` tok，全库还包含 31 组枚举（135 个枚举值）与额外 `execution` 元数据。仅做文本精简仍剩 `6,190` tok，必须依赖按需折叠。

### Q2：如果改用 `-t preset.all` 开启全量飞书接口会怎样？
全量模式会暴露 **100+ 个工具**，直接超过 Cursor 的 40 工具上限并让每轮基础开销飙升至 7.5 万 Token 以上。将其挂入 `mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 后，无论后端挂载 19 个还是 100+ 个接口，客户端只看到精简后的发现与调用入口。

### Q3：为什么调用飞书读取工具时 AI 经常忘记传分页限制？
因为在 `@larksuiteoapi/lark-mcp` 的 Schema 中，读/查接口没有顶层 `limit` 或 `page` 字段，而是把 `page_size` 与 `page_token` 嵌套在 `params` 或 `data` 子对象中。配合 `hardfence` 的 `16KB` 截断护栏可以兜底防止 500 行 Bitable 数据一次撑爆上下文。

### Q4：什么时候应该在飞书 MCP 上叠加 `Terse`？
如果你的业务每天都要通过 `bitable_v1_appTableRecord_search` 或 `im_v1_message_list` 反复读取结构高度重复的记录数组，`Terse` 能在 `16KB` 阈值内进一步无损压低每条记录的键名开销；而第一层 Schema 压扁仍交由 `mcp-diet` 负责。

---

## 相关评测与延伸阅读

- [MCP Token 评测总索引](../index.md)
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 专题横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类协作与知识库工具评测：[Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
