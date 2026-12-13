# Notion MCP Token 实测评测：23,921 Token、OpenAPI `inputSchema` 密度与精简失效原因

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [评测总索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

把官方 `@notionhq/notion-mcp-server` 接入 Claude Code、Cursor、Codex CLI 或 Antigravity 时，表面看它只注册了 **24 个工具**；但经过本机 `stdio` 探针实测，仅第一轮冷启动 Schema 就高达 **23,921 tokens/轮**，单工具均重 **997 tokens**。更关键的是，它 **93.8%** 的体积都锁在由 OpenAPI 自动生成的 `inputSchema` 参数树里，单纯精简注释仅能砍掉 **-7.9%**，必须依赖按需折叠（**-98.4%**）才能真正压平前缀成本。

---

## 数据来源与核心实测指标

| 评估维度 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | `mcp_probe.probe_server`：`NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **注册工具数** | **24 个** | 基于 Notion OpenAPI 自动生成的 `API-*` 接口群 |
| **原始 Schema 体积（第一层）** | **23,921 tokens / 轮** | 单工具平均 **997 tokens**（本批实测知识库中单工具密度最高） |
| **仅做 Schema 精简压缩** | **22,030 tokens / 轮** | 仅削减 **-7.9%**（仅省下 `1,891` tokens） |
| **折叠后开销（`mcp-diet`）** | **387 tokens / 轮** | 第一层降幅 **98.4%**（每轮立省 `23,534` tokens） |
| **主要膨胀标签** | `Deep schemas` | `23,921` 中有 `22,445` tokens 来自 `inputSchema` |

---

## 第一层 Schema 诊断：为什么“删注释精简”几乎对 Notion 无效？

与 [Obsidian MCP](../tools/obsidian.md) 这类“长篇文档说明占三成”的服务完全不同，`@notionhq/notion-mcp-server` 全库 24 个工具的顶层 `description` 合计只有 **521 tokens**，`annotations` 元数据也仅 **375 tokens**；真正吞噬预算的是 **22,445 tokens（占比 93.8%）** 的 `inputSchema`：

- **深层嵌套联合类型与百组枚举：** `inputSchema` 最大嵌套深度达到 **10 层**，内含 **100 组枚举（129 个枚举值）**，完整映射了 Notion 页面属性映射、富文本样式、颜色枚举、数据库复合过滤语法树以及 Markdown 补丁联合结构。
- **单纯精简撞上硬天花板：** 剥离冗余注释和空白后，全量定义也只能从 `23,921` 降到 **`22,030` tokens（-7.9%）**——仍然会固定吃掉 200k 上下文窗口的 11% 以上；而通过 `mcp_discover` + `mcp_invoke` 按需折叠后，首轮开销直接收敛至 **387 tokens/轮（-98.4%）**。

### `@notionhq/notion-mcp-server` 体积最高的 5 个工具

| 工具名称 | 原始 Token | 精简后 Token | 精简后依然庞大的结构原因 |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1,794** | 1,330 | 5 层嵌套联合结构与 20 个属性字段，描述 Markdown 局部替换与页面更新 |
| `API-post-search` | **1,459** | 1,047 | 工作区检索过滤器、排序对象联合定义与分页游标 |
| `API-patch-page` | **1,215** | 1,075 | 深层页面属性字典、图标/封面联合类型与归档开关 |
| `API-post-page` | **1,114** | 994 | 父节点联合类型、页面属性与初始子块数组结构 |
| `API-query-data-source` | **1,051** | 1,029 | 数据库复合过滤语法树与多字段排序定义 |

尤其留意 `API-query-data-source`：精简前后仅差 **22 tokens**（`1,051 → 1,029`），证明其体积几乎 100% 为硬性 JSON Schema 结构。

---

## 第二层风险：运行时返回体膨胀（`tools/call`）

Notion REST 返回体在多轮会话中极易引发“滚雪球”重播成本：

1. **Block 树 JSON 极度冗余（`API-get-block-children`、`API-retrieve-a-block`）：** 哪怕只是一段普通正文、标题或列表项，返回体也会包裹完整的 `rich_text[]` 数组、`annotations` 样式对象、`parent` 指针及创建人/编辑人 UUID。一篇 1,500 词的设计文档很容易膨胀为 `20KB–45KB` 的原始 JSON。
2. **数据库全字段行吐出（`API-query-data-source`）：** 若不限制返回列，一次拉取 100 行数据库记录会为每一行重复输出所有属性字典、关联 ID 数组、选项标签和人员对象。

**第二层落地方案：**
- 只读正文内容时，优先调用 `API-retrieve-page-markdown` 而非 `API-get-block-children`，避免拉回大量 Block UUID 与样式壳子。
- 查询数据库时务必显式传入 `page_size` 与 `filter_properties` 做列裁剪。
- 保持 `mcp-diet` 的 **16KB** 硬截断护栏开启；若需高频无损处理结构化数据库列表，可在折叠层内侧叠加 **Terse**。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 `Tool Search`** | `defer_loading` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 不跨 Cursor / Codex / Antigravity，不压返回体 |
| **Atlassian `mcp-compressor`** | Rust 核心元工具代理 + 分级压缩 | 第一层：Schema | 省 **70%–97%** Schema | Rust / Python / TS 编译依赖 | 通用（支持 `stdio` / HTTP / OAuth） | 仅做单点代理压缩，缺离线会话尸检能力 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 隔离 | 第一层：Schema + 安全 | 按需检索显著削减首轮集 | 编译态 Go 守护进程 + Web UI | 通用 | 独立后台守护进程偏重，不压返回体 |
| **MetaMCP** | 可视化网关 + 工作区物理隔离 | 工作区级隔离 | 取决于人工拆分粒度 | Docker / Node.js + 后端数据库 | 通用（集中分发） | 不在活跃工作区内部做逐轮 BM25 折叠 |
| **Terse** | 无损紧凑结构编码（`__terse_table__`） | **第二层：返回体** | 冗余 JSON 压小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可叠加） | **不压缩初始 Schema**，单独用留存全额 `23,921` 税 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者)* | 本地 `<0.2ms` BM25 折叠 + 截断 + 尸检 | 第一层 + 16KB 截断 + 审计 | Notion 降 **98.4%**（`23,921 → 387`） | Python 3.11+ 标准库（0 外部依赖） | 通用标准 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP），非 Terse 无损编解码 |

### Notion MCP 场景的选型取舍

- **仅使用 Claude Code 或 Anthropic API：** 开启官方 `defer_loading` 即可免代理砍掉大部分首轮 Schema 税，但不覆盖其他本地客户端。
- **需要同时桥接云端 HTTP/OAuth 服务：** Atlassian `mcp-compressor` 兼容性强，但部署 Notion 时需启用完整折叠模式而非只做描述精简（Notion 描述原本只有 `521` tokens）。
- **混用未审计社区 MCP：** `mcpproxy-go` 提供 BM25 检索与工具投毒（TPA）隔离保护。
- **想按项目隔离工具组：** MetaMCP 可把 Notion 放进独立文档工作区，但在该工作区内仍需叠加按需折叠才能消掉 `23,921` tokens。
- **高频查询大型数据库/Block 列表：** Notion 返回体中 `rich_text`、`plain_text` 等键名高度重复，非常适合叠加 **Terse** 压减第二层体积，但必须与第一层折叠代理配合使用。
- **多客户端零依赖本地方案：** `hardfence` 的 `mcp-diet` 可在 0 外部依赖下把 Notion 从 **23,921** 折叠至 **387 tokens/轮（-98.4%）**。**如实说明短板：** 目前 `mcp-diet` 仅支持本地 `stdio`（无 Web UI 或远程 HTTP/OAuth 代理），要求 **Python 3.11+**，且对超出 **16KB** 的响应做硬截断提示而非 Terse 式的无损编解码。

---

## 60 秒本地自测与落地清单

先离线探测本地配置中 Notion 的真实 Schema 体积（纯只读、0 联网）：

```bash
uvx hardfence mcp-audit
```

再回溯近 7 天的会话日志，确认账单主要来自首轮前缀失稳还是 `API-get-block-children` / `API-query-data-source` 返回体膨胀：

```bash
uvx hardfence autopsy --days 7
```

1. **第一层止血：** 用 `mcp-diet`（`387` tok/轮）、`mcp-compressor`、`mcpproxy-go` 或 `defer_loading` 折叠 `@notionhq/notion-mcp-server`。
2. **第二层防线：** 读页面优先用 `API-retrieve-page-markdown`，查库必传 `page_size` 与 `filter_properties`，大列表场景叠加 **Terse**。

---

## 常见问题解答（FAQ）

### 1. 为什么 Notion MCP 只有 24 个工具却高达 23,921 tokens？
因为 `@notionhq/notion-mcp-server` 直接从 Notion REST OpenAPI 规范自动生成 `API-*` 工具定义，把 10 层嵌套过滤语法树、富文本属性和 **100 组枚举** 全部塞进 `inputSchema`，拉高单工具均值至 **997 tokens**。

### 2. 为什么精简 Schema 对 Notion 只省下 7.9%（23,921 → 22,030）？
全库 24 个工具的文本描述本来只有 `521` tokens，**93.8%（`22,445` tokens）** 是无法靠删空格和缩写消除的硬性参数结构树。只有把未调用的工具折叠到按需检索代理后，才能实现 **98.4%** 降幅（降至 **387 tokens/轮**）。

### 3. 读 Notion 页面时应该用 `API-retrieve-page-markdown` 还是 `API-get-block-children`？
如果只需阅读正文做理解或总结，优先用 `API-retrieve-page-markdown`；`API-get-block-children` 会返回每个块节点的 UUID、`rich_text[]` 与样式元数据，第二层返回体体积通常成倍放大。

### 4. `hardfence mcp-diet` 可以和 `Terse` 串联使用吗？
可以且互补：前者负责把首轮 `23,921` tokens 的 Schema 压到 **387 tokens/轮**，后者负责无损压缩 `API-query-data-source` 返回的重复结构化行数据，在触及 **16KB** 安全上限前尽量保真缩容。

---

## 相关评测与索引导航

- **旗舰总表：** [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评：** [数据库、知识库与办公协作 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- **同类别工具评测：** [Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **评测总目录：** [评测总索引](../index.md)
