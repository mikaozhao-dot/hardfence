# Confluence MCP Token 实测评测：13,784 Token、FastMCP 元数据噪声与 `mcp-compressor` 对比

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [评测总索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

以 Confluence 凭证启动 `sooperset/mcp-atlassian` 后，系统会注册 **35 个 `confluence_*` 工具**，首轮冷启动 Schema 消耗 **13,784 tokens/轮**；如果在同一实例中同时开启 Jira，规模会直接飙升至 **98 个工具（36,274 tokens/轮）**。更值得警惕的是，FastMCP 框架往这 35 个工具里注入了 **2,737 tokens（占比 19.9%）** 的纯包装元数据噪声（`outputSchema`、`_meta`、`annotations`、`title`），甚至在参数开始前就白白烧掉近两成预算。

---

## 数据来源与核心实测指标

| 评估维度 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | `mcp_probe.probe_server`：`CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **注册工具数** | **35 个** | 仅启用 Confluence 模式（与 Jira 合并挂载达 98 个工具 / `36,274` tokens） |
| **原始 Schema 体积（第一层）** | **13,784 tokens / 轮** | 单工具平均 **394 tokens** |
| **仅做 Schema 精简压缩** | **6,345 tokens / 轮** | 剥离 FastMCP 元数据与长描述后立减 **-54.0%** |
| **折叠后开销（`mcp-diet`）** | **387 tokens / 轮** | 第一层降幅 **97.2%**（每轮节省 `13,397` tokens） |
| **主要膨胀标签** | `Verbose prose`, `Tool sprawl` | 叠加 **19.9%**（`2,737` tok）的 FastMCP 协议元数据噪声 |

---

## 第一层 Schema 诊断：19.9% FastMCP 包装噪声与 35 工具蔓延

与几乎纯靠参数树占体积的 [Notion MCP](../tools/notion.md)（93.8% 在 `inputSchema`）不同，Confluence 在只做结构精简时就能砍掉 **54.0%（13,784 → 6,345 tokens）**，根源在于两块非参数膨胀：

1. **高达 `2,737` tokens（19.9%）的 FastMCP 框架元数据：** 全库 35 个工具统一附带了四组非入参字段——`outputSchema` 仅为了声明“返回结果是包装字符串”就占掉 **`1,152` tokens**；`_meta.fastmcp.tags` 标签数组占 **`855` tokens**；`annotations` 占 **`556` tokens**；重复的 `title` 字段占 **`174` tokens**。
2. **`2,109` tokens 冗余说明 + 35 工具全量平铺：** 顶层 `description` 占 `2,109` tokens，`inputSchema` 占 `7,679` tokens（最大深度仅 4 层，仅 1 组 5 值枚举）。附件上传/下载、页面权限、行内评论、模板与历史对比全部常驻第一轮上下文；若与 Jira 同开（`63 + 35 = 98` 工具、`36,274` tokens），还会直接击穿 Cursor 的 40 工具上限。

### `sooperset/mcp-atlassian`（Confluence 模式）体积最高的 5 个工具

| 工具名称 | 原始 Token | 精简后 Token | 主要膨胀成因 |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | 内容格式指导、父页面/空间规则说明及 FastMCP 元数据壳 |
| `confluence_update_page` | **818** | 474 | 版本号递增警示、小改标志说明与存储格式约束 |
| `confluence_upload_attachment` | **785** | 277 | 文件上传路径说明与高占比 `outputSchema`/`_meta` 噪声（精简降 **-64.7%**） |
| `confluence_get_attachments` | **699** | 244 | 分页过滤文档加上 FastMCP 包装字段开销 |
| `confluence_search` | **644** | 165 | 描述中内嵌长段 CQL 检索示例（精简后降 **-74.4%**） |

---

## 第二层风险：运行时返回体膨胀（`tools/call`）

企业级 Confluence 空间极易在会话中段制造剧烈的返回体雪崩：

1. **XHTML Storage Format 与宏块膨胀（`confluence_get_page`）：** Confluence 页面底层以繁琐的 XHTML 存储格式保存版式、Jira 列表宏、状态徽章、宽表格和行内批注。一篇中等长度的技术架构 RFC 文档往往达到 `25KB–60KB`。
2. **整棵空间页面树与历史版本差异（`confluence_get_space_page_tree`、`confluence_get_page_history`、`confluence_get_page_diff`）：** 一次拉取整片空间目录或跨版本 HTML 差异，会把上百条页面 ID、祖先链路和原始标签直接塞进对话历史。

**第二层落地方案：**
- 在搜索或浏览目录定位目标页面 ID 时，显式设置 `include_content=false`。
- 严格分页调用 `confluence_get_attachments` 与 `confluence_get_comments`，用增量 `confluence_get_page_children` 替代整空间树拉取。
- 保持 `mcp-diet` 的 **16KB** 截断护栏（或 `mcp-compressor` 的 `--shrinkfit` 超 2 万字符截断）开启，防止宏模板密集的页面一次性冲垮历史上下文。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 `Tool Search`** | `defer_loading` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 不跨 Cursor / Codex / Antigravity，不限大页面返回体 |
| **Atlassian `mcp-compressor`** | Rust 核心元工具代理 + 分级压缩 | 第一层：Schema | 省 **70%–97%** Schema | Rust / Python / TS 编译依赖 | 通用（支持 `stdio` / HTTP / OAuth） | 仅代理层压缩（带 `--shrinkfit`），无离线会话尸检 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 隔离 | 第一层：Schema + 安全 | 按需检索显著削减首轮集 | 编译态 Go 守护进程 + Web UI | 通用 | 独立后台守护进程偏重，不压返回体 |
| **MetaMCP** | 可视化网关 + 工作区物理隔离 | 工作区级隔离 | 取决于人工拆分粒度 | Docker / Node.js + 后端数据库 | 通用（集中分发） | 工作区内不做逐轮 BM25 自动折叠 |
| **Terse** | 无损紧凑结构编码（`__terse_dict__`） | **第二层：返回体** | 结构化 JSON 压小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可叠加） | **不压缩初始 Schema**，对单段长 XHTML 正文收益不如表格 JSON |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者)* | 本地 `<0.2ms` BM25 折叠 + 截断 + 尸检 | 第一层 + 16KB 截断 + 审计 | Confluence 降 **97.2%**（`13,784 → 387`） | Python 3.11+ 标准库（0 外部依赖） | 通用标准 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP），非 Terse 无损编解码 |

### Confluence 场景下 `mcp-compressor` 与 `hardfence mcp-diet` 怎么选？

Atlassian Labs 官方打造 `mcp-compressor` 的初衷正是应对 Jira/Confluence 这类重型企业接口集，两者的边界非常清晰：

- **优先选 Atlassian `mcp-compressor`：** 如果你需要通过远程 **Streamable HTTP、SSE 或 OAuth** 连接 Atlassian Cloud / Rovo 官方远端 MCP，或者需要多级压缩与 `--shrinkfit`（>20,000 字符可恢复截断），它是最对口的官方级工程组件。
- **优先选 `hardfence`（`mcp-diet` + `token-autopsy`）：** 如果你在本地通过 `stdio` 运行 `uvx mcp-atlassian`，希望 **0 外部编译依赖**（纯 Python 3.11+ 标准库）、以 **97.2%** 降幅（`13,784 → 387` tokens/轮）与其他本地 MCP 共用同一微内核，并借助 `token-autopsy` 复盘历史缓存雪崩。**如实说明短板：** 目前 `mcp-diet` 仅支持本地 `stdio`（无 Web UI，不支持远程 HTTP/OAuth 代理），依赖 **Python 3.11+**，且超出 **16KB** 走硬截断提示而非 Terse 式的无损结构化编码。
- **其余 4 款适用场景：** 纯 Claude 用户直接用 **Anthropic Tool Search（`defer_loading`）**；混用大量野生社区 MCP 重视投毒防护选 **`mcpproxy-go`**；需要网页后台把百科工作区与研发工作区隔开选 **MetaMCP**；频繁查询大批量结构化 CQL 列表可内层叠加 **Terse**（注意它单独使用不消减 `13,784` 首轮税）。

---

## 60 秒本地自测与落地清单

离线扫描本地 `mcp-atlassian` 实际暴露的工具数与 Token 体积（0 联网）：

```bash
uvx hardfence mcp-audit
```

审计近 7 天会话账单，看清消耗主要来自首轮 Schema 还是 `confluence_get_page` 的 XHTML 宏返回体：

```bash
uvx hardfence autopsy --days 7
```

1. **第一层降本：** 用 `mcp-diet`（`387` tok/轮）、`mcp-compressor`（适合 HTTP/OAuth）或 `defer_loading` 折叠全部 35 个（或含 Jira 98 个）工具。
2. **第二层防爆：** 检索阶段设置 `include_content=false`，读取重宏页面时保持 `16KB` 截断或 `--shrinkfit` 开启。

---

## 常见问题解答（FAQ）

### 1. 为什么仅仅精简 Schema 就能把 Confluence MCP 砍掉 54.0%（13,784 → 6,345）？
因为 `sooperset/mcp-atlassian` 基于 FastMCP 生成，在 35 个工具里统一塞进了 `outputSchema`（`1,152` tokens）、`_meta.fastmcp.tags`（`855` tokens）、`annotations`（`556` tokens）和 `title`（`174` tokens）共 **2,737 tokens（19.9%）** 的纯包装元数据，加上 `2,109` tokens 的长篇说明。而进一步走 `mcp-diet` 按需折叠可直接砍掉 **97.2%** 至 **387 tokens/轮**。

### 2. 如果在 `mcp-atlassian` 里同时开启 Confluence 和 Jira 会怎样？
工具数会从 35 个（`13,784` tokens）暴增至 **98 个（36,274 tokens/轮）**，直接超出 Cursor 40 工具上限近 2.5 倍，必须依靠 `mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 做网关聚合折叠。

### 3. 连接 Confluence 选 Atlassian `mcp-compressor` 还是 `hardfence mcp-diet`？
连远程 Atlassian Cloud HTTP/OAuth 服务或需要 `--shrinkfit` 恢复截断时选 **`mcp-compressor`**；本地跑 `uvx mcp-atlassian` `stdio` 服务、追求 0 依赖（Python 3.11+）并与本机多 MCP 统一折叠和审计账单时选 **`hardfence mcp-diet`**。

### 4. 折叠 Schema 后，为什么单次调用 `confluence_get_page` 还是消耗大量上下文？
Confluence 返回体默认携带完整的 XHTML Storage Format 标签、嵌套表格与 Jira 宏展开结果。务必先通过 `include_content=false` 过滤定位，再开启 `16KB` 截断上限防止单页冲垮会话。

---

## 相关评测与索引导航

- **旗舰总表：** [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评：** [数据库、知识库与办公协作 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- **同类别工具评测：** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **评测总目录：** [评测总索引](../index.md)
