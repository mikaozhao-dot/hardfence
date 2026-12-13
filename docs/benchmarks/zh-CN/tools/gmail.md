# Gmail MCP（`taylorwilsdon/google_workspace_mcp`）Token 消耗评测：14,167 tok/轮拆账与 Pydantic `anyOf` 膨胀分析

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 专题横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

将 `taylorwilsdon/google_workspace_mcp` 的 Gmail 模块（`gmail/*.py`）挂载到 Claude Code、Cursor、Codex CLI 或 Antigravity 后，AI 代理可以检索收件箱、批量拉取邮件线程、创建草稿、发信并管理标签与过滤器。

即使只开启它里面的 **14 个 Gmail 工具**（不叠加同仓库的日历、Docs 或云盘），仅 Gmail 一项每轮就会固定消耗 **14,167 tok/轮**，单工具平均高达 **1,012 tok**。更令人意外的是，全库 **52.9% 的 Token** 居然集中压在仅仅两个发信/草稿工具的超长 docstring 与 Pydantic 可空类型包装上。

---

## 数据来源与核心指标边界

| 评估维度 | 数值 / 结论 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源** | **公开仓库实查估算** | 基于公开仓库 FastMCP Python 源码直接提取工具定义 |
| **评测目标仓库** | `taylorwilsdon/google_workspace_mcp` | Commit `519111dd6ab9e25c210827065185b0485f84ca4d`（`gmail/*.py`） |
| **注册工具数量** | **14 个** | 覆盖检索、单封/批量读取、线程拉取、附件、草稿、发信、标签与过滤规则 |
| **原始 Schema 开销（第 1 轮）** | **14,167 tok/轮** | 按 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 确定性估算 |
| **单工具平均体积** | **1,012 tok/工具** | 在本批 5 款沟通与 CRM 工具中单工具均值最高 |
| **深度精简后 Schema 体积** | **3,890 tok/轮** | 清理长文档字符串与可空 `anyOf` 冗余后暴降 **72.5%** |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮** | 降幅 **97.3%**（收敛为 `mcp_discover` + `mcp_invoke` 双微内核） |
| **膨胀诊断标签** | `Verbose prose`、`Deep schemas` | 顶层 `description` 占 `8,401` tok（**59.3%**），含 `50` 组 `anyOf`（其中 `44` 组为可空包装） |

---

## 第一层账单拆解：双工具 7,500 Token 长文档与 44 组可空 `anyOf` 冗余

逐行核验 `gmail/*.py` 导出的 Schema 后，Gmail MCP 的体积主要由两大典型 Python FastMCP 膨胀模式叠加而成：

1. **两个写信工具吞掉半壁江山（顶层描述占比 59.3%）**：全库 14 个工具的顶层 `description` 合计高达 **8,401 tok（占全量 59.3%）**，`inputSchema` 占 **5,247 tok**（112 个属性、13 组枚举共 37 个值）。其中仅 `draft_gmail_message`（**3,899 tok**，含 **7,667 字符**超长说明）与 `send_gmail_message`（**3,601 tok**，含 **7,442 字符**超长说明）两项，就合计吃掉 **7,500 tok（占整个 Gmail MCP 的 52.9%）**——作者把大量 HTML 正文排版规范、签名规则、回复线程头示例全写进了 docstring。
2. **Pydantic `T | None` 生成大量可空 `anyOf` 块**：14 个工具共触发 **50 组 `anyOf` 联合定义**，其中 **44 组** 是 Python 可选类型（`Optional[...]`）编译生成的空类型包装（`anyOf` 内嵌 `null` 分支）。`draft_gmail_message` 独占 **17 组**，`send_gmail_message` 占 **13 组**，把参数嵌套直接拉到 **5–7 层深度**。

### `taylorwilsdon/google_workspace_mcp`（`gmail/`）最重 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3,899** | 1,004 | 7,667 字符操作指南级 docstring + 17 组 Pydantic 可空 `anyOf` |
| 2 | `send_gmail_message` | **3,601** | 796 | 7,442 字符操作指南级 docstring + 13 组 Pydantic 可空 `anyOf` |
| 3 | `get_gmail_message_content` | **1,395** | 347 | HTML 与纯文本解析规则长说明及格式参数定义 |
| 4 | `get_gmail_thread_content` | **721** | 211 | 整串邮件线程格式化选项与说明文本 |
| 5 | `manage_gmail_label` | **668** | 259 | 标签操作枚举（创建/更新/删除）、可见性枚举与长描述 |

