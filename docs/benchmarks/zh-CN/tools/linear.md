[English](../../en/tools/linear.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# Linear MCP Token 消耗实测：为什么 198 个工具每轮吞掉 77,477 Token，如何直降 99.5%？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、局限与开源链接，对 `hardfence` 自身短板亦不做回避；所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

把 AI 编程代理（Claude Code、Cursor、Codex CLI 或 Antigravity）直接接入 Linear，确实能让需求拆解、Issue 分派、迭代排期与研发文档更新形成闭环。但只要在真实工程中挂载社区常用的 `@tacticlaunch/mcp-linear`，大多数团队在第一天就会撞上两堵硬墙：**还没发出任何指令，每轮对话仅 `tools/list` 静态 Schema 就先烧掉 77,477 Token**；同时 `198` 个工具直接击穿 Cursor 的 `40` 工具上限与 OpenAI/VS Code 的 `128` 函数上限，导致工具被截断或无法加载。

---

## 数据来源边界与实测总览

- **数据来源边界**：**`本机实测`**（`local_measured`）
- **核验依据（`evidence_ref`）**：Local stdio probe (`mcp_probe.probe_server`): `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（全矩阵统一口径）
- **Server 版本差异提示**：本次本机实测对象为 `@tacticlaunch/mcp-linear`（`198` 个工具）；社区轻量化替代方案 [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) 仅暴露 `5` 个基础工具，而 Linear 官方托管服务则部署在远程 HTTP 端点 `https://mcp.linear.app/mcp`。

| 实测指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **198** 个 | 超出 Cursor `40` 上限 4.95 倍，超出 OpenAI/VS Code `128` 上限 1.55 倍 |
| **原始 Schema 体积（`raw_tokens`）** | **77,477** tok/轮 | `583,744` 字节原始 JSON 定义在首轮即注入系统前缀 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **391** tok/个 | 体积大头并非文字说明，而是返回体 Schema 定义 |
| **精简后体积（`minified_tokens`）** | **29,473** tok/轮 | 经 `minify_tool_schema()` 剥离元数据降幅 `-62.0%`，但仍暴露 198 个工具 |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 通过 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-99.5%** | 从 `77,477` 降至 `387` tok/轮 |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 仅 `outputSchema` 一项即占原始体积 `50.3%` |

放在工作站多服务基准下看更直观：我们基准工作站上日常常驻的 5 个 MCP Server（`davinci-resolve` 37 工具 / 39,780 tok、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471）**合计 193 个工具 = 99,331 tok/轮**（经 `mcp-diet` 折叠后 `387` tok/轮，`-99.6%`）。单独一个 `@tacticlaunch/mcp-linear` 的体积，就相当于这整套五服务工作站底盘的 **78%**，更是本机单独实测 `comfy-mcp`（`39` 个工具 ≈ `19,341` tok/轮）的 **4 倍**。

---

## 为什么 Linear MCP 每轮烧掉 77,477 Token？两层成本拆解

### 第一层：`tools/list` 冷启动 Schema 膨胀与元数据冗余

逐字段拆解 `@tacticlaunch/mcp-linear` 的原始 `tools/list` 快照，会发现它和常见的“长篇 Prompt 说明书型”MCP 截然不同：全部 `198` 个工具的 `description` 文本合计仅有 **2,749 Token**（平均每个工具仅约 14 Token）。真正撑爆 `77,477` Token 的是三大结构性开销：

1. **`198/198` 全量工具附带 `outputSchema`（`38,938` Token，占比 `50.3%`）**：每个工具都附带了详尽的返回值 JSON Schema 结构描述，而大模型在发起调用时核心依赖的是 `inputSchema` 传参契约。
2. **`198/198` 全量工具重复 `annotations`（`5,435` Token，占比 `7.0%`）**：每个工具重复携带 `readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint` 四个布尔标注。仅 `outputSchema` + `annotations` 两项就吞掉了 **44,373 Token（`57.3%`）**。
3. **跨 19+ 业务域的工具蔓延（Tool Sprawl）**：目录覆盖 `Issue`（33 个）、`Project`（18 个）、`Customer`（14 个）、`Document`（13 个）、`Initiative`（13 个）、`Team`（12 个）、`OAuth`（10 个，含 `linear_createManagedOAuthApplication` 与密钥轮换接口）、`Cycle`（7 个）、`Webhook`（6 个）、`Roadmap`（5 个）等全量管理面。日常写代码通常只用到 4～6 个 Issue/评论工具，却被迫每轮背负客户分级与 OAuth 应用管理 Schema。

#### `@tacticlaunch/mcp-linear` 最重的前 5 个工具（Top Heavy Tools）

| 排名 | 工具名 | 原始 Token | 精简后 Token | 核心膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2,098** | **731** | `7,305` 字节 Schema 内嵌 7 组并列 `dates` 过滤维度（`due`、`created`、`updated`、`started`、`completed`、`autoClosed`、`triaged`），每组重复 `{after, before, on}` 子结构 |
| 2 | `linear_updateDocument` | **1,134** | **455** | 完整 `outputSchema` 镜像 + 文档关联字段与正文更新参数 |
| 3 | `linear_createManagedOAuthApplication` | **1,016** | **556** | 托管 OAuth 权限域数组、回调地址校验与完整返回契约 |
| 4 | `linear_createDocument` | **971** | **380** | 项目/倡议/团队多态绑定参数 + 文档 `outputSchema` |
| 5 | `linear_getDocuments` | **920** | **301** | 分页游标、多条件过滤与列表 `outputSchema` |

很多人误以为开启 Prompt Caching 就能无视这 7.7 万 Token。但在日常研发中，切分支、跑单测等待超过 5 分钟缓存 TTL、拉起并行子代理（每次冷启动都重写 77k 前缀），或长会话触发自动压缩（Compaction），都会瞬间击穿前缀缓存并触发高昂的 Cache Write 计费；更致命的是 `198` 个工具在注意力窗口内的互相干扰与客户端 `40/128` 工具数硬限制。

### 第二层：`tools/call` 返回体雪球效应

一旦模型开始检索 Issue 或文档，**第二层成本**立即显现。未收敛查询条件的 `linear_searchIssues`、`linear_getIssues`、`linear_getProjectIssues` 或 `linear_getDocuments` 会直接返回 GraphQL 映射出的完整 JSON 数组——包含长篇 Markdown 正文、关联人员对象、状态流转元数据、标签列表与评论历史。只要写入上下文，后续每一轮修改代码都会把这几万 Token 反复重播到对话尾部。

---

## 6 套主流 MCP 省 Token 方案公平对比

选型时不能只看“折叠率”，还要结合你的客户端（Claude Code / Cursor / Codex CLI）、传输协议（本地 `stdio` 还是托管 HTTP）以及是否受困于大 JSON 返回体：

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地进程）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需通过 `tool_search_tool_regex_20251119` / `bm25_20251119` 展开 | 初始降约 **~85%** | **生态绑定 Anthropic/Claude Code**，无法用于 Cursor / Codex CLI；不压缩 Layer 2 返回 JSON |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | 封装为 `get_tool_schema` + `invoke_tool`，多档压缩 + 可选 `--shrinkfit`（>20,000 字符） | 初始省 **70%–97%** | 含原生 Rust/PyO3 编译依赖；不含离线非 MCP 会话账单尸检与缓存雪崩诊断 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 编译型 Go 单二进制（+ 内嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ 工具投毒（TPA）隔离与 SARIF 扫描 | BM25 大幅降维，绕过 40/128 上限 | 需常驻 Go 守护进程与审批流，个人轻量配置偏重；不做 Layer 2 无损 JSON 压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 物理隔离与单工具开关 | 取决于人工拆分与开关粒度 | 依赖 Docker/数据库栈；**工作区内部不做单轮自动 BM25 折叠**；上游 README 提示维护节奏放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`，往返校验）+ 跨调用增量 | GitHub API 省 **59.1%**；冗长 JSON 省 **40%–80%+** | **不折叠第一层 Schema**，单独使用无法消除 Linear 198 个工具的 `77,477` Token 起跳税 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/轮），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截断护栏 + `token-autopsy` | Linear 实测 `77,477 -> 387`（**-99.5%**）；5 服务工作站 **-99.6%** | **仅支持 `stdio`**（无 Web GUI、无远程 HTTP/OAuth 代理，不适配 `mcp.linear.app/mcp`）；强制 **Python >=3.11**；超 `16KB` 硬截断而非 Terse 无损编码 |

### 什么时候不该硬上 `hardfence`？

- **如果你接入的是 Linear 官方托管 HTTP 端点（`https://mcp.linear.app/mcp`）且走 OAuth 认证**：`hardfence` 当前仅支持本地 `stdio` 进程拉起，无法代理远程 HTTP/OAuth；此时应直接选用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（若仅用 Claude Code 则可直接开启 `defer_loading`）。
- **如果你频繁批量拉取数十条 Issue 正文且不能接受 `16KB` 截断**：建议在 Layer 1 折叠代理之下叠加 **Terse**，对重复 JSON 键名执行无损压缩。

---

## 60 秒本地自测与选型落地建议

无需猜测配置到底消耗多少上下文，先用离线只读命令算清真账：

```bash
# 1. 只读扫描本地 stdio MCP 的 tools/list 开销（0 联网）
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话账单中“冷启动 Schema vs 返回体重播 vs 缓存击穿”的真实占比
uvx hardfence autopsy --days 7
```

**Linear 场景快速选型：**
1. **只做基础查/建/评 Issue**：可评估换用仅 `5` 个工具的 `jerhadf/linear-mcp-server`，或通过 **MetaMCP** 单独关闭 OAuth、Customer、Initiative 等管理类工具。
2. **在 Cursor（40 上限）或 OpenAI/VS Code（128 上限）中跑全量 `@tacticlaunch/mcp-linear`**：必须经由 **`hardfence mcp-diet`**、**`mcpproxy-go`** 或 **`mcp-compressor`** 折叠，把 `198` 个工具收敛为 `2–5` 个发现/调用接口（`mcp-diet` 下固定 `387` tok/轮，降幅 `-99.5%`）。
3. **使用官方远程 HTTP/OAuth**：选用 **`mcp-compressor`**、**`mcpproxy-go`** 或 Claude 原生 `defer_loading`。

---

## 高频问答（FAQ）

### 1. 为什么 Linear MCP 在 Cursor 和 VS Code 里经常报错或工具列表被截断？
`@tacticlaunch/mcp-linear` 一次性暴露了 `198` 个工具，远超 Cursor 的 `40` 工具上限与 OpenAI/VS Code 的 `128` 工具上限。接入任何基于 BM25 按需发现的折叠代理（如 `hardfence mcp-diet`、`mcpproxy-go` 或 `mcp-compressor`）后，客户端只会看到 `2–5` 个代理元工具，即可彻底绕过上限。

### 2. 为什么精简描述后还有近 3 万 Token，而原始体积更是高达 77,477？
实测拆解显示，`@tacticlaunch/mcp-linear` 的文字描述仅占 `2,749` Token；真正占大头的是 `198/198` 工具全量携带的 `outputSchema`（`38,938` Token，占 `50.3%`）与 `annotations`（`5,435` Token，占 `7.0%`）。`minify_tool_schema()` 能剥离这部分冗余降到 `29,473` Token（`-62.0%`），但仍留存 `198` 个入参定义；只有折叠为 `mcp_discover` + `mcp_invoke`（`387` Token）才能实现 `-99.5%` 的彻底减负。

### 3. `jerhadf/linear-mcp-server` 或官方 `https://mcp.linear.app/mcp` 也会烧 77,477 Token 吗？
不会。`77,477` Token 仅针对本机实测的 `@tacticlaunch/mcp-linear`（`198` 工具）。`jerhadf/linear-mcp-server` 仅有 `5` 个核心工具，而 Linear 官方托管 HTTP 服务采用独立精简接口。建议始终以本机运行 `uvx hardfence mcp-audit` 的实际输出为准。

### 4. `hardfence` 能直接代理 Linear 官方远程 HTTP 服务吗？
目前不能。`hardfence` 的 `mcp-diet` 仅支持本地 `stdio` 传输并要求 Python `>=3.11`。如果你的工作流依赖 `https://mcp.linear.app/mcp` 远程 HTTP 与 OAuth 登录，请选用支持 `streamable-http` 的 `mcp-compressor` 或 `mcpproxy-go`。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具实测**：[Jira MCP（22,490 tok）](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
