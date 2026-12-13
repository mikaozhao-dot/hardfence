# Google Drive MCP Token 实测评测：42,764 Token、131 工具五合一捆绑与重复别名陷阱

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [评测总索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

很多人本以为装上 `piotr-agier/google-drive-mcp`（`@piotr-agier/google-drive-mcp@2.14.1`）只是多几个网盘读写接口，实际提取其 `createMcpServer()` 全量定义后会大吃一惊：它一口气注册了 **131 个工具**，首轮冷启动吞掉 **42,764 tokens/轮**。深入拆解这 131 份 Schema 可以看到**三重叠加反模式**——“五套办公产品塞进一个包”、一字不差的重复别名工具，以及直接击穿 Cursor 40 工具建议上限和 OpenAI 128 函数硬上限的工具数量。

---

## 数据来源与核心实测指标

| 评估维度 | 提取估算值 | 说明 |
| :--- | :--- | :--- |
| **数据来源** | **公开仓库实查估算** | `piotr-agier/google-drive-mcp`（commit `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`，npm `@piotr-agier/google-drive-mcp@2.14.1` `createMcpServer()`） |
| **注册工具数** | **131 个** | 超过 Cursor 40 工具上限（3.3 倍）与 OpenAI 128 函数硬上限 |
| **原始 Schema 体积（第一层）** | **42,764 tokens / 轮** | 单工具平均 **326 tokens**（`inputSchema` 占 `34,754`，`description` 占 `5,597`） |
| **仅做 Schema 精简压缩** | **29,624 tokens / 轮** | 精简虽省 **-30.7%**，但仍残留近 3 万 Token 且不减工具数 |
| **折叠后开销（`mcp-diet`）** | **387 tokens / 轮** | 第一层降幅 **99.1%**（每轮立省 `42,377` tokens） |
| **主要膨胀标签** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 最大嵌套 **9 层**，含 **75 组枚举（294 个枚举值）** |

---

## 第一层 Schema 诊断：三重叠加的膨胀反模式

对 `piotr-agier/google-drive-mcp` 全部 131 个工具定义逐一解构，可以看到三大典型结构病灶：

1. **“Drive”名义下捆绑了五套 Google Workspace 产品（131 工具）：** 整个服务实际包含 **Google Drive（30 工具）**、**Google Docs（36 工具）**、**Google Sheets（34 工具）**、**Google Slides（25 工具）** 以及 **Google Calendar（6 工具）**。哪怕你只想在网盘里找一份 PDF，第一轮也要把 34 个表格样式接口和 25 个幻灯片排版接口全塞进系统前缀。
2. **完全重复的别名 Schema（单一功能双倍计费）：** 多个兼容别名直接拷贝了整套庞大的 `inputSchema`：
   - `formatGoogleDocParagraph`（**1,793** tokens）在说明中明确标注是 `applyParagraphStyle`（**1,863** tokens）的别名——两者完整重复了同一份 28 属性、8 枚举（34 个值）的段落排版参数树！
   - `formatGoogleDocText`（**648** tokens）同理镜像复制了 `applyTextStyle`，`addSheet`（**160** tokens）则直接重复包装了 `addSpreadsheetSheet`。
3. **静默击穿客户端工具数量上限：** 仅挂载这一个 Server（**131 个工具**），就已经超越 OpenAI API 的 128 函数硬上限，也远超 Cursor 的 40 工具红线，很容易导致客户端截断报错或模型挑错工具。

### `piotr-agier/google-drive-mcp` 体积最高的 5 个工具

| 工具名称 | 原始 Token | 精简后 Token | 主要膨胀成因 |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1,863** | 1,412 | 28 个 Docs 段落对齐、边框、底纹属性与 8 组枚举（34 个值） |
| `formatGoogleDocParagraph` | **1,793** | 1,412 | `applyParagraphStyle` 的完全重复别名，携带一模一样的 `inputSchema` |
| `styleDocTable` | **1,433** | 1,061 | 深层嵌套的表格单元格边距、RGB 边框颜色与范围结构 |
| `updateGoogleSheetIfUnchanged` | **1,083** | 414 | 条件并发校验说明加上 A1 单元格矩阵更新结构 |
| `getGoogleSheetCells` | **756** | 407 | 多区域 A1 范围语法、值渲染模式与网格元数据开关 |

---

## 第二层风险：运行时返回体膨胀（`tools/call`）

当 AI 开始读写文档或电子表格时，第二层返回体同样极具破坏力：

- **按单元格吐出的表格矩阵（`getGoogleSheetCells`）：** 拉取大范围表格会为每个单元格返回 A1 坐标、公式、`formattedValue` 与样式字典，业务表格动辄膨胀至 `20KB–80KB`。
- **整篇文档与幻灯片 JSON 树（`getGoogleDocContent`、`getGoogleSlidesContent`）：** 未分页读取整份文档或 PPT 会把结构元素树、样式分段和演讲者备注全部灌入会话历史。
- **未限流的文件夹列举（`listFolder`、`search`）：** 不带严格 `pageSize` 与查询条件时，单次目录检索会返回数百个文件的权限与所有者数组。

**第二层落地方案：**
- 读文档优先使用分页接口（`readGoogleDocPaginated` / `getGoogleDocContentPaginated`），读表格务必限定紧凑的 A1 区域（如 `Sheet1!A1:F50`）。
- 列举网盘文件时传入精确 `q` 过滤条件与小 `pageSize`。
- 开启 `mcp-diet` 的 **16KB** 截断护栏；若需要拉取大段结构化表格数据且要求无损，可在内层叠加 **Terse**。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 `Tool Search`** | `defer_loading` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 无法解决 Cursor / OpenAI 客户端超限问题 |
| **Atlassian `mcp-compressor`** | Rust 核心元工具代理 + 分级压缩 | 第一层：Schema | 省 **70%–97%** Schema | Rust / Python / TS 编译依赖 | 通用（支持 `stdio` / HTTP / OAuth） | 仅代理层压缩（带 `--shrinkfit`），缺离线尸检 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 隔离 | 第一层：Schema + 安全 | 按需检索绕过 40/128 上限 | 编译态 Go 守护进程 + Web UI | 通用 | 独立后台守护进程偏重，不压返回体 |
| **MetaMCP** | 可视化网关 + 逐工具开关/隔离 | 工作区级隔离 | 取决于人工开关力度 | Docker / Node.js + 后端数据库 | 通用（集中分发） | 工作区内不自动按轮折叠，需手动关停百余工具 |
| **Terse** | 无损紧凑结构编码（`__terse_table__`） | **第二层：返回体** | 冗余 JSON 压小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可叠加） | **不减少 131 工具数量**，也留存 `42,764` 首轮税 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者)* | 本地 `<0.2ms` BM25 折叠 + 截断 + 尸检 | 第一层 + 16KB 截断 + 审计 | Google Drive 降 **99.1%**（`42,764 → 387`） | Python 3.11+ 标准库（0 外部依赖） | 通用标准 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP），非 Terse 无损编解码 |

