**语言：** [English](../../en/tools/github.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# GitHub MCP Token 消耗实测：为什么 158 个工具每轮吞掉 48,589 Token，纯 Schema 精简却只降 27.3%？

> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议；历史评测基线 `v1.1.3`，2026-12-13 核实当前 PyPI / GitHub Release 版本为 `v1.1.6`；npm 注册表未发布，仅提供 GitHub 安装包；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、适用边界与开源链接，对 `hardfence` 自身局限亦不做回避；安装后离线演示请用 `hardfence demo all`（`uvx` 首次运行可能下载；`mcp-audit` 会按配置启动上游 `stdio` 服务，请仅审计可信配置，上游进程可能联网或产生费用）。

把 GitHub 接入 Claude Code、Cursor、Codex CLI 或 Antigravity，通常是研发团队配置 MCP（Model Context Protocol）的第一步：不用切出编辑器，AI 就能直接查看 Pull Request 差异、拉取 GitHub Actions 失败日志、管理 Issue 与项目看板、检查代码安全告警。

但只要拆开官方 [`github/github-mcp-server`](https://github.com/github/github-mcp-server) 的工具快照，账单真相就会立刻浮出水面：**在 `158` 个去重工具下，GitHub MCP 仅第一层 `tools/list` 静态 Schema 每轮就固定消耗 `48,589` Token**——接近 200k 上下文窗口的四分之一。更反直觉的是，哪怕用 `minify_tool_schema()` 把描述和元数据全部压缩，体积也**仅下降 `27.3%`（仍剩 `35,342` Token）**：因为 GitHub MCP 高达 **`80.2%`（`38,972` Token）的体积集中在深层嵌套的 `inputSchema` 入参和超长枚举里**，而不是文字描述或 `outputSchema`。

---

## 数据来源边界与评测总览

- **数据来源边界**：**`公开仓库实查估算`**（`public_repo_extracted`）
- **核验依据（`evidence_ref`）**：`https://github.com/github/github-mcp-server` (commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, excluding 7 `*_output.snap`)
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（针对紧凑 UTF-8 JSON 计算，50 篇评测全矩阵统一口径）
- **快照与特性开关提示**：`158` 个去重工具提取自 `pkg/github/__toolsnaps__/*.snap` 共 `159` 份工具快照（已剔除 7 份 `*_output.snap` 输出测试快照；其中 `get_job_logs` 存在两个互斥特性开关变体：`get_job_logs.snap` 与 `get_job_logs_actions.snap`）。实际运行时若通过 `--toolsets` 裁剪模块，注册工具数会随配置变化。

| 实测指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **158** 个 | 直接击穿 Cursor `40` 工具上限（`3.95` 倍）与 OpenAI/VS Code `128` 函数上限（`1.23` 倍） |
| **原始 Schema 体积（`raw_tokens`）** | **48,589** tok/轮 | `162,821` 字节紧凑 JSON 在第 1 轮即注入系统前缀 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **308** tok/个 | 单个工具并不算最极端，但 158 个广域目录叠加后体量惊人 |
| **精简后体积（`minified_tokens`）** | **35,342** tok/轮 | `minify_tool_schema()` 仅省 **-27.3%**，入参树依然庞大 |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 经 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-99.2%** | 从 `48,589` 降至 `387` tok/轮 |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema` 占 `80.2%`，另有 32 项事件枚举等结构冗余 |

放到工作站多服务基准下对比：我们日常常驻的 5 个 MCP Server（`davinci-resolve` 37 工具 / 39,780 tok、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471）**合计 193 个工具 = 99,331 tok/轮**（折叠后 `387` tok/轮，`-99.6%`；仅指该特定工作站 193 个工具与代理入口的 Schema 估算体积差，不等于每轮固定计费或实际省钱 99.6%）。仅挂载一个全量 GitHub MCP，就吃掉了整套五服务工作站近一半（`48.9%`）的预算，更是单独实测 `comfy-mcp`（`39` 个工具 ≈ `19,341` tok/轮）的 **`2.51` 倍**。

---

## 为什么 GitHub MCP 每轮吞掉 48,589 Token？两层成本结构拆解

### 第一层：`tools/list` 入参密度（`80.2%` `inputSchema`）与客户端硬上限

与 `sentry`（`51.1%` 体积来自 `outputSchema`）或 `filesystem`（文字说明与元数据超过入参）截然不同，`github/github-mcp-server` 的工具快照中 **`outputSchema` 为 `0`、`annotations` 也为 `0`**。按顶层 JSON 字段拆解 `48,589` Token：

- **`inputSchema`：`38,972` Token（占比 `80.2%`）**——涵盖深层嵌套过滤器、多态 `method` 分发器与密集枚举。
- **`description`：`6,542` Token（占比 `13.5%`）**——平均每个工具仅约 `41` Token，说明作者写得已经很克制。
- **`name`：`951` Token（占比 `2.0%`）**，其余为 JSON 结构括号与键值包装开销。

正因为超过八成的体积是硬核入参结构，单纯删掉注释和空白只能把 `48,589` 降到 `35,342`（`-27.3%`）。不仅每轮仍白白烧掉 `3.5 万+` Token，还依然保留着 **`158` 个工具**——一挂载就突破 **Cursor 的 `40` 工具上限** 与 **OpenAI / VS Code 的 `128` 函数上限**，导致部分工具被静默截断或直接报错拒载。

整个目录跨越十余个完整业务面：Actions 工作流与日志（`actions_*`、`get_job_logs`）、Issue / Sub-issue / 依赖关系、Pull Request 与评审线程、Projects v2、仓库 Rulesets、Custom Properties、代码/密钥/Dependabot 安全扫描与全局漏洞库、Copilot 指派与审查（`assign_copilot_to_issue`、`request_copilot_review`）、Discussions、Gists 与通知。而日常写代码往往只用到 4～6 个 PR 与 Issue 工具。

#### `github/github-mcp-server` 最重的前 5+1 个工具（Top Heavy Tools）

| 排名 | 工具名 | 原始 Token | 精简后 Token | 核心结构膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2,125** | **1,259** | 深度 4 层 `inputSchema`，内嵌 10 项 `method` 多态枚举（`add_project_item`、`update_project_item`、`update_project_items`、`delete_project_item`、`create_project_status_update`、`create_project_view`、`update_project_view`、`delete_project_view`、`create_project`、`create_iteration_field`）及 `filter`、`field_name` 等字段 |
| 2 | `custom_properties_write` | **1,176** | **524** | 深度达 6 层的嵌套 `properties` 对象，覆盖 `enterprise`、`level`、`org`、`owner`、`properties`、`repo` |
| 3 | `issue_write` | **1,138** | **627** | 深度 3 层多态创建/编辑参数（`assignees`、`body`、`duplicate_of`、`issue_fields`、`issue_number`、`labels`、`method`、`milestone`） |
| 4 | `repository_ruleset_read` | **1,005** | **626** | 多层级规则集查询参数（`actor_name`、`branch`、`enterprise`、`evaluate_status`、`includes_parents`、`level`、`method`、`org`） |
| 5 | `create_repository_ruleset` | **965** | **548** | 深度 3 层仓库保护规则配置（`bypass_actors`、`conditions`、`enforcement`、`enterprise`、`level`、`name`、`org`、`owner`） |
| 6 *(典型代表)* | `actions_list` | **782** | **593** | 在 `workflow_runs_filter` 内塞入 **32 项 `event` 触发事件枚举**（`branch_protection_rule`、`check_run`、`pull_request_target`、`workflow_dispatch` 等）及 4 项 `method` 枚举 |

很多人寄希望于 Prompt Caching，但在实际开发节奏里，切 Git 分支、等 CI 或单测超过 5 分钟导致缓存 TTL 过期、拉起并行子代理（每个子代理都要冷启动重写一遍 `48,589` Token 前缀），或触发上下文自动压缩（Compaction），都会瞬间击穿前缀缓存。

### 第二层：`tools/call` 返回体雪球效应与 GitHub API 实测

进入调用阶段后，**第二层（返回体膨胀）** 同样凶猛。用 `pull_request_read` 拉取大型 PR Diff、调用未收紧分页的 `list_issues` / `search_code`，或用 `get_job_logs` 拉取冗长 CI 报错日志，会把大量重复的 GitHub JSON 字段（`user`、`avatar_url`、`html_url`、`node_id`、`labels`、`reactions`）直接写入会话历史，并在后续每一轮对话尾部反复重播。**`Terse` 对 GitHub API JSON 负载做过独立基准测试，仅靠无损去重重复键名与结构就能把返回体压缩 `59.1%`**，足以证明 GitHub API 返回结构中的冗余比例之高。

---

## 6 套主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地代理）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需通过 `tool_search_tool_regex_20251119` / `bm25_20251119` 展开 | 初始降约 **~85%** | **仅限 Anthropic/Claude Code**，帮不了 Cursor `40` 上限或 Codex CLI；不压缩 Layer 2 返回体 |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 门面，多级压缩 + `--shrinkfit`（>20,000 字符） | 初始省 **70%–97%** | 含原生 Rust/PyO3 编译依赖；不含离线非 MCP 会话账单尸检与缓存雪崩诊断 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 编译型 Go 单二进制（+ 内嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔离与 SARIF 扫描 | BM25 大幅降维，绕过 `40`/`128` 上限 | 常驻 Go 守护进程与审批流较重；不做 Layer 2 无损 JSON 结构压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 物理隔离与单工具开关 | 取决于人工拆分粒度 | 依赖 Docker/数据库栈；**工作区内不做单轮自动 BM25 折叠**；上游 README 提示维护节奏放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`，往返校验）+ 增量编码 | GitHub API 实测省 **59.1%**；冗长 JSON 省 **40%–80%+** | **不折叠第一层 Schema**——单独用时 `158` 个工具与 `48,589` Token 仍会全量加载 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16 KiB` 上限 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 检查指定显式导入不含网络模块）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/轮），`<0.2ms` BM25 + `minify_tool_schema()` + `16 KiB` 序列化调用结果上限 + `token-autopsy` | GitHub Schema 体积差 **-99.2%**（`48,589 -> 387`）；5 服务工作站 **-99.6%**（`99,331 -> 387`） | **仅支持 `stdio`**（无法代理远程 HTTP/OAuth GitHub MCP 端点）；强制 **Python >=3.11**；默认 **`16 KiB`（`16,384 B`）约束序列化调用结果**（非全传输上限），不做 Terse 无损编码；AST 不拦截子进程运行时流量 |

### 上游 `--toolsets` 裁剪 vs. 折叠代理 vs. 叠加 `Terse`

`github/github-mcp-server` 原生支持 `--toolsets` 参数（如 `--toolsets repos,issues,pull_requests`），可以关闭 Projects、Custom Properties 或 Security Advisories。对于静态轻量团队，这是有用的第一步；但即使只开 3 个模块，往往仍有 45–60 个工具（依然超出 Cursor `40` 上限），且 `issue_write`（`1,138` tok）等重型入参依然全量常驻。

对于本地 `stdio` 模式（`docker run -i ghcr.io/github/github-mcp-server` 或本地二进制 `github-mcp-server stdio`），用 **`hardfence mcp-diet`** 可一次性把 `158` 个工具折叠为 `387` tok/轮（`-99.2%`），并用 `16KB` 护栏兜底超长 `get_job_logs` 输出。如果你在 PR/Issue 巡检中频繁拉取 `16KB`–`50KB` 的多条 JSON 列表且不希望尾部条目被截断，建议在 **`mcp-diet`（或 `mcp-compressor`）之下叠加 `Terse`**，兼顾 `-99.2%` 的首层折叠与 `59.1%` 的 GitHub API 返回体无损压缩。若你连接的是远程 HTTP/OAuth 托管端点，请直接选用 **`mcp-compressor`** 或 **`mcpproxy-go`**（`hardfence` 暂不支持 HTTP/OAuth）。

---

## 60 秒本地自测与选型落地建议

先用命令核查你的 GitHub MCP 真实配置开销（`uvx` 首次运行可能下载；安装后离线演示请用 `hardfence demo all`；`mcp-audit` 会按配置启动上游 `stdio` 服务，请仅审可信配置，上游进程可能联网或产生费用）：

```bash
# 1. 只读扫描本地 stdio MCP 的 tools/list 开销（仅审可信配置）
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话账单中“冷启动 Schema vs 返回体重播 vs 缓存击穿”的真实占比
uvx hardfence autopsy --days 7
```

**GitHub 场景快速选型：**
1. **纯 Claude Code / Anthropic API**：开启原生 `defer_loading: true`，若长期不用 Projects/Rulesets 可配合 `--toolsets` 进一步收窄范围。
2. **Cursor（`40` 上限）或 OpenAI/VS Code（`128` 上限）本地 `stdio`**：用 **`hardfence mcp-diet`**（零依赖 `387` tok/轮）、**`mcpproxy-go`**（需要 TPA 防投毒时）或 **`mcp-compressor`** 包裹，彻底绕开工具数硬限制。
3. **远程 HTTP / OAuth GitHub MCP**：选用 **`mcp-compressor`** 或 **`mcpproxy-go`**（`hardfence` 仅支持 `stdio`）。
4. **高频批量拉取 PR / Issue 列表**：在 Layer 1 折叠代理下叠加 **`Terse`**，将 GitHub API 返回 JSON 无损压缩 `59.1%`。

---

## 高频问答（FAQ）

### 1. 为什么 `github/github-mcp-server` 的 158 个工具消耗 48,589 Token，而 Schema 精简（`35,342` Token）只省了 27.3%？
因为 GitHub MCP 高达 `80.2%`（`38,972` Token）的重量分布在 `inputSchema` 入参定义中，而文字 `description` 仅占 `13.5%`、`outputSchema` 为 `0`。像 `projects_write`（原始 `2,125` / 精简后 `1,259`）、深度 6 层的 `custom_properties_write`（`1,176` / `524`）以及带 32 项事件枚举的 `actions_list`（`782` / `593`），剥离注释后依然非常庞大，必须通过 BM25 按需折叠（`mcp-diet` → `387` tok，`-99.2%`）或 `defer_loading` 才能消除剩余 `3.5 万+` Token 开销。

### 2. 只靠 `--toolsets` 参数裁剪 GitHub 工具集够不够，什么时候仍需 `mcp-diet` 或 `mcp-compressor`？
如果你永远只用某十几个固定工具，`--toolsets` 可以直接砍掉一半以上的模块。但只要组合启用 `repos,issues,pull_requests,actions` 并搭配另外 1–2 个 MCP 服务，总工具数仍极易突破 Cursor `40` 工具上限，且临时需要查一次安全告警还得改配置重启。BM25 代理可以在保留全部 `158` 个工具随叫随到的前提下，把首轮开销锁定在几百 Token。

### 3. `hardfence`（`387` Token，仅 `stdio`）与 `Terse`（GitHub API 降 `59.1%`）在 GitHub 场景如何互补？
两者针对完全正交的两层成本：`hardfence mcp-diet` 把第一层 `tools/list` 从 `48,589` Token 折叠为 `387` Token/轮（`-99.2%`），并用 `16KB` 截断防止巨型 CI 日志撑爆对话；`Terse` 则在第二层 `tools/call` 无损压缩重复键名的 GitHub JSON 返回体（实测省 `59.1%`），但不折叠初始 Schema。两者串联可以同时压低冷启动税与多轮历史雪球。

### 4. 为什么 158 个 GitHub 工具会击穿 Cursor 40 上限与 OpenAI 128 上限，哪些代理能解决？
客户端对单次推理请求注入的工具声明数量设有硬上限（Cursor 为 `40` 个，OpenAI / VS Code 为 `128` 个），全量 `github-mcp-server`（`158` 工具）单独就会超标。通过代理把上游工具收敛为 2–5 个检索/调用元工具——例如 `hardfence mcp-diet`（`mcp_discover` + `mcp_invoke`）、Atlassian `mcp-compressor`（`get_tool_schema` + `invoke_tool`）或 `mcpproxy-go`（`retrieve_tools`, `describe_tool`, `call_tool_*`）——即可让客户端稳定运行全量 GitHub 能力。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具实测**：[GitLab MCP（14,601 tok）](../tools/gitlab.md) · [Sentry MCP（90,743 tok）](../tools/sentry.md) · [Linear MCP（77,477 tok）](../tools/linear.md)