因为 Gmail MCP 的核心病灶是文本与可空包装噪声，Schema 精简可直接把它从 `14,167` 砍到 `3,890` tok（`-72.5%`）；再配合 `hardfence mcp-diet` 按需折叠，每轮固定前缀降至 **387 tok/轮（`-97.3%`）**。

---

## 第二层隐患：HTML 嵌套回复链与无限制批量拉取

在真实收发邮件场景中，**第二层（`tools/call` 返回体）** 引发的上下文爆炸往往比 1.4 万 Schema 更致命：

1. **批量与线程接口回吐巨型 HTML 回复链（`get_gmail_messages_content_batch`、`get_gmail_threads_content_batch`、`get_gmail_thread_content`）**：当使用 `body_format="html"` 或 `"raw"` 拉取长邮件往来或营销邮件时，返回体夹带完整 MIME 头、大段内嵌 CSS 样式以及层层嵌套的历史引用回复，几条线程就能填满数万 Token 并反复在后续对话重播。
2. **附件与列表工具缺少硬性页大小/格式护栏（`get_gmail_attachment_content`、`list_gmail_labels`、`list_gmail_filters`）**：实查 Schema 显示这 3 个工具均未暴露 `page_size` 或 `format` 上限参数，其中 `get_gmail_attachment_content` 直接把解码后或 Base64 附件内容吐回模型上下文。

### Gmail MCP 实操控流建议

- **先看元数据与纯文本**：调用 `get_gmail_message_content` 时优先传 `format="metadata"` 或 `body_format="text"`，尽量避免直接抓 `"html"` 或 `"raw"`。
- **慎用 `*_batch` 批量接口**：先用 `search_gmail_messages` 配合小分页筛选目标 `message_id`，再单封按需精读。
- **拦截大附件倾泻**：对 `get_gmail_attachment_content` 与长线程启用 `16KB` 返回体硬截断护栏。

---

## 6 款主流 MCP 省 Token 方案全景对比

在标准多服务工作站基准下（5 项常驻共 **193 个工具 = 99,331 tok/轮**，折叠后降至 **387 tok/轮**，降幅 **99.6%**），或者将 Gmail 与 Slack、CRM 联动部署时，6 款真实方案分工如下：

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外本地代理** | 仅限 Anthropic API 与 Claude Code | 绑定 Claude 生态，无法用于 Cursor / Codex / Antigravity |
| **Atlassian Labs `mcp-compressor`** | Rust 核心压缩代理 + 可选 `--shrinkfit` | 第一层 + 可选超长回收 | 省 **70%–97%** Schema | Rust 核心 / Python / TS 包 | 通用（支持 `stdio` / HTTP / OAuth） | 含编译态依赖，无离线会话账单与缓存击穿尸检 |
| **`mcpproxy-go`** | Go 守护进程 + BM25 + TPA 防投毒 | 第一层：Schema + 安全 | 按需暴露，大幅削减初始集 | Go 编译二进制守护进程 + Web UI | 通用 | 常驻进程偏重，不压缩邮件线程 JSON |
| **MetaMCP** | Docker / Node.js 网关 + Workspace 隔离 | 工作区级物理隔离 | 取决于人工拆分粒度 | Docker + Node.js + 数据库 + Web GUI | 通用（集中分发） | 工作区内部不做自动 BM25 折叠 |
| **Terse** | `__terse_dict__` / `__terse_table__` 无损压缩 | **第二层：返回体** | 大 JSON 省 **40%–80%+**（GitHub 实测 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 客户端） | **不压缩初始 Schema**，单独使用仍背负 14,167 tok 税 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折叠 + `16KB` 截断 + 尸检 | 第一层为主 + 超长保护 + 审计 | Gmail 14,167 → **387** tok/轮（**-97.3%**） | 纯 Python 3.11+ 标准库（0 外部依赖） | 通用（标准 `stdio` 客户端） | 仅支持 `stdio`（无 Web UI / 远程 HTTP），`>16KB` 走硬截断而非无损重编码 |

### 各方案适用边界与 `hardfence` 诚实短板

