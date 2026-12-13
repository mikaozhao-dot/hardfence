[English](../../en/tools/jira.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# Jira MCP Token 消耗实测：63 个工具每轮 22,490 Token，FastMCP 元数据与长文档双膨胀拆解

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、局限与开源链接，对 `hardfence` 自身短板亦不做回避；所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

Jira 是企业研发冲刺规划、故障单流转与发布合规的核心系统，开源的 `sooperset/mcp-atlassian` 也因此成为安装率最高的开发协作类 MCP 之一。但在本机用纯 Jira 凭据实测 `uvx mcp-atlassian` 后，账单底盘同样不容忽视：**仅 Jira 单模块就暴露 63 个工具、每轮固定吞掉 22,490 输入 Token**——直接超过 Cursor 的 `40` 工具上限；如果团队在同一进程里顺手配上 Confluence 凭据，还会再多出 `35` 个 `confluence_*` 工具（额外 `13,784` Token），单服务起跳直接突破 `36,200` Token/轮。

---

## 数据来源边界与实测总览

- **数据来源边界**：**`本机实测`**（`local_measured`）
- **核验依据（`evidence_ref`）**：Local stdio probe (`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Server 版本与范围提示**：本次实测对象为仅配置 **Jira 凭据** 的 `sooperset/mcp-atlassian`（`63` 个 `jira_*` 工具）。若同一进程额外配置 Confluence 凭据，会新增 `35` 个 `confluence_*` 工具（`13,784` 原始 Token）。此外，Atlassian 官方远程 Rovo MCP 采用远程 Streamable HTTP + OAuth 协议，与本地 `stdio` 模式运行路径不同。

| 实测指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **63** 个 | 已超出 Cursor `40` 工具上限（1.58 倍），低于 OpenAI/VS Code `128` 上限 |
| **原始 Schema 体积（`raw_tokens`）** | **22,490** tok/轮 | `112,762` 字节原始 JSON 定义在首轮即写入系统前缀 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **357** tok/个 | 受 FastMCP 框架元数据与长段使用手册共同推高 |
| **精简后体积（`minified_tokens`）** | **11,249** tok/轮 | `minify_tool_schema()` 砍掉 `-50.0%`，但 63 个工具仍全量驻留 |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 通过 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-98.3%** | 从 `22,490` 降至 `387` tok/轮 |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Tool sprawl` | FastMCP 元数据（`>4,500` tok）+ 长描述（`3,004` tok）双驱动 |

对比基准工作站的多服务实测数据（5 个常驻服务 `davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 合计 **193 工具 = 99,331 tok/轮 → 折叠后 387 tok/轮，`-99.6%`**），仅开启 Jira 单模块的 `mcp-atlassian`（`22,490` tok）就已经超过了整套本地 `comfy-mcp`（`39` 工具 ≈ `19,341` tok/轮）的开销。

---

## 为什么 Jira MCP 每轮烧掉 22,490 Token？两层成本拆解

### 第一层：FastMCP 框架元数据、RST 说明书与 16 组工具蔓延

与几乎完全由 `outputSchema` 撑大的 Linear 不同，`sooperset/mcp-atlassian` 的 `22,490` Token 膨胀来自三块叠加：

1. **FastMCP 框架自动注入元数据（合计 `>4,500` Token）**：逐工具统计显示，`mcp-atlassian` 几乎给每个工具都挂满了框架级元数据：
   - **`61/63` 个工具携带 `outputSchema`**（含 `x-fastmcp-wrap-result: true` 包装），占 **`2,196` Token**；
   - **`63/63` 个工具携带 `_meta.fastmcp.tags`**，占 **`1,295` Token**；
   - **`63/63` 个工具携带 `annotations`**（`readOnlyHint` 等），占 **`1,006` Token**；
   - **`63/63` 个工具附带重复 `title` 字段**。
2. **嵌入式操作手册与 RST 长文档（`description` 合计 `3,004` Token）**：最典型的是 `jira_update_proforma_form_answers`，仅一段 RST/Markdown 文档就长达 `1,854` 字符，内嵌 Python 示例代码与 `⚠️ KNOWN LIMITATION - DATETIME fields` 警告，原始高达 `829` Token（精简后仅 `167` Token，文本占比接近 80%）；`jira_update_issue`（`4,286` 字节）则在 12 个参数里塞入了 `{expand:Title}...{expand}` 语法示例、`customfield_10014` 说明与 `attachments_base64` 用法。
3. **跨 16 个 `toolset:jira_*` 分组的工具蔓延**：覆盖 `jira_issues`（10 个）、`jira_projects`（10 个）、`jira_agile`（8 个）、`jira_service_desk`（6 个）、`jira_links`（5 个）、`jira_forms`（3 个）、`jira_watchers`（3 个）等全量功能。普通研发日常只查单和改状态，却要每轮为 Service Desk 队列和 ProForma 表单付税。

#### `sooperset/mcp-atlassian`（纯 Jira）最重的前 5 个工具

| 排名 | 工具名 | 原始 Token | 精简后 Token | 核心膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1,210** | **497** | `4,286` 字节 Schema 含 12 个参数（`fields`、`additional_fields`、`attachments`、Wiki `{expand}` 示例）及 FastMCP 包装 |
| 2 | `jira_get_issue` | **1,030** | **482** | `501` 字符说明 + 10 个参数（`fields`、`expand`、`include`、`epic_summary_children`、`max_epic_children`、`use_display_names`） |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | `1,854` 字符 RST/Markdown 文档内嵌 Python 代码片段与日期限制提示（精简后直降 `79.9%`） |
| 4 | `jira_search` | **674** | **354** | JQL 语法示例、`fields`/`expand`/`projects_filter` 参数及 FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | 多字段建单定义、自定义字段指引与 FastMCP 元数据 |

研发过程中等待单测、编译或 Code Review 超过 5 分钟缓存 TTL 后，这 `22,490` Token 前缀缓存即刻过期重算；而在 Cursor 里，`63` 个工具会直接触发 `40` 工具数红线。

### 第二层：`tools/call` 的 JQL、ADF 与 `*all` 返回体膨胀

比首轮 Schema 更烧钱的是第二层返回体。只要调用 `jira_search` 或 `jira_get_issue` 时传入 `fields="*all"`（或未显式收窄字段），Jira API 就会返回臃肿的 Atlassian Document Format（ADF）嵌套树、HTML 渲染体、完整用户对象、工作流可流转状态数组、SLA 计时器与几十个 `customfield_*` 字段。单次拉取一页 JQL 结果或调用 `jira_batch_get_changelogs` 就能向对话历史注入 `10,000–50,000+` Token，并在后续每一轮继续重播。

---

## 6 套主流 MCP 省 Token 方案公平对比

值得一提的是，**Atlassian Labs 自己就开源了 `mcp-compressor`** 来治理 Jira / Confluence 这类企业级庞大工具集。以下将 6 套真实方案放在同一标准下对比：

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地进程）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需通过 `tool_search_tool_regex_20251119` / `bm25_20251119` 展开 | 初始降约 **~85%** | 仅限 Anthropic/Claude Code（不支持 Cursor / Codex CLI）；不压缩 Layer 2 返回 JSON |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | 封装为 `get_tool_schema` + `invoke_tool`，多档压缩 + 可选 `--shrinkfit`（>20,000 字符） | 初始省 **70%–97%** | 依赖原生编译组件；缺少离线非 MCP 会话账单尸检与缓存雪崩诊断 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 编译型 Go 单二进制（+ Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ 工具投毒（TPA）隔离与 SARIF 扫描 | BM25 大幅降维，绕过 Cursor 40 上限 | 常驻守护进程与审批流对单人配置偏重；不做 Layer 2 无损 JSON 压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离、单工具开关与描述覆盖 | 取决于人工拆分与开关粒度 | 依赖 Docker/数据库；工作区内部不做自动单轮 BM25 折叠；上游 README 提示维护放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`，往返校验）+ 跨调用增量 | GitHub API 省 **59.1%**；冗长 JSON 省 **40%–80%+** | **不折叠第一层 Schema**，单用仍需每轮支付 Jira 63 个工具的 `22,490` Token 起跳税 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/轮），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截断 + `token-autopsy` | Jira 实测 `22,490 -> 387`（**-98.3%**）；5 服务工作站 **-99.6%** | **仅支持 `stdio`**（无法代理 Atlassian 官方远程 Rovo HTTP/OAuth 端点）；要求 **Python >=3.11**；超 `16KB` 硬截断而非 Terse 无损序列化 |

### 诚实选型界线：本地 `mcp-atlassian` vs. 远程官方 Rovo MCP

- **使用本地 `stdio` 版 `sooperset/mcp-atlassian`**（`uvx mcp-atlassian`）：`hardfence mcp-diet` 可零依赖将 63 个工具（或连同 Confluence 共 98 个工具）全部折叠到 `387` tok/轮（纯 Jira 降幅 `-98.3%`），同时用 `16KB` 护栏兜住失控的 JQL 全量拉取。
- **使用 Atlassian 官方远程 Rovo MCP（Streamable HTTP + OAuth）**：`hardfence` 目前不支持远程 HTTP 与 OAuth 代理，此时应当优先选择 **Atlassian Labs `mcp-compressor`**（原生支持 Streamable HTTP、OAuth 及 `--shrinkfit` 超长截断恢复）或 **`mcpproxy-go`**。

---

## 60 秒本地自测与降本清单

先用离线只读命令核查你的 Jira（以及可能同时开启的 Confluence）工具真实开销：

```bash
# 1. 只读测算本地 stdio MCP 的 tools/list 体积（0 联网）
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话中 Schema 缓存击穿与 JQL 大返回体的各自占比
uvx hardfence autopsy --days 7
```

**Jira 工程降本三步走：**
1. **收敛第一层**：若无需 Service Desk 或 ProForma 表单，可通过 `mcp-atlassian` 的 `ENABLED_TOOLS` 裁剪工具面，或直接接入 **`hardfence mcp-diet`** / **`mcp-compressor`** / **`mcpproxy-go`**，将 `63` 个工具收口为 `2–5` 个元工具，顺便解决 Cursor `40` 工具上限。
2. **收窄第二层**：在团队规范或提示词中强制要求 `jira_search`、`jira_get_issue` 显式传 `fields`（如 `summary,status,assignee,priority`），禁用 `*all`；若需无损拉取大批量看板数据，在折叠代理下叠加 **Terse**。
3. **官方远程 Rovo 用户**：直接采用 **`Atlassian Labs mcp-compressor`**（配合 `--shrinkfit`）或 Claude 原生 `defer_loading: true`。

---

## 高频问答（FAQ）

### 1. 为什么只配了 Jira 凭据，`sooperset/mcp-atlassian` 还要占 22,490 Token？
本次实测的 `63` 个 `jira_*` 工具横跨 16 个 `toolset:jira_*` 分组，涵盖敏捷看板、Service Desk 队列、ProForma 表单、关注者与变更历史。其中仅 FastMCP 框架注入的 `outputSchema`（`x-fastmcp-wrap-result`）、`_meta.fastmcp.tags`、`annotations` 与 `title` 就占了 **`>4,500` Token**，长篇操作说明占 **`3,004` Token**。

### 2. 如果在同一 `mcp-atlassian` 进程里再开启 Confluence，体积会涨多少？
本次 `22,490` Token（`63` 工具）为纯 Jira 凭据实测值；同一仓库加上 Confluence 凭据后，会额外暴露 `35` 个 `confluence_*` 工具（`13,784` 原始 Token），合并后总工具数达 `98` 个、首轮 Schema 体积突破 `36,200` Token/轮。

### 3. `hardfence` 能直接用于 Atlassian 官方远程 Rovo MCP 吗？
不能。`hardfence` 的 `mcp-diet` 仅支持本地 `stdio` 进程拉起并要求 Python `>=3.11`，适用于本地 `uvx mcp-atlassian` 等 `stdio` 服务。如果连接远程 Streamable HTTP + OAuth 的官方 Rovo 端点，应选用 `Atlassian Labs mcp-compressor` 或 `mcpproxy-go`。

### 4. 为什么 `jira_update_proforma_form_answers` 精简后从 829 掉到了 167 Token？
该工具的 `description` 包含长达 `1,854` 字符的 RST/Markdown 说明、Python 代码示例以及日期字段已知限制警告，文字部分占了近 80% 的原始 Token。`minify_tool_schema()` 在压缩/截断长文本并剥离 FastMCP 元数据后可压至 `167` Token，但整套 63 个工具仍留有 `11,249` Token；只有折叠成 `mcp_discover` + `mcp_invoke`（`387` Token）才能在首轮省下 `98.3%`。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具实测**：[Linear MCP（77,477 tok）](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
