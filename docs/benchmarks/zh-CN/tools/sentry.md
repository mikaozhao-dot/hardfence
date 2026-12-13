**语言：** [English](../../en/tools/sentry.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# Sentry MCP Token 消耗实测：79 个工具每轮吞掉 90,743 Token，超过一半居然是 `outputSchema`

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、局限与开源链接，对 `hardfence` 自身短板亦不做回避；所有本地实测数据均可使用 `uvx hardfence mcp-audit` 离线复现。

把 Sentry 接入 Claude Code、Cursor、Codex CLI 或 Antigravity，能够让 AI 代理在排查线上故障时直接拉取堆栈跟踪（Stacktrace）、面包屑日志、分布式链路 Trace 与告警规则。然而对 [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) 进行本机 `stdio` 实测后，结果却触目惊心：**仅 `79` 个工具，每轮冷启动就要吞掉 `90,743` Token（单工具均值高达 `1,149` Token）**。

换句话说，**单独挂载一个 Sentry MCP，就几乎等同于整套五服务视频工作站基准的体积**（`davinci-resolve` + `libtv` + `chrome-devtools` + `editroom` + `gbrain` 共 `193` 个工具 = `99,331` tok/轮），更是 `comfy-mcp`（`39` 个工具 ≈ `19,341` tok/轮）的 **`4.69` 倍**。拆开内部结构后的发现更加惊人：**Sentry 高达 `51.1%`（`46,344` Token）的体积完全来自 `72/79` 个工具附带的 `outputSchema` 返回类型定义**——单是 `get_issue_details` 这一个工具的 `outputSchema` 就占用了 **`4,837` Token**。

---

## 数据来源边界与实测总览

- **数据来源边界**：**`本机实测`**（`local_measured`）
- **核验依据（`evidence_ref`）**：Local stdio probe (`mcp_probe.probe_server`): `npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（针对紧凑 UTF-8 JSON 计算，50 篇评测全矩阵统一口径）
- **客户端上限提示**：`79` 个工具本身就已达到 **Cursor `40` 工具上限的 `1.98` 倍**，不经代理折叠根本无法在 Cursor 中全量正常加载。

| 实测指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **79** 个 | 单独挂载即接近 Cursor `40` 工具上限的 `2` 倍 |
| **原始 Schema 体积（`raw_tokens`）** | **90,743** tok/轮 | `292,632` 字节紧凑 JSON（约占 200k 上下文窗口的 `45%`） |
| **单工具平均体积（`avg_tokens_per_tool`）** | **1,149** tok/个 | 单工具平均密度甚至超过了 `davinci-resolve`（`1,075` tok/个） |
| **精简后体积（`minified_tokens`）** | **29,804** tok/轮 | `minify_tool_schema()` 剥离 `outputSchema` 立降 **-67.2%**，但仍留存近 `3` 万 Token |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 经 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-99.6%** | 从 `90,743` 降至 `387` tok/轮 |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `72/79` 工具携带的 `outputSchema` 独占 `46,344` Token（`51.1%`） |

对比工作站五服务基准（`davinci-resolve` 37 / 39,780、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471，**合计 193 工具 = 99,331 tok/轮 → 折叠后 `387` tok/轮，`-99.6%`**），一个 Sentry MCP 就吃掉了该工作站总底盘的 **`91.4%`**。

---

## 为什么 Sentry MCP 每轮烧掉 90,743 Token？`outputSchema` 失控与第二层栈溢

### 第一层：`outputSchema`（`51.1%`）+ 深度 6 层告警与监控入参

按顶层 JSON 字段拆解 `@sentry/mcp-server` 的 `90,743` Token：
- **`outputSchema`：`46,344` Token（占比 `51.1%`）**，覆盖 `79` 个工具中的 `72` 个——把 Sentry API 返回对象（`issue`、`event`、`seer`、`replays`、`suspectCommit`、`sideQuests`）的完整 JSON Schema 原封不动塞进每轮 Prompt。
- **`inputSchema`：`34,148` Token（占比 `37.6%`）**——主要由深度 5～6 层的告警规则、指标监控与 Trace 搜索参数支撑。
- **`description`：`5,648` Token（`6.2%`）**、**`annotations`：`1,710` Token（`1.9%`）**、**`title`：`422` Token**、**`name`：`408` Token**、**`_meta`：`62` Token**（2 个工具）。

因为 `minify_tool_schema()` 会剥离大模型填参时并不需要的 `outputSchema`、`annotations`、`title`、`_meta` 与 `$schema` 元数据，所以仅做精简就能将 Sentry 从 `90,743` 砍至 `29,804`（**-67.2%**）。但 **`29,804` Token 仍然占掉 200k 窗口的近 `15%`**，且 `79` 个工具依旧超限 Cursor `40` 工具上限。只有通过 BM25 折叠代理（`hardfence mcp-diet` → `387` tok/轮，`-99.6%`），才能把 `outputSchema` 与 `29.8k` 入参目录一起从首轮上下文彻底清零。

#### `@sentry/mcp-server` 最重的前 5 个工具（Top Heavy Tools）

| 排名 | 工具名 | 原始 Token | 精简后 Token | 核心膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5,295** | **308** | **仅 `outputSchema` 就达 `4,837` Token（占 `91.3%`，`16,322` 字符）**，嵌套 11 个返回对象（`issue`、`relatedIssues`、`event`、`seer`、`codeLocation`、`suspectCommit`、`replays`、`externalIssues`、`aiConversations`、`suggestedActions`、`sideQuests`），而 `inputSchema` 只有 `321` Token |
| 2 | `get_alert_rule` | **2,966** | **279** | `outputSchema` 高达 `2,513` Token，对比 `inputSchema` 仅 `333` Token |
| 3 | `get_issue_activity` | **2,304** | **257** | `outputSchema` 占 `1,957` Token，对比 `inputSchema` 仅 `258` Token |
| 4 | `get_agent_conversation_details` | **2,209** | **332** | `outputSchema` 占 `1,705` Token，对比 `inputSchema` 仅 `345` Token |
| 5 | `update_alert_rule` | **2,207** | **1,033** | **双向膨胀**：深度 6 层 `inputSchema`（`1,241` tok，含 `triggers`、`actionFilters`、`addProjectSlugs` 等）**叠加** `outputSchema`（`786` tok） |

紧随其后的还有 5 个约两千 Token 的重型工具：`get_replay_details`（`2,084` / `451`）、`search_traces`（`2,058` / `694`，深度 5）、`create_alert_rule`（`2,003` / `809`，深度 6）、`update_metric_monitor`（`1,977` / `954`，深度 6）、`create_metric_monitor`（`1,956` / `923`，深度 6）。修线上 Bug 时往往要花几分钟本地复现或跑集成测试，极易跨过 5 分钟 Prompt Cache TTL 窗口——每次过期都意味再次按 `90,743` Token 全额写入缓存。

### 第二层：堆栈跟踪、面包屑、链路 Trace 与 Replay JSON 倾泻

在 **第二层（`tools/call` 返回体膨胀）** 上，Sentry 同样极具杀伤力。调用 `get_issue_details`、`get_event_stacktrace`、`get_issue_breadcrumbs`、`search_issue_events`、`get_trace_details`、`get_replay_details` 或 `get_profile_details` 时，返回的 JSON 包含深层调用栈帧、源码上下文、请求头、长面包屑队列与 span 树。这些几十 KB 的载荷一旦写入会话历史，后续改代码、跑测试的每一轮都会反复重播。

---

## 6 套主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地代理）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需展开 | 初始降约 **~85%** | **仅限 Anthropic/Claude Code**（救不了 Cursor `40` 上限）；不压缩 Layer 2 堆栈返回体 |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，多级压缩 + `--shrinkfit`（>20,000 字符） | 初始省 **70%–97%** | 含原生编译依赖；不含离线非 MCP 会话账单尸检与缓存雪崩诊断 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 编译型 Go 单二进制（+ 内嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25 + TPA 投毒隔离与 SARIF 扫描 | BM25 大幅降维，绕过 `40` 上限 | 常驻 Go 守护进程与审批流较重；不做 Layer 2 无损 JSON 结构压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | 按 Workspace 物理隔离与单工具开关（可关掉不常用的告警/指标 CRUD） | 取决于人工拆分粒度 | 依赖 Docker/数据库栈；**工作区内不做单轮自动 BM25 折叠**；上游维护放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`）+ 增量编码 | GitHub API 省 **59.1%**；冗长 JSON 省 **40%–80%+** | **不折叠第一层 Schema**——`90,743` Token（含 `46,344` `outputSchema`）仍会每轮全量加载 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/轮），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截断护栏 + `token-autopsy` | Sentry 降 **-99.6%**（`90,743 -> 387`）；5 服务工作站 **-99.6%**（`99,331 -> 387`） | **仅支持 `stdio`**（无法代理 Sentry 官方远程 HTTP/OAuth `mcp.sentry.dev/mcp`）；需 **Python >=3.11**；超 `16KB` 硬截断而非无损编码 |

### 传输协议分水岭：远程托管 `mcp.sentry.dev` vs. 本地 `stdio` `@sentry/mcp-server`

Sentry 同时提供本地 `stdio` 模式（`npx -y @sentry/mcp-server --access-token=...`）与官方远程托管 HTTP/OAuth 端点（`https://mcp.sentry.dev/mcp`）。由于 `hardfence mcp-diet` **当前仅支持本地 `stdio`**，如果你的团队走的是远程 HTTP/OAuth 接入，请直接采用 **Atlassian Labs `mcp-compressor`**、**`mcpproxy-go`** 或 **Anthropic `defer_loading`**；而对于在本地 `stdio` 运行 `@sentry/mcp-server` 的开发者，`hardfence mcp-diet` 可以零外部依赖将 `90,743` Token 折叠至 `387` Token（`-99.6%`）并用 `16KB` 护栏截断失控的堆栈与面包屑返回，必要时还可叠加 **Terse** 对中小规模 Trace/Event JSON 列表做无损压缩。

---

## 60 秒本地自测与选型落地建议

先核实你的 Sentry MCP 究竟在第一层还是第二层吃掉最多额度：

```bash
# 1. 只读扫描本地 stdio MCP 的 tools/list 体积（0 联网）
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话账单（Schema 前缀 vs 堆栈/Trace 重播）
uvx hardfence autopsy --days 7
```

**Sentry 场景快速选型：**
1. **本地 `stdio` 运行 `@sentry/mcp-server`（混用 Cursor / Claude Code / Codex / Antigravity）**：用 **`hardfence mcp-diet`** 包裹（`90,743 -> 387` tok/轮，`-99.6%`），一次性清零 `46,344` Token 的 `outputSchema`、绕过 Cursor `40` 上限，并用 `16KB` 截断兜底巨型堆栈。
2. **接入 Sentry 官方远程 HTTP/OAuth 服务（`mcp.sentry.dev`）**：选用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（纯 Claude Code 可用 `defer_loading: true`）。
3. **需要完整保留多段 Trace Span 树或事件数组而不想被 `16KB` 截断**：在折叠代理之下叠加 **`Terse`**，或启用 **`mcp-compressor --shrinkfit`** 获取超长结果的可恢复截断引用。

---

## 高频问答（FAQ）

### 1. 为什么 `@sentry/mcp-server` 只有 79 个工具却烧掉 90,743 Token（均值 1,149/工具，几乎等于整套 5 服务工作站）？
在本机 `stdio` 实测中，**Sentry 高达 `51.1%`（`46,344` Token）的体积来自 `72/79` 个工具附带的 `outputSchema` 定义**。典型如 `get_issue_details` 单个工具重达 `5,295` Token，其中 **`outputSchema` 就占 `4,837` Token（`91.3%`）**（描述 11 个嵌套返回对象），而 `inputSchema` 仅仅只有 `321` Token。

### 2. 为什么 `minify_tool_schema()` 能把 Sentry 从 90,743 砍到 29,804 Token（`-67.2%`），却依然不够用？
`minify_tool_schema()` 剥离了 `outputSchema`（`46,344` tok）、`annotations`（`1,710` tok）、`title`（`422` tok）与 `_meta`，瞬间砍掉 `60,939` Token。但剩下的 `79` 个工具的深度 5～6 层 `inputSchema`（如 `update_alert_rule` 精简后仍有 `1,033` Token、`update_metric_monitor` 仍有 `954` Token）加起来仍高达 `29,804` Token/轮，且依然超标 Cursor `40` 上限。必须经 `mcp-diet` 折叠成 `387` Token（`-99.6%`）才能彻底解决首轮负担。

### 3. 如何防止 Sentry 堆栈跟踪、面包屑、Trace 与 Replay 撑爆第二层会话历史？
调用 `get_issue_details`、`get_event_stacktrace`、`get_issue_breadcrumbs`、`search_issue_events`、`get_trace_details` 与 `get_replay_details` 时尽量先按时间窗和条数收敛查询范围；并在代理层使用 **`hardfence mcp-diet`**（`16KB` / `16,384 B` 硬截断护栏）、**`mcp-compressor --shrinkfit`**，或叠加 **`Terse`** 将重复 JSON 栈帧无损压缩 `40%–80%+`。

### 4. Sentry 场景下什么时候该选 `mcp-compressor` / `mcpproxy-go`，什么时候选 `hardfence mcp-diet`？
如果走本地 `stdio` 启动 `npx -y @sentry/mcp-server` 且环境具备 Python `>=3.11`，选 **`hardfence mcp-diet`** 可获得零外部依赖、固定 `387` Token（`-99.6%`）与离线 `token-autopsy` 诊断；如果连接的是官方远程 HTTP/OAuth 端点 `https://mcp.sentry.dev/mcp`，由于 `hardfence` 目前只支持 `stdio`，请改用原生支持 `streamable-http` 与 OAuth 的 **`mcp-compressor`** 或 **`mcpproxy-go`**。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具实测**：[GitHub MCP（48,589 tok）](../tools/github.md) · [Cloudflare MCP（55,112 tok）](../tools/cloudflare.md) · [Linear MCP（77,477 tok）](../tools/linear.md)