1. **Anthropic Tool Search（`defer_loading`）**：在纯 Claude Code 环境中把 `draft_gmail_message` 和 `send_gmail_message` 设为延迟加载，可零代理立省约 85%；但不支持跨客户端，且不管 HTML 邮件正文膨胀。
2. **Atlassian Labs `mcp-compressor`**：支持 `stdio`、Streamable HTTP 与 OAuth，并可通过 `--shrinkfit`（>20k 字符）在拉取巨型邮件线程时做可恢复截断；代价是引入编译态依赖且没有会话账单溯源。
3. **`mcpproxy-go`**：邮件代理如果与第三方未知社区 MCP 共用，其 **Tool Poisoning Attack（TPA）隔离与 SARIF 扫描** 能拦截描述注入风险；但对单人办公流来说 Go 守护进程较重，且不压缩第二层结构化列表。
4. **MetaMCP**：适合通过 Web GUI 把「邮件与客户沟通工作区」和「研发调试工作区」隔离；但切入邮件工作区后 14,167 tok 仍全量载入，不做内部逐轮折叠。
5. **Terse**：在 `list_gmail_labels`、批量搜索结果和结构化邮件元信息列表中能无损压缩重复字段；但必须与第一层折叠代理串联使用，否则冷启动依然要缴 1.4 万 Token。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依赖纯 Python 3.11+ 标准库运行，将 Gmail 14 个工具从 **14,167 → 387 tok/轮（-97.3%）**，对失控 HTML 线程和 `get_gmail_attachment_content` 实施 `16KB`（`16,384` B）硬拦截，并通过 `token-autopsy` 追踪缓存失效。**诚实短板**：目前**仅支持本地 `stdio`**（无 Web UI 面板，也不支持远程 Streamable HTTP 或 OAuth 代理）、硬性需要 **Python 3.11+**，且超过 `16KB` 时采取截断加分页提示而非 Terse 式无损序列化。

---

## 60 秒本地自测与 Gmail 优化步骤

```bash
# 第 1 步：离线扫描本机 stdio MCP 列表的实际 Schema 占用（0 联网）
uvx hardfence mcp-audit

# 第 2 步：分析近 7 天会话账单，区分 Schema 缓存击穿与邮件返回体膨胀
uvx hardfence autopsy --days 7
```

- **先把 7,500 tok 的发信文档税请出第 1 轮**：用 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**）折叠 Gmail MCP，让 `draft_gmail_message` 与 `send_gmail_message` 仅在真要写信时按需拉取。
- **管住第二层正文体积**：默认 `body_format="text"`、避开对长营销/报警线程调 `*_batch`，并保留 `16KB` 截断上限。

---

## 常见问题 FAQ

### Q1：为什么 Gmail MCP 仅有两个工具就占了全库 52.9% 的 Token？
因为 `draft_gmail_message`（`3,899` tok）和 `send_gmail_message`（`3,601` tok）把长达 7,400–7,600 多字符的发信规范、HTML 签名指南和示例直接写进了 docstring，同时合计带入 30 组 Pydantic `anyOf` 可空联合定义，两项相加即达 `7,500` tok。

### Q2：为什么深度精简就能让 Gmail MCP 体积骤降 72.5%？
因为 `taylorwilsdon/google_workspace_mcp` 的 Gmail 模块中 **59.3%（8,401 tok）** 都是顶层说明文字，且 50 组 `anyOf` 里有 44 组只是 `T | None` 可空冗余。精简后降至 `3,890` tok，再经 `mcp-diet` 折叠则锁定为 `387` tok/轮（`-97.3%`）。

### Q3：14,167 Token 是否已经包含同仓库的 Google Docs、Sheets 和 Calendar？
不包含。`14,167` tok 仅统计了 `gmail/*.py` 的 **14 个 Gmail 工具**。如果把同套件的云盘、文档或日历工具一并开启，初始 Schema 膨胀还会成倍放大，更需要启用按需折叠。

### Q4：如何防止 `get_gmail_thread_content` 一次把几万字的历史引用邮件塞进对话？
阅读邮件时优先传入 `body_format="text"` 或先以 `format="metadata"` 探测头信息；同时挂在 `mcp-diet` 的 `16KB` 截断护栏（或 Atlassian `--shrinkfit`）之后，杜绝单次读取污染后续全部轮次。

---

## 相关评测与延伸阅读

- [MCP Token 评测总索引](../index.md)
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS MCP 专题横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类协作与办公工具评测：[Slack MCP](./slack.md) | [飞书 / Lark MCP](./feishu-lark.md) | [Google Drive MCP](./google-drive.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md)
