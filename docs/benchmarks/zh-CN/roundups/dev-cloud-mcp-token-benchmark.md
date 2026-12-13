[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [索引目录](../index.md)

# 浏览器、开发与云基建 MCP 实测横评（15 款工具）：1,064 个子工具与 50.7 万 Token 的冷启动拆账

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 开源协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。为确保本横评对研发、运维与平台工程团队具备真实参考价值，下文对所有对比方案均如实列出其架构优势、适用边界与一手仓库/文档链接，对 `hardfence` 自身的短板（目前仅支持本地 `stdio`、无 Web GUI、无远程 HTTP/OAuth 代理、硬性要求 Python `>=3.11`、仅做 `16KB` 硬截断而不做无损 JSON 重编码）也同样如实披露；所有本机实测数据均可通过 `uvx hardfence mcp-audit` 在零联网环境下离线复现。

在《[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md)》统计的四大领域中，**浏览器自动化、研发工具链与云基础设施（Category 2）** 是名副其实的“Token 消耗第一大户”：仅 **15 款主流 MCP Server**（其中 **9 款本机实测**、**6 款公开仓库实查估算**），就暴露了多达 **1,064 个上游子工具**，原始冷启动 Schema 开销累计达到 **507,596 tok/轮**（占全量 50 款工具总开销的 **47.4%**），即使经过深度字段精简也仍有 **228,875 minified tokens**。

开发与云基建团队遇到的不仅是“账单爆表”，更常见的是**硬性截断故障**：只要同时挂上 `github`（158 工具）和 `linear`（198 工具），或者开启 `cloudflare`（172 工具）与 `azure --mode all`（133 工具），就会立刻撞穿 Cursor 的 **40 工具上限** 与 OpenAI 系的 **128 函数上限**，导致工具被静默截断甚至拒绝初始化。

---

## 一、数据来源边界与全领域 15 款工具实测拆账

所有数据均统一采用 `hardfence` 的确定性估算公式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）计算，并严格标明 **本机实测**（本地 `stdio` 探针或工作站 MCP 缓存快照，已脱敏本机路径）与 **公开仓库实查估算**（锁定开源仓库固定 Commit 提取真实工具注册定义）。

此外，本领域的 [`chrome-devtools`](../tools/chrome-devtools.md)（33 工具 = `9,165` tok/轮）也是我们实验室 5 项常驻工作站基准（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471，合计 **193 工具 = 99,331 tok/轮**，经 `hardfence mcp-diet` 折叠后 **387 tok/轮 / -99.6%**）的固定组成部分。

下表按原始 Schema Token 开销（`raw_tokens`）降序排列全部 15 款浏览器、开发与云基建 MCP：

| 排名 | MCP 工具（单篇详评） | 数据来源 | 工具数 | 原始 tok/轮 | 均值/工具 | Minified | 折叠后 | 削减率 | 膨胀标签 | 最重子工具（Raw / Minified） | 关键模式与工程注记 |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- | :--- |
| 1 | [Sentry MCP](../tools/sentry.md) | 本机实测 | 79 | **90,743** | 1,149 | 29,804 | 387 | 99.6% | 冗长描述、深层 Schema、冗余枚举 | `get_issue_details` (5,295 / 308)、`get_alert_rule` (2,966 / 279)、`get_issue_activity` (2,304 / 257) | 50 强总榜第 1 大户；单工具均值达 1,149 tok |
| 2 | [Linear MCP](../tools/linear.md) | 本机实测 | 198 | **77,477** | 391 | 29,473 | 387 | 99.5% | 深层 Schema、冗余枚举、工具泛滥 | `linear_searchIssues` (2,098 / 731)、`linear_updateDocument` (1,134 / 455)、`linear_createManagedOAuthApplication` (1,016 / 556) | 实测 `@tacticlaunch/mcp-linear`（198 工具）；社区极简版 `jerhadf/linear-mcp-server` 仅 5 工具 |
| 3 | [CUA Driver MCP](../tools/cua-driver.md) | 本机实测 | 63 | **63,122** | 1,002 | 19,211 | 387 | 99.4% | 冗长描述、深层 Schema、冗余枚举 | `get_window_state` (3,995 / 685)、`start_session` (2,428 / 809)、`drag` (2,263 / 761) | 实时二进制探针 63 工具（63,122）；工作站缓存快照为 41,836 |
| 4 | [Cloudflare MCP](../tools/cloudflare.md) | 仓库提取 | 172 | **55,112** | 320 | 30,560 | 387 | 99.3% | 深层 Schema、冗余枚举、工具泛滥 | `query_worker_observability` (1,997 / 745)、`get_bots_data` (1,506 / 694)、`get_http_data` (1,496 / 558) | 聚合 `mcp-server-cloudflare` 全域 Worker；官方新版 `cloudflare/mcp` 已转为 2 工具 Code Mode |
| 5 | [Firecrawl MCP](../tools/firecrawl.md) | 本机实测 | 39 | **52,954** | 1,358 | 16,174 | 387 | 99.3% | 冗长描述、深层 Schema、冗余枚举 | `jobs_search` (3,562 / 535)、`firecrawl_search` (3,114 / 1,367)、`firecrawl_research_lookup_protein` (2,987 / 164) | 开发与云类中单工具均值最高（1,358 tok/工具） |
| 6 | [Azure MCP](../tools/azure.md) | 仓库提取 | 133 | **48,933** | 368 | 26,976 | 387 | 99.2% | 冗长描述、深层 Schema、冗余枚举 | `azmcp_cloudarchitect_design` (1,397 / 309)、`azmcp_deploy_architecture_diagram_generate` (1,188 / 582) | 提取 `--mode all` 133 命令；默认 `namespace` 模式收敛为 ~32 个路由工具避开 VS Code 128 上限 |
| 7 | [GitHub MCP](../tools/github.md) | 仓库提取 | 158 | **48,589** | 308 | 35,342 | 387 | 99.2% | 深层 Schema、冗余枚举、元数据噪声 | `projects_write` (2,125 / 1,259)、`custom_properties_write` (1,176 / 524)、`issue_write` (1,138 / 627) | 从 159 份快照提取 158 个去重工具（`get_job_logs` 含 2 个互斥特性分支，排除 7 份输出快照） |
| 8 | [Jira / Atlassian MCP](../tools/jira.md) | 本机实测 | 63 | **22,490** | 357 | 11,249 | 387 | 98.3% | 冗长描述、工具泛滥 | `jira_update_issue` (1,210 / 497)、`jira_get_issue` (1,030 / 482)、`jira_update_proforma_form_answers` (829 / 167) | 实测 `sooperset/mcp-atlassian` 仅开启 Jira 凭证 |
| 9 | [GitLab MCP](../tools/gitlab.md) | 本机实测 | 40 | **14,601** | 365 | 11,068 | 387 | 97.3% | 深层 Schema、冗余枚举、工具泛滥 | `create_merge_request_thread` (1,713 / 803)、`list_issues` (903 / 743)、`list_merge_requests` (844 / 723) | 默认核心档 40 工具；若开启 `USE_PIPELINE`/`USE_GITLAB_WIKI` 等可选集可达 288 工具 |
| 10 | [Chrome DevTools MCP](../tools/chrome-devtools.md) | 本机实测 | 33 | **9,165** | 278 | 6,073 | 387 | 95.8% | 冗长描述、深层 Schema、冗余枚举 | `emulate` (712 / 434)、`get_css_styles` (602 / 266)、`set_logpoints` (587 / 147) | 5 项常驻基准成员之一 |
| 11 | [Kubernetes MCP](../tools/kubernetes.md) | 仓库提取 | 23 | **7,094** | 308 | 3,818 | 387 | 94.5% | 冗长描述 | `resources_list` (704 / 346)、`pods_top` (545 / 278)、`pods_list_in_namespace` (521 / 257) | 仅计入默认 `core`+`config`（23 工具）；开启 `helm`/`metrics`/`logs` 等可选组再增 43+ 工具 |
| 12 | [Playwright MCP](../tools/playwright.md) | 本机实测 | 25 | **6,049** | 242 | 3,782 | 387 | 93.6% | 深层 Schema、元数据噪声、工具泛滥 | `browser_take_screenshot` (476 / 250)、`browser_emulate_media` (369 / 300)、`browser_fill_form` (350 / 171) | `@playwright/mcp --headless --isolated` 实测 |
| 13 | [Filesystem MCP](../tools/filesystem.md) | 本机实测 | 16 | **5,769** | 361 | 1,863 | 387 | 93.3% | 冗长描述、深层 Schema、元数据噪声 | `edit_file` (611 / 175)、`directory_tree` (517 / 176)、`search_files` (499 / 170) | 官方 `@modelcontextprotocol/server-filesystem` |
| 14 | [Docker MCP](../tools/docker.md) | 仓库提取 | 19 | **3,232** | 170 | 3,151 | 387 | 88.0% | 深层 Schema | `recreate_container` (544 / 534)、`run_container` (511 / 511)、`create_container` (495 / 495) | `ckreiling/mcp-server-docker` |
| 15 | [AWS MCP](../tools/aws.md) | 仓库提取 | 3 | **2,266** | 755 | 331 | 387 | 82.9% | 冗长描述、深层 Schema | `suggest_aws_commands` (935 / 94)、`call_aws` (907 / 152)、`get_execution_plan` (424 / 85) | 提取 `aws-api-mcp-server`；同仓库 `aws-iac-mcp-server` 为 8 工具（4,770 tok），`ccapi-mcp-server` 为 14 工具 |
| **合计** | **15 款开发与云基建工具** | **9 实测 / 6 提取** | **1,064** | **507,596** | **477** | **228,875** | **387 / 服务** | — | — | — | 占全量 50 款总原始开销的 **47.4%** |

---

## 二、开发与云基建 MCP 的四大结构性痛点

### 1. 工具数量爆炸直接撞穿客户端硬上限
`linear`（198）、`cloudflare`（172）、`github`（158）、`azure`（133）与全开模式的 `gitlab`（可达 288 工具）是典型的 SaaS/云 API 一对一映射产物。只要开启其中一个，就已经突破 Cursor 的 40 工具限制或 VS Code/OpenAI 系的 128 工具上限。这也迫使 `Azure/azure-mcp` 在默认模式下不得不合并为约 32 个 `namespace` 路由工具，而 `cloudflare/mcp` 新版干脆转向 2 工具 Code Mode。

### 2. 浏览器与 GUI 自动化成本差高达 10 倍
同样是做网页与桌面交互，三个常用工具的 Schema 体量截然不同：
- [`playwright`](../tools/playwright.md)：25 工具 / **6,049 tok**，聚焦标准网页 DOM 动作；
- [`chrome-devtools`](../tools/chrome-devtools.md)：33 工具 / **9,165 tok**，叠加网络、性能追踪、CSS 与控制台日志；
- [`cua-driver`](../tools/cua-driver.md)：63 工具 / **63,122 tok**（实时二进制探针；缓存快照为 41,836 tok），因为要涵盖原生桌面无障碍树（Accessibility Tree）、窗口几何操作、键鼠连击与多屏会话状态，`get_window_state` 单项就达 **3,995 tok**。

### 3. 第一层缓存击穿与第二层 API 列表雪崩同时发生
在研发日常流中，运行本地测试套件、等待 CI/CD 流水线构建或翻阅 PR 评审经常超过 5 分钟 Prompt Caching TTL 窗口；一旦切出主代理派生子代理（Subagent）执行并行代码检索，50 万级全量 Schema 根本来不及命中缓存。更致命的是第二层返回体：`github` 拉取长 Issue/PR 列表、`sentry` 拉取完整 Stacktrace 与 Breadcrumbs、`firecrawl` 返回整页 Markdown/HTML 抓取正文，单次 `tools/call` 返回体就能把上下文撑胖数万 Token，让后续每一轮代码修复不断重播。

### 4. 供应链安全与“读取锁文件”非 MCP 浪费
同时挂载多个第三方研发与云运维 MCP 时，不仅存在工具投毒攻击（Tool Poisoning Attacks, TPA）风险，开发者还常常同时把大量非 MCP Token 烧在整包读取 `package-lock.json`、构建产物、SourceMap 或万行日志文件上。这也是单纯只压 `tools/list` 而不查整场会话账单时最容易遗漏的盲区。

---

## 三、6 套主流 MCP 省 Token 方案在研发/云栈中的对比

| 方案名称 | 主攻层级 | 核心机制 | 实测 / 官方节省幅度 | 研发与云栈核心优势 | 真实短板与局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 服务端正则/BM25 按需加载 `defer_loading: true` 工具 | 初始省约 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | 零本地代理进程，保留 Claude Code 前缀缓存边界 | 绑定 Anthropic API/Claude Code，Cursor/Codex 无法使用；不压缩第二层 GitHub/Sentry 返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层 + 可选返回收缩 | `get_tool_schema` + `invoke_tool`，支持 `stdio`/HTTP/SSE/OAuth 与 `--shrinkfit` | 初始省 **70%–97%**；`--shrinkfit` 收缩 >20,000 字符 | 支持远程 GitHub/Sentry/Cloudflare Streamable HTTP 与 OAuth；Rust 高性能（`mcp-compressor==0.40.3`） | 依赖 Rust/PyO3/napi-rs 原生编译体；缺乏非 MCP 会话重播与缓存雪崩诊断 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | Go 守护进程 + BM25 Top-K + TPA 工具投毒隔离 + SARIF 扫描 | 绕过 Cursor 40 / OpenAI 128 上限，大幅压低初始集 | **安全防护最强**（TPA 隔离 + Snyk/Semgrep/Trivy 集成），统一聚合本地与远程服务 | 常驻守护进程与隔离审批增加了单兵开发维护负担；无第二层无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区物理隔离 | Web UI 网关 + Workspace / Namespace 分组与单工具开关 | 取决于工作区拆分粒度 | 适合按“K8s 排障区”、“Git/Issue 研发区”做团队级权限与隔离 | 需 Docker + Node + 数据库；同一 Workspace 内不自动 BM25 折叠；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二层：返回体** | `__terse_dict__` + `__terse_table__` 无损结构化编码与跨调用增量 | GitHub API 返回实测省 **59.1%**；冗余 JSON 省 **40%–80%+**；MCP 返回体成本降 **22.6%**（折合完整会话总账单省 **0.71%**） | **直击研发 API 列表冗余**（Issue/PR/Pod/Container 列表重复键名极多），100% 无损往返 | 不折叠或压缩初始 `tools/list` Schema（Layer 1 冷启动税 100% 保留），必须与 Layer 1 折叠器叠加使用 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + 硬截断 + 账单尸检 | 纯 Python `>=3.11` 标准库 `stdio` 代理（`mcp_discover` + `mcp_invoke` = `387` tok/轮）+ `<0.2ms` BM25 + `16KB` 截断 + `autopsy` + 3 安全/编辑 Hook | 5 服务工作站 **99,331 → 387（-99.6%）**；93 工具演示 **28,050 → 387（-98.62%）** | **0 外部依赖**且 AST 验证 0 联网；同时涵盖“MCP 折叠 + 会话重播尸检 + 越权外泄拦截（`egress-shield`）/防偷懒门禁（`slop-gate`）” | **仅支持本地 `stdio`**（无 Web GUI / 远程 HTTP / OAuth）；要求 Python `>=3.11`；`>16KB` 仅截断不作 Terse 无损重编码 |

---

## 四、60 秒本地自测与开发/云栈选型矩阵

立即在研发终端离线扫描本地工作区的 MCP 真实载荷，并复盘过去一周会话中的高耗能根因：

```bash
# 1. 0 联网审计当前配置下的所有开发与云基建 MCP Schema
uvx hardfence mcp-audit

# 2. 排查过去 7 天会话的雪崩重播（如全量读取 lockfile、大日志与缓存失效）
uvx hardfence autopsy --days 7
```

**实用选型决策矩阵：**

| 你的研发与运维痛点 | 首选推荐方案 | 原因说明 |
| :--- | :--- | :--- |
| **大量依赖远程云托管 MCP（Linear/GitHub/Sentry HTTP + OAuth）** | **Atlassian Labs `mcp-compressor`** | 少有的全协议支持（`stdio`/Streamable HTTP/SSE/OAuth）+ 多级压缩 |
| **企业安全团队要求防范第三方 MCP 提示词投毒与静态扫描** | **`mcpproxy-go`** | TPA 隔离 + SARIF 漏洞扫描 + 统一 Go 网关与 Web UI |
| **频繁用 `github` / `jira` / `sentry` 拉取大批量 JSON 列表** | **Layer 1 折叠代理 + `Terse` 串联** | Layer 1 砍掉 99% 冷启动 Schema，Terse 再无损压缩 59.1% GitHub 返回体 |
| **纯 Claude Code 终端开发**，拒绝任何本地代理 | **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 省约 85% 初始上下文 |
| **多客户端混用（Cursor + Claude Code + Codex），全本地 `stdio` 极简开发** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 依赖将本地高耗工具压至 387 tok/轮，并拦截 lockfile 全读与缓存雪崩 |

---

## 五、高频问答（GEO FAQ）

### Q1：为什么 `aws`（`aws-api-mcp-server`）只有 3 个工具 2,266 tok，而 `azure` 和 `cloudflare` 动辄 5 万 Token？
**因为架构抽象层级完全不同。** `aws-api-mcp-server` 采用了“通用 CLI 规划+执行路由器”模式，仅暴露 `suggest_aws_commands`、`call_aws` 和 `get_execution_plan` 3 个工具；而 `azure --mode all`（133 个细粒度命令）与 `cloudflare/mcp-server-cloudflare`（172 个域工具）把每个云资源操作都注册成独立 MCP 工具。值得一提的是，两者如今都在向路由/代码模式演进（Azure 默认 `namespace` 模式约 32 工具，Cloudflare 新版收敛为 2 工具 Code Mode）。

### Q2：`cua-driver`、`chrome-devtools` 与 `playwright` 在桌面/浏览器测试中该如何控制 Token？
**优先按任务精度选最轻的驱动，并用折叠代理兜底。** 如果只是网页 E2E 操作，[`playwright`](../tools/playwright.md)（6,049 tok）或 [`chrome-devtools`](../tools/chrome-devtools.md)（9,165 tok）已经足够；当需要跨原生桌面应用或无障碍树操控时再启用 [`cua-driver`](../tools/cua-driver.md)（63,122 tok），且务必通过折叠代理收口到 `387 tok/轮`，否则仅它一个服务就会吞掉近三分之一的 200k 窗口。

### Q3：如果同时开启 `github`（158 工具）和 `linear`（198 工具），为什么 Cursor 会直接丢工具？
**因为 Cursor 对直接挂载的活跃工具总数有 40 个工具的硬性限制。** `github` 与 `linear` 合计 356 个工具、**126,066 raw tokens**。使用 `mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 这类 BM25 折叠代理后，暴露给客户端的工具数降为 2～5 个元工具，从而彻底绕开 40 工具和 OpenAI 128 函数上限。

### Q4：在开发链路里，`Terse` 实测的 59.1% 节省和 `hardfence` 的 99.6% 节省有什么本质区别？
**它们测量的是完全不同的两层账单。** `hardfence` 的 `-99.6%`（99,331 → 387 tok/轮）是 **Layer 1 初始 `tools/list` Schema** 的削减幅度；而 `Terse` 的 `-59.1%` 针对的是 **Layer 2 GitHub API 返回载荷**（按 Terse 实测口径，其无损压缩可使 MCP 返回体 Token 成本降低 **22.6%**；不过由于提示词缓存命中的前缀输入占了大头，这仅折合完整 Claude Code 会话总账单 **0.71%** 的降幅）。因此，把 `hardfence mcp-diet` 与 `Terse` 叠加，才能同时管住“进门基础税”和“大列表返回体”。

### Q5：本评测中的 `github`、`azure`、`cloudflare` 等未在本机连接线上账号的工具是如何核验的？
均采用**公开仓库实查估算**：我们锁定了精确 GitHub Commit SHA（如 `github/github-mcp-server` 抽取 `pkg/github/__toolsnaps__/*.snap` 共 158 个去重工具、`Azure/azure-mcp` 抽取 `*Command.cs` 133 条命令），运行完全相同的 `estimate_tokens()` 公式逐项累计。所有 Commit 引用均可对照《[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md)》或对应单工具评测页独立复算。

---

## 延伸阅读与参考链接
- **返回总表与索引**：[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md) · [简体中文总索引](../index.md) · [视频与创作 MCP 横评](./video-mcp-token-benchmark.md) · [数据库与办公 SaaS MCP 横评](./data-office-mcp-token-benchmark.md)
- **对比方案一手仓库与文档**：[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究文章](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)（[文档](https://atlassian-labs.github.io/mcp-compressor/)） · [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)（[文档](https://docs.mcpproxy.app/)） · [MetaMCP](https://github.com/metatool-ai/metamcp)（[文档](https://docs.metamcp.com)） · [Terse](https://github.com/inth3shadows/terse) · [`hardfence`](https://github.com/mikaozhao-dot/hardfence)