### 针对 Google Drive MCP 的选型取舍

- **仅使用 Claude Code：** 开启 `defer_loading` 即可缓解大部分首轮 Schema 拥堵，但跨端切换到 Cursor 时仍会撞工具数限制。
- **跨多客户端且需大返回体缓冲：** Atlassian `mcp-compressor` 用 `get_tool_schema` + `invoke_tool` 规避工具数上限，配合 `--shrinkfit`（>20k 字符截断）能接住表格大返回。
- **需要安全隔离与绕过 40/128 上限：** `mcpproxy-go` 是专门针对工具数超限与 TPA 投毒防护的 Go 网关方案。
- **想手动永久禁用 Slides/Calendar 子集：** MetaMCP 的网页端逐工具开关能把不需要的 31 个工具直接关掉，但剩下的 100 个工具仍需配合按需折叠。
- **高频读取大型 Google Sheets 网格：** **Terse** 对表格单元格 JSON 阵列压缩率极高，但必须叠在第一层折叠代理之后使用。
- **零依赖全自动折叠 + 绕过工具上限：** `hardfence` 的 `mcp-diet` 将全部 131 个工具折叠为 `mcp_discover` + `mcp_invoke`（**387 tokens/轮，降幅 -99.1%**），同时一次性解决 `42,764` tokens 账单与 40/128 工具数限制。**如实说明短板：** `mcp-diet` 目前仅支持本地 `stdio`（无 Web UI、不支持远程 HTTP/OAuth 代理），依赖 **Python 3.11+**，且对超出 **16KB** 的响应做硬截断加分页提示，而非 Terse 式的无损结构编码。

---

## 60 秒本地自测与落地清单

离线核查你的本地 Google Drive MCP 是否已经占用超 4 万 Token 或逼近工具上限：

```bash
uvx hardfence mcp-audit
```

审计近 7 天会话日志，排查消耗来自 `42,764` tokens 的前缀缓存失效还是 `getGoogleSheetCells` 大返回重播：

```bash
uvx hardfence autopsy --days 7
```

1. **第一层必选动作：** 将 `piotr-agier/google-drive-mcp` 接入 `mcp-diet`（`387` tok/轮）、`mcp-compressor`、`mcpproxy-go` 或 Claude `defer_loading`。
2. **第二层防护：** 文档统一分页读取、表格严格限制 A1 范围，海量单元格读取场景内层叠加 **Terse**。

---

## 常见问题解答（FAQ）

### 1. 为什么一个 Google Drive MCP 会多达 131 个工具、42,764 tokens？
因为 `piotr-agier/google-drive-mcp` 实际上把 Drive（30）、Docs（36）、Sheets（34）、Slides（25）和 Calendar（6）五套产品全打包进同一个 MCP 服务里，甚至还保留了像 `formatGoogleDocParagraph`（`1,793` tokens）完全复制 `applyParagraphStyle`（`1,863` tokens）的重复别名接口。

### 2. 为什么在 Cursor 或 OpenAI 类模型里挂载它经常报错或丢工具？
**131 个工具** 已经直接超过 OpenAI 的 128 函数硬上限，也是 Cursor 40 工具上限的 3.3 倍。通过 `hardfence mcp-diet`（仅暴露 2 个元工具 / `387` tokens）或 `mcpproxy-go` 做 BM25 折叠后，即可无损调用全部 131 项能力。

### 3. 只做 Schema 精简能解决 Google Drive MCP 的问题吗？
不能。精简后体积仍剩 **29,624 tokens**（仅降 -30.7%），而且 131 个工具数量一个都没少，依然会撞 128 上限；必须使用第一层折叠把首轮降到 **387 tokens/轮（-99.1%）**。

### 4. Google Drive MCP 和 Gmail MCP 的膨胀原因一样吗？
两者恰好代表两种极端：`piotr-agier/google-drive-mcp` 靠 131 个多产品平铺接口堆出 `42,764` tokens（均重 `326`/工具）；而 [Gmail MCP](../tools/gmail.md) 只有 `14` 个工具却高达 `14,167` tokens（均重 `1,012`/工具），根源是单工具 7,500 字符级超长说明与 Pydantic `anyOf` 可空联合结构。

---

## 相关评测与索引导航

- **旗舰总表：** [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评：** [数据库、知识库与办公协作 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- **同类别工具评测：** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **评测总目录：** [评测总索引](../index.md)
