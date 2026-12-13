**语言：** [English](../../en/tools/gitlab.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# GitLab MCP Token 消耗实测：默认 40 工具吞掉 14,601 Token，开启全量工具集可暴涨至 288 个

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、局限与开源链接，对 `hardfence` 自身短板亦不做回避；所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

在企业内网或私有化研发流水线中，GitLab MCP 承担着合并请求（Merge Request）评审、行内 Diff 批注、CI/CD Pipeline 排障、Issue 流转与发布管理等核心工作。单看表面，社区主流的 [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) 比动辄一百五十个工具的仓库服务克制得多：在默认配置下，它暴露 **`40` 个核心工具，每轮消耗 `14,601` Token**，刚好卡在 Cursor 的 `40` 工具上限边缘。

但对 `@zereight/mcp-gitlab` 做完本机 `stdio` 实测与 Schema 逐层解剖后，两个真实隐患立刻暴露出来：第一，这 `40` 个默认工具依然拥有高达 **`365` Token/工具** 的平均密度（其中 `78.6%` 为深层 `inputSchema`），`minify_tool_schema()` 仅能砍掉 `24.2%`（剩余 `11,068` Token）；第二，一旦通过环境变量打开 CI 流水线、Wiki 或全量工具集（`USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all`），注册工具数会瞬间从 **`40` 个暴涨至最多 `288` 个**，直接击穿各类客户端上限并引爆冷启动账单。

---

## 数据来源边界与实测总览

- **数据来源边界**：**`本机实测`**（`local_measured`）
- **核验依据（`evidence_ref`）**：Local stdio probe (`mcp_probe.probe_server`): `GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（全矩阵 50 篇统一口径）
- **动态工具集膨胀提示**：`40` 工具 / `14,601` Token 为 `@zereight/mcp-gitlab` 默认核心档位；开启 `USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all` 等开关后会扩展至最多 **`288` 个工具**（横跨 23 个分类）。服务端内置的 `discover_tools` 描述甚至明确警告开发者谨慎使用 `GITLAB_TOOLSETS=all`（`"(loads ~all schemas)"`）。

| 实测指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **40** 个（默认） | 刚好顶住 Cursor `40` 上限；全开工具集后飙升至最多 **288** 个 |
| **原始 Schema 体积（`raw_tokens`）** | **14,601** tok/轮 | `48,794` 字节紧凑 JSON 在第 1 轮即注入上下文前缀 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **365** tok/个 | 单工具密度高于 `github`（`308` tok/个） |
| **精简后体积（`minified_tokens`）** | **11,068** tok/轮 | `minify_tool_schema()` 仅降 **-24.2%**，入参树占比极高 |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 经 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-97.3%** | 默认档 `14,601 -> 387` tok/轮；扩展工具集下省流幅度更高 |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 6 层嵌套 Diff 坐标对象 + 可膨胀至 288 工具的目录架构 |

对照工作站多服务基准（`davinci-resolve` 37 / 39,780、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471，**5 项合计 193 个工具 = 99,331 tok/轮 → 折叠后 `387` tok/轮，`-99.6%`**），默认版 GitLab MCP（`14,601` tok）低于 `comfy-mcp`（`39` 个工具 ≈ `19,341` tok/轮），约为 `github`（`158` 工具 = `48,589` tok）的三成——但只要多挂一个其他 MCP 或开启 Pipeline/Wiki 工具集，就立刻变成高耗能大户。

---

## 为什么 GitLab MCP 每轮烧掉 14,601+ Token？两层机制拆解

### 第一层：`inputSchema` 深度（`78.6%`）与内置 `discover_tools` 的局限

拆解 `@zereight/mcp-gitlab` 默认 `40` 个工具的字段构成：
- **`inputSchema`：`11,480` Token（占比 `78.6%`）**——核心来自 MR 行内评论定位对象与多维度列表过滤参数。
- **`description`：`1,731` Token（占比 `11.9%`）**（平均约 `43` tok/工具）。
- **`annotations`：`472` Token（`3.2%`）**、**`name`：`209` Token（`1.4%`）**，`outputSchema` 为 `0`。

值得一提的是，`@zereight/mcp-gitlab` 自带了两个元工具 `discover_tools` 与 `help`，把 23 个能力域（`core`、`merge_requests`、`issues`、`repositories`、`branches`、`projects`、`labels`、`ci`、`groups`、`pipelines`、`milestones`、`wiki`、`releases`、`tags`、`snippets`、`users`、`workitems`、`webhooks`、`search`、`variables`、`dependency_proxy`、`vulnerabilities`、`orbit`）做了分组说明；同时 **40/40 全量工具都内嵌了 `jmespath` 参数**，允许模型按需裁剪返回字段。

但为什么默认启动依然要交 `14,601` Token？因为那 `40` 个核心工具仍全部直出在 `tools/list` 里，内置 `discover_tools` 只是会话期动态激活补充类别，并不能把常驻核心工具压缩成 `387` Token 的微内核；在 Cursor 里挂载 GitLab 后，哪怕再加一个 `filesystem`（16 工具 = 5,769 Token）或 `chrome-devtools`（33 工具 = 9,165 Token）就会立刻超出 `40` 工具上限。

#### `@zereight/mcp-gitlab` 最重的前 5 个工具（默认 40 工具档位）

| 排名 | 工具名 | 原始 Token | 精简后 Token | 核心膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1,713** | **803** | 深度达 6 层的嵌套 `position` 对象（含 `base_sha`、`start_sha`、`head_sha`、`position_type`、`new_path`、`old_path`、`new_line`、`old_line` 及起止 `line_range` 坐标） |
| 2 | `list_issues` | **903** | **743** | 10 项 `order_by` 枚举、`issue_type`（`issue`/`incident`/`test_case`/`task`）、`scope`、`state`、`sort` 外加 15+ 过滤参数与 `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | 详尽的 MR 筛选条件（`reviewer_id`、`approved_by_usernames`、`my_reaction_emoji`、`wip` 等）与 `jmespath` |
| 4 | `list_projects` | **518** | **472** | 可见性、成员权限、统计开关与检索谓词 |
| 5 | `update_issue` | **499** | **412** | 多字段 Issue 更新入参（`state_event`、`labels`、`assignee_ids`、`milestone_id`、`due_date`） |

在日常研发中，等待 GitLab CI Runner 跑完超过 5 分钟导致 Prompt Cache TTL 过期、切换特性分支、或拉起多个并行审查子代理，都会把 `14,601` Token（若开全量工具集则远超此数）重新全额计入账单。

### 第二层：`tools/call` 返回体、`jmespath`、`16KB` 护栏与 `Terse`

在第二层（返回体膨胀）上，`list_merge_requests`、`get_merge_request_diffs`、`list_issues` 和流水线日志一旦不加收敛，就会吐出几十 KB 乃至上百 KB 的 JSON（含海量用户头像、完整 Diff Hunk 与作业日志）。`40/40` 工具内建的 `jmespath` 本意就是让模型只投影必要字段（如 `[].{iid:iid,title:title,state:state}`），但只要模型偷懒省略该参数，全量载荷就会在后续每一轮对话中滚雪球重播。此时：
- **`hardfence mcp-diet`** 会在 `mcp_invoke` 出口强制执行 **`16KB`（`16,384 B`）硬截断护栏**并给出分页/过滤提示，防止单次 Diff 直接冲垮会话。
- **`Terse`** 则在不截断的前提下，对列表返回的重复 JSON 键名执行 **`40%–80%+` 无损压缩**，适合必须完整保留长列表记录的场景。

---

## 6 套主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地代理）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需通过 `tool_search_tool_regex_20251119` / `bm25_20251119` 展开 | 初始降约 **~85%** | **绑定 Anthropic/Claude Code**（无法用于 Cursor/Codex）；不压缩 Layer 2 返回 JSON |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，多级压缩 + `--shrinkfit`（>20,000 字符） | 初始省 **70%–97%** | 含原生编译依赖；不含离线非 MCP 会话账单尸检与缓存雪崩诊断 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 编译型 Go 单二进制（+ 内嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔离与 SARIF 扫描 | BM25 大幅降维，绕过 `40`/`128` 上限 | 常驻 Go 守护进程与审批流较重；不做 Layer 2 无损 JSON 压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 物理隔离与单工具开关 | 取决于人工拆分粒度 | 依赖 Docker/数据库栈；**工作区内部不做单轮自动 BM25 折叠**；上游维护放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`，往返校验）+ 增量编码 | GitHub API 省 **59.1%**；冗长 JSON 省 **40%–80%+** | **不折叠第一层 Schema**——默认 `14,601` Token（或 288 工具）仍会全量加载 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/轮），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截断护栏 + `token-autopsy` | GitLab 默认降 **-97.3%**（`14,601 -> 387`）；5 服务工作站 **-99.6%**（`99,331 -> 387`） | **仅支持 `stdio`**（无法代理自建远程 HTTP/OAuth GitLab MCP 网关）；强制 **Python >=3.11**；超 `16KB` 硬截断而非无损编码 |

### 部署边界：`stdio` 本地进程 vs. 私有化 HTTP/OAuth GitLab MCP

很多企业团队把 GitLab MCP 部署在内网 Kubernetes 网关上，通过 Streamable HTTP 或 OAuth 接入客户端。需要坦诚说明：**`hardfence` 目前仅支持本地 `stdio`**，不代理远程 HTTP/OAuth；此类场景应优先选用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（若全员仅用 Claude Code 则可直接开启 `defer_loading`）。而在本机运行 `npx -y @zereight/mcp-gitlab` 的 `stdio` 开发者，用 `hardfence mcp-diet` 即可把 `40` 个核心工具乃至开启 Pipeline/Wiki 后的上百个工具统一压平至 `387` Token/轮。

---

## 60 秒本地自测与选型落地建议

先核查自己当前是否开启了扩展工具集，以及过去 7 天的真实消耗来源：

```bash
# 1. 只读扫描本地 stdio MCP 的 tools/list 账单（0 联网）
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话账单（Schema 税 vs MR Diff 重播 vs 缓存击穿）
uvx hardfence autopsy --days 7
```

**GitLab 场景快速选型：**
1. **默认 40 工具 + 仅用 Claude Code**：启用 `defer_loading: true`，或在系统提示词里强制要求查询列表时传 `jmespath` 投影。
2. **多客户端混用本地 `stdio`（Cursor `40` 上限需叠加其他 MCP，或开启了 `USE_PIPELINE` / `288` 工具全集）**：用 **`hardfence mcp-diet`**（`14,601 -> 387` tok/轮，`-97.3%`）或 **`mcpproxy-go`** 折叠。
3. **私有化远程 HTTP / OAuth GitLab MCP**：选用 **`mcp-compressor`** 或 **`mcpproxy-go`**。
4. **经常拉取完整 MR / Issue JSON 列表且不可接受截断**：在折叠代理下叠加 **`Terse`** 与 `jmespath` 参数过滤。

---

## 高频问答（FAQ）

### 1. `@zereight/mcp-gitlab` 默认（`40` 工具 = `14,601` Token）与开启 `USE_PIPELINE`、`USE_GITLAB_WIKI` 或 `GITLAB_TOOLSETS=all`（`288` 工具）差异有多大？
本机 `stdio` 实测默认核心配置暴露 **`40` 个工具 = `14,601` Token/轮**（单工具均值 `365` tok，精简后 `11,068` tok）。但该服务通过环境变量控制 23 个业务域工具集，开启流水线、Wiki 或 `GITLAB_TOOLSETS=all` 后工具数可扩展至最多 **`288` 个**——连内置 `discover_tools` 的说明文本都专门警告不要开启 `GITLAB_TOOLSETS=all`（`"(loads ~all schemas)"`），以免 Schema 体积成倍暴涨并撑爆客户端上限。

### 2. `@zereight/mcp-gitlab` 已经自带 `discover_tools` 和 `jmespath`，为什么还要在前面加 `mcp-diet`（`387` Token）或 `mcp-compressor`？
因为内置 `discover_tools` 是会话内动态加载扩展模块的辅助工具，并不会把默认常驻的那 `40` 个核心工具（包含 `1,713` Token 的 `create_merge_request_thread` 与 `903` Token 的 `list_issues`）从 `tools/list` 里拿掉——首轮依然白交 `14,601` Token，且在 Cursor 里刚好顶满 `40` 工具上限。前置 `mcp-diet` 后，初始暴露面直接收敛为 `387` Token/轮（`-97.3%`），同时 `mcp_invoke` 仍可透传 `jmespath` 参数。

### 3. 本地 `stdio` 与远程 HTTP/OAuth GitLab MCP 在选型上有什么区别？
`hardfence` 的 `mcp-diet` 仅支持本地 `stdio`（如 `npx -y @zereight/mcp-gitlab`）并要求 Python `>=3.11`，优势是零外部依赖与自带 `token-autopsy` 会话审计；如果你的 GitLab MCP 部署在企业内网远程 HTTP/SSE/OAuth 网关后方，请使用原生支持远程传输的 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**。

### 4. 在 `list_merge_requests` 和 `get_merge_request_diffs` 上，`jmespath`、`Terse` 和 `hardfence` 的 `16KB` 截断怎么配合？
`jmespath`（40/40 工具均支持）在服务端生成返回体前先做字段裁剪；如果模型忘记传 `jmespath` 或请求了巨型代码 Diff，**`hardfence mcp-diet`** 会用 **`16KB`（`16,384 B`）硬截断护栏**保底并给出分页提示；若你需要在不丢尾部记录的前提下尽量压小结构化 JSON 列表，可在第一层折叠代理下方叠加 **`Terse`** 实现 `40%–80%+` 无损压缩。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具实测**：[GitHub MCP（48,589 tok）](../tools/github.md) · [Jira MCP（22,490 tok）](../tools/jira.md) · [Kubernetes MCP（7,094 tok）](../tools/kubernetes.md)
