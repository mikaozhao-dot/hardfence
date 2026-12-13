# Home Assistant MCP（`homeassistant-ai/ha-mcp`）Token 消耗实测：87 个工具吞掉 88,301 Token/轮，403 个 `anyOf` 联合块从何而来？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（仅支持本地 `stdio`、要求 Python `3.11+`、超 `16KB` 返回体执行硬截断且无 Web UI 或远程 HTTP 代理），并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

在全部 23 款数据库与办公/SaaS 类别工具中，**`homeassistant-ai/ha-mcp` 是总 Schema 体积排名第一的巨无霸**（在全榜 50 款工具中也高居第二）。在对仓库默认全量目录（`ENABLE_TOOL_SEARCH=false`）进行 **公开仓库实查估算** 后，`ha-mcp` 共暴露 **87 个工具**，每轮对话冷启动固定占用 **88,301 Token**，单工具平均高达 **1,015 Token**。

这意味着还没有向智能家居发出一条查询，单个服务就已经吃掉标准 200k 上下文窗口的 **44%**，并且以 87 个工具直接超过 Cursor 40 工具上限两倍以上。值得一提的是，维护者也意识到了这一体积压力并提供了原生的 `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）开关；而如果通过 `hardfence mcp-diet` 与本机其他 `stdio` 工具统一折叠，整套前缀开销可直接压低至 **387 Token/轮**（降幅 **99.6%**）。

---

## 数据来源与核心估算指标

| 指标项 | 估算数值 | 口径与证据说明 |
| :--- | :--- | :--- |
| **数据来源** | **公开仓库实查估算** | 静态提取默认全量目录（`ENABLE_TOOL_SEARCH=false`）完整 Schema |
| **目标仓库** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp`（commit `8a94fece772e99be34ad539462a459c8659f5d7e`，`src/ha_mcp/tools/*.py` + `server.py`） |
| **注册工具总数** | `87` 个 | 覆盖备份、日志、加载项、集成、自动化、仪表盘与实体控制 |
| **原始冷启动 Schema** | `88,301` tok/轮 | 顶层 `description` 占 `38,960`（44.1%）、`inputSchema` 占 `46,645`（52.8%） |
| **单工具平均体积** | `1,015` tok | 分类 3/4 总榜第一、全榜 50 工具第二大冷启动体积 |
| **最小化压缩后体积** | `30,336` tok/轮 | `minify_tool_schema()` 虽可砍掉 65.6%，但 `30,336` Token 依然过于沉重 |
| **折叠后微内核开销** | **`387`** tok/轮 | 经 `mcp_discover` + `mcp_invoke` 折叠后总降幅高达 **99.6%** |
| **核心膨胀标签** | `Verbose prose`、`Deep schemas`、`Redundant enums` | `403` 个 Pydantic `T \| None` `anyOf` 块 + 万字级单工具说明书 |

---

## 第一层账单拆解：`ha-mcp` 凭什么堆出 88,301 Token？

逐一拆解 `src/ha_mcp/tools/*.py` 可以看出，这 8.8 万 Token 并非单一原因造成，而是三股膨胀力叠加的结果：

