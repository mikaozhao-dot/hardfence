# Obsidian MCP Token 实测评测：2,714 Token、JsonLogic 文档冗余与防全库刷屏护栏

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [评测总索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

在本批评测的专用知识库 MCP 中，`mcp-obsidian` 是体积最克制的一款：**15 个工具**合计 **2,714 tokens/轮**，单工具平均仅 **181 tokens**。但拆解其内部构成仍能看到典型的 MCP 膨胀特征——接近**三分之一（30.7%）**的体积是纯文本说明，仅 `obsidian_complex_search` 一个工具的 JsonLogic 与 `glob` 教学文档就占到 **575 tokens**（精简后骤降至 **73**）。同时在真实笔记库里，全库文件列表与批量全文拉取引发的第二层返回体风险远大于首轮 Schema。

---

## 数据来源与核心实测指标

| 评估维度 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | `mcp_probe.probe_server`：`OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **注册工具数** | **15 个** | 基于 Obsidian Local REST API 的全量 `obsidian_*` 工具集 |
| **原始 Schema 体积（第一层）** | **2,714 tokens / 轮** | 单工具平均 **181 tokens**（本批专用知识库最低均值） |
| **仅做 Schema 精简压缩** | **1,789 tokens / 轮** | 删减长文本说明后直接下降 **-34.1%** |
| **折叠后开销（`mcp-diet`）** | **387 tokens / 轮** | 第一层降幅 **85.7%**（每轮节省 `2,327` tokens） |
| **主要膨胀标签** | `Verbose prose` | `2,714` 中有 `832` tokens（**30.7%**）位于 `description` 说明 |

---

## 第一层 Schema 诊断：为什么 `obsidian_complex_search` 精简后暴降 87.3%？

把 `mcp-obsidian` 和 OpenAPI 驱动的 [Notion MCP](../tools/notion.md)（`23,921` tokens，93.8% 都在 `inputSchema`）放在一起对照，差异非常直观：

- **没有元数据包袱，全靠文档撑大：** 15 个工具的 `inputSchema` 合计仅 `1,552` tokens（最大深度仅 4 层，仅有 5 组枚举共 18 个值），零 `outputSchema` 或 `_meta` 噪声；膨胀点集中在大段 `description`（`832` tokens，占比 **30.7%**）。
- **单工具教程式文档拉偏均值：** `obsidian_complex_search` 独吞 **575 tokens**（占全服务 21.2%），原因是在描述中内嵌了一段长达 ~301 tokens 的 JsonLogic `var`/`glob` 操作符语法教程。经过 `hardfence` 的 Schema 精简器剥离冗余示例后，该工具瞬间从 **575 → 73 tokens（-87.3%）**。

### `mcp-obsidian` 体积最高的 5 个工具

| 工具名称 | 原始 Token | 精简后 Token | 主要膨胀成因 |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | 顶层描述内嵌长篇 JsonLogic 与 `glob` 查询语法说明 |
| `obsidian_patch_content` | **352** | 228 | 标题/块/Frontmatter 定位目标枚举与插入操作标志 |
| `obsidian_search_by_tag` | **215** | 111 | 标签查询语法解释及可选返回限制提示 |
| `obsidian_put_content` | **200** | 118 | 文件覆盖语义与路径规范说明文本 |
| `obsidian_get_periodic_note` | **184** | 147 | 周期类型枚举与元数据返回开关 |

*（轻量读取工具如 `obsidian_list_files_in_vault` 仅 `59` tokens、`obsidian_get_file_contents` 仅 `89` tokens，本身结构相当紧凑。）*

---

## 第二层风险：运行时返回体膨胀（`tools/call`）

对 Obsidian 用户来说，真正会在几分钟内撑爆会话上下文的是**第二层返回体**：

1. **全库路径枚举失控（`obsidian_list_files_in_vault`）：** 成熟的个人或团队笔记库动辄包含 **2,000–10,000+ 篇 Markdown 笔记**、画板与附件。模型一旦顺手调用 `obsidian_list_files_in_vault`，整张全库文件路径清单就会永久写入对话历史，并在后续每一轮重复计费重播。
2. **批量全文拼接炸弹（`obsidian_batch_get_file_contents`）：** 一次批量读取 10–20 篇笔记，会把完整 Markdown 正文、YAML Frontmatter、引用块和长表格拼成一个 `30KB–100KB+` 的超大 JSON 返回体。

**第二层落地方案：**
- 用指定目录范围的 `obsidian_list_files_in_dir`（传入 `dirpath`）替代全库扫描 `obsidian_list_files_in_vault`。
- 批量读取正文前，先用 `obsidian_get_frontmatter` 或 `obsidian_simple_search` 摘要筛出目标文件。
- 保持 `mcp-diet` 的 **16KB** 截断护栏处于激活状态，防止单次全库清单直接挤爆 200k 窗口。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 `Tool Search`** | `defer_loading` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 无法跨 Cursor / Codex / Antigravity，不限长返回体 |
| **Atlassian `mcp-compressor`** | Rust 核心元工具代理 + 分级压缩 | 第一层：Schema | 省 **70%–97%** Schema | Rust / Python / TS 编译依赖 | 通用（支持 `stdio` / HTTP / OAuth） | 仅代理压缩（带 `--shrinkfit`），无离线会话尸检 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 隔离 | 第一层：Schema + 安全 | 按需检索显著削减首轮集 | 编译态 Go 守护进程 + Web UI | 通用 | 独立后台守护进程对轻量笔记库偏重 |
| **MetaMCP** | 可视化网关 + 工作区物理隔离 | 工作区级隔离 | 取决于人工拆分粒度 | Docker / Node.js + 后端数据库 | 通用（集中分发） | 工作区内不做逐轮 BM25 自动折叠 |
| **Terse** | 无损紧凑结构编码（`__terse_dict__`） | **第二层：返回体** | 结构化 JSON 压小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可叠加） | **不压缩初始 Schema**，对纯 Markdown 正文收益有限 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者)* | 本地 `<0.2ms` BM25 折叠 + 截断 + 尸检 | 第一层 + 16KB 截断 + 审计 | Obsidian 降 **85.7%**（`2,714 → 387`） | Python 3.11+ 标准库（0 外部依赖） | 通用标准 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP），非 Terse 无损编解码 |

### 针对 `mcp-obsidian` 的选型取舍

- **仅使用 Claude Code：** 直接开启 `defer_loading` 最轻量；但缺少 `16KB` 截断保护，仍需在提示词或习惯上约束全库列举。
- **跨端使用且担心大笔记返回：** Atlassian `mcp-compressor` 配合 `--shrinkfit`（超出 20,000 字符可恢复截断）与 Obsidian 非常契合，也适合同时挂载 HTTP/OAuth 服务的团队。
- **接入了大量未知社区 MCP：** `mcpproxy-go` 可在统一代理里附带工具投毒（TPA）隔离。
- **想按场景彻底开关知识库：** MetaMCP 方便建一个“写作与知识库”工作区，不用写代码时完全卸掉。
- **高频调用检索接口返回的 JSON 列表：** 可将 **Terse** 叠在折叠代理内层压缩检索结构数组，但纯长篇 Markdown 文本仍需靠截断或分页控制。
- **多客户端零依赖极简栈：** `hardfence` 的 `mcp-diet` 能把 Obsidian 与其他重型服务合并折叠到 **387 tokens/轮（-85.7%）**，并自带 **16KB** 硬截断防线。**如实说明短板：** `mcp-diet` 目前仅支持本地 `stdio`（无 Web UI、不支持远程 HTTP/OAuth），要求 **Python 3.11+**，且超出 **16KB** 时走硬截断加分页提示而非无损编码。

---

## 60 秒本地自测与落地清单

先离线探测本机配置中 Obsidian 及同挂载服务的真实 Schema 体积（0 联网）：

```bash
uvx hardfence mcp-audit
```

再回溯近 7 天会话日志，排查高耗能究竟来自首轮前缀还是 `obsidian_batch_get_file_contents` 批量读取：

```bash
uvx hardfence autopsy --days 7
```

- **单独只挂 Obsidian（`2,714` tok/轮）：** 首轮压力可控，重点放在第二层（用 `obsidian_list_files_in_dir` + `obsidian_get_frontmatter` 代替全库扫描与批量拉全文）。
- **与编程、浏览器或视频服务混挂：** 统一纳入 `mcp-diet`（`387` tok/轮）或 `defer_loading`，让空闲工具零边际占用并获得 `16KB` 截断保护。

---

## 常见问题解答（FAQ）

### 1. Obsidian MCP 只有 2,714 tokens，有必要折叠吗？
如果完全孤立使用，2,714 tokens 远低于 [Notion MCP](../tools/notion.md)（`23,921` tokens）或 [Google Drive MCP](../tools/google-drive.md)（`42,764` tokens）。但知识库通常常驻在多服务工作流中，并入共享的 **387-token** `mcp-diet` 微内核后，不仅免去全部边际首轮税，还能顺带拿到防止全库路径刷屏的 **16KB** 截断护栏。

### 2. 为什么 `obsidian_complex_search` 精简后从 575 暴降到 73 tokens？
因为它的体积几乎全来自 `description` 里长达 ~301 tokens 的 JsonLogic 与 `glob` 语法教程。剥离冗长示例后，仅保留核心参数签名只需 73 tokens。

### 3. 哪几个 Obsidian 工具最容易在会话中段引发上下文爆炸？
千篇以上大型库里的 `obsidian_list_files_in_vault`，以及一次拉取多篇长笔记全文的 `obsidian_batch_get_file_contents`。务必先用子目录检索和 Frontmatter 预览做筛选。

### 4. `mcp-obsidian` 和 `gbrain` 在 Schema 形态上有什么核心差异？
`mcp-obsidian`（15 工具 `2,714` tokens）偏“自然语言说明略长但参数简单”；而 [GBrain MCP](../tools/gbrain.md)（9 工具 `3,471` tokens）恰好相反，说明极短却在 `parameters` 中携带了深层结构化记忆参数树（占比 85.4%）。

---

## 相关评测与索引导航

- **旗舰总表：** [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评：** [数据库、知识库与办公协作 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- **同类别工具评测：** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **评测总目录：** [评测总索引](../index.md)