1. **巨无霸多模式说明书（顶层描述合计 `38,960` Token，占 44.1%）**：许多工具把所有分支模式的操作教程全写进顶层 `description`。仅 `ha_manage_backup` 一个工具就高达 **`4,208` Token**，它的顶层描述长达 **10,176 字符（`2,795` Token）**，详细拆解了 3 种作用域与 9 种备份动作；此外 `ha_config_set_helper` 顶层描述达 `4,136` 字符、`ha_set_integration` 达 `4,018` 字符、`ha_search` 达 `3,457` 字符。
2. **403 个 FastMCP / Pydantic 可空 `anyOf` 联合块（`inputSchema` 占 `46,645` Token）**：全库共有 `635` 个属性（最大嵌套深度 `9`、`41` 组枚举共 `154` 个值、`167` 个 `default` 值），其中 Python `Optional[...]` 类型自动生成了 **`411` 个 `anyOf` 块，且多达 `403` 个都是可空包裹结构**。再叠加上千字符的参数说明（`ha_manage_app` 参数描述长达 `8,670` 字符、`ha_get_logs` 达 `7,367` 字符、`ha_get_integration` 达 `5,811` 字符），导致即便做了 Schema 最小化剥离，体积依然留有 `30,336` Token。
3. **内置 `ENABLE_TOOL_SEARCH=true` 与跨服务统一折叠的取舍**：`ha-mcp` 自身提供 `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）开关以化解 8 万+ Token 压力；但它只管得了 `ha-mcp` 自己。一旦你的家庭自动化工作站同时挂了 [n8n MCP](./n8n.md)、GitHub、PostgreSQL 或 [Obsidian MCP](./obsidian.md)，还是需要外部折叠代理把所有服务一起压到 `387` Token。

### `homeassistant-ai/ha-mcp` 体积 Top 5 重型工具

| 工具名称 | 原始 Token | 最小化压缩后 Token | 主要膨胀成因 |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4,208` | `1,021` | `10,176` 字符顶层说明书（`2,795` tok），涵盖 3 作用域 × 9 种备份操作 |
| `ha_manage_app` | `3,585` | `1,175` | 9 层嵌套、`30` 属性、`23` 个 `anyOf` 联合块、`8,670` 字符参数描述 |
| `ha_get_logs` | `3,146` | `1,017` | `7,367` 字符参数说明，覆盖系统/核心/Supervisor/加载项日志模式 |
| `ha_get_integration` | `3,054` | `1,133` | `5,811` 字符参数说明 + 诊断信息字节截断与过滤开关 |
| `ha_set_integration` | `2,706` | `842` | `4,018` 字符顶层描述 + 嵌套集成配置流参数 |

---

## 第二层风险：500～2,000 个实体状态树与无分页读取

即使开启 `ENABLE_TOOL_SEARCH=true` 或通过 `mcp-diet` 把第一层从 `88,301` 降到 `387` Token，第二层 `tools/call` 返回体依然可能在两轮内撑爆上下文：

- **全屋实体与历史状态雪崩（`ha_get_overview`、`ha_get_state`、`ha_get_history`、`ha_get_logs`、`ha_get_automation_traces`）**：真实运行的 Home Assistant 家庭通常拥有 **500～2,000+ 个实体**（传感器、灯控、电表、媒体播放器）。直接调用 `ha_get_overview` 或不加过滤的 `ha_get_state` / `ha_get_history`，会一次拉回数万字节的属性字典与状态变化事件；调用 `ha_get_camera_image` 或 `ha_get_dashboard_screenshot` 还会塞入大图载荷。
- **14 个读取工具缺少 `limit`/`offset` 分页参数**：包括 `ha_get_app`、`ha_config_get_automation`、`ha_config_get_dashboard`、`ha_config_get_script`、`ha_get_entity`、`ha_list_files`、`ha_config_get_yaml` 与 `ha_get_zone`，默认直接回传完整 YAML/JSON 配置块。

### 第二层实操降本建议

1. **善用 `ha-mcp` 自带的紧凑与摘要参数**：读日志固定传 `ha_get_logs(source='system', compact=true, limit=20)`；读历史传 `ha_get_history(summary=true, limit=50, fields=...)`；读集成诊断传 `ha_get_integration` 的 `diagnostics_truncate_at_bytes` 与 `diagnostics_data_limit`。
2. **先窄范围检索再点读**：优先用带域/区域过滤的 `ha_search` 锁定目标实体，避免动辄呼叫全量 `ha_get_overview`。
3. **绝不裸奔默认 `ENABLE_TOOL_SEARCH=false`**：务必开启 `ENABLE_TOOL_SEARCH=true`，或直接由 `hardfence mcp-diet` 统一折叠（`88,301 → 387` tok，**-99.6%**）并借助 `>16KB` 硬截断兜底；若需要无损保留数百条状态变更列表，可串联 **Terse**。

---

## 6 套主流 MCP 省 Token 方案横向对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 覆盖不了 Cursor / Codex，且不压缩返回的大实体 JSON |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 + HTTP | 第一层 + 可选 `--shrinkfit` | 省 **70%–97%** Schema | Rust/Python/TS 原生包 | 通用 | 适合既接本地又接远程 HTTP HA 实例，但不含本地账单尸检 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 防投毒 | 第一层 + 安全隔离 | 按需发现大幅降初始体积 | Go 守护进程 + Web UI | 通用 | 能稳妥绕开 40 工具限制并加审批隔离，但本地轻量用法守护进程偏重 |
| **MetaMCP** | Docker + Web UI 按 Workspace 分组隔离 | 工作区级物理隔离 | 取决于人工分组粒度 | Node.js + Docker + 数据库 | 通用 | 把 HA 单独划进智能家居工作区后，工作区内单轮仍高达 8.8 万 Token |
| **Terse** | 无损结构化编码压缩 JSON 返回体 | **第二层：返回体** | 大 JSON 压小 **40%–80%+**（GitHub 实测 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可串联） | **不压缩初始 Schema**，单独使用依然扛着 `88,301` Token |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** | `<0.2ms` 标准库 BM25 折叠 + `16KB` 截断 + 会话尸检 | 第一层 + 截断 + 审计 | HA 降 **99.6%**（`88,301 → 387`）；5 项工作站基准 `193` 工具 `99,331 → 387`（**-99.6%**） | Python `3.11+` 标准库（0 外部依赖） | 通用 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP 代理），超 `16KB` 做硬截断而非无损编码 |

### 对 `hardfence` 在 Home Assistant 场景下的坦诚边界说明

- **不支持远程 HTTP / NAS 托管网关直连**：不少家庭服务器把 `ha-mcp` 部署在 NAS 或 Home Assistant Add-on 的远程 HTTP/SSE 端口上；`hardfence mcp-diet` 仅支持本地 `stdio` 且要求 Python `3.11+`、无 Web UI。如果你的架构走远程 HTTP，建议优先开启 `ha-mcp` 自带的 `ENABLE_TOOL_SEARCH=true`，或使用 **Atlassian `mcp-compressor`** / **`mcpproxy-go`**。
- **超 `16KB` 返回体采取硬截断**：对于一次吐出上千个实体的超长状态表，`hardfence` 会截断并给出缩小范围提示，不做 **Terse** 式的无损去重编码。

---

## 60 秒本地自测与配置建议

```bash
# 1. 核查本机配置中的 ha-mcp 是否仍以 88,301 Token 默认模式暴露（0 联网）
uvx hardfence mcp-audit

# 2. 回溯过去 7 天会话，排查 8.8 万冷启动税与大体积历史状态查询
uvx hardfence autopsy --days 7
```

- **智能家居 + 自动化编排组合**：若同时挂载 `homeassistant-ai/ha-mcp`（`88,301` tok）、[n8n MCP](./n8n.md)（`13,530` tok）与 [Obsidian MCP](./obsidian.md)（`2,714` tok），原始前缀已突破 `104,545` Token；接入 `mcp-diet` 后三者合计稳定停留在 **387 Token/轮**。

---

## 常见问题解答（FAQ）

### Q1：为什么 `homeassistant-ai/ha-mcp` 的冷启动体积高达 88,301 Token？
由三股开销共同推高：`87` 个工具的顶层长篇说明书占 `38,960` Token（仅 `ha_manage_backup` 一个工具就占 `4,208` Token）、`635` 个参数属性组成 `46,645` Token，以及 FastMCP / Pydantic 自动生成的 **`403` 个可空 `anyOf` 联合定义块**。

### Q2：`ha-mcp` 不是自带 `ENABLE_TOOL_SEARCH=true` 吗，还需要外部折叠代理吗？
`ENABLE_TOOL_SEARCH=true` 会启用 `/catalog/search` 模式，单独运行 `ha-mcp` 时非常管用（因为默认 `false` 会直接灌入 8.8 万 Token）；但它只管理 `ha-mcp` 自身。当你同时还挂了 [n8n MCP](./n8n.md)、数据库或代码仓库 MCP 时，用 `hardfence mcp-diet` 或 `mcp-compressor` 才能把全部服务器统一压到同一套按需发现入口（`387` Token）。

### Q3：仅做 Schema 最小化剥离能解决 `ha-mcp` 的膨胀吗？
不够。最小化剥离虽能砍掉 65.6%（`88,301 → 30,336` Token），但 `30,336` Token 加 `87` 个工具依然超出 Cursor 40 工具上限且每轮都要消耗 3 万 Token。必须使用按需折叠（`387` Token，**-99.6%**）。

### Q4：怎么避免 `ha_get_state` 和 `ha_get_logs` 在第二层把对话撑爆？
调用 `ha_get_logs` 时加上 `compact=true` 与 `limit=20`，调用 `ha_get_history` 时加上 `summary=true` 与 `fields` 投影，优先使用带过滤条件的 `ha_search`，并配合 `16KB` 截断护栏或 **Terse** 压缩大数组。

---

## 相关评测与索引导航

- [评测首页（简体中文）](../index.md)
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS 类 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类工具评测：[n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
