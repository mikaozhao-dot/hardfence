**语言：** [English](../../en/tools/chrome-devtools.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# Chrome DevTools MCP Token 消耗实测：33 个工具每轮 9,165 Token 的结构拆解与多服务叠加账本

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文对所有同类方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 与 Terse——均如实列出其架构原理、优势与适用边界，对 `hardfence` 自家短板（目前仅支持 `stdio`、无 Web UI 与远程 HTTP/OAuth 代理、依赖 Python `>=3.11`、超长响应采用 `16KB` / `16,384` 字节硬截断而非无损 JSON 压缩）也同样如实披露。文内所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

> **数据来源边界——本机实测（`local_measured`）**：本文全部指标来自**本机实测**（本地 Antigravity 工作站 MCP 缓存快照，采集自常驻 Chrome DevTools MCP 服务的 33 个规范化工具 Schema），并统一使用 `hardfence` 确定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算。

---

## 核心结论与实测快照

单看数字，Chrome DevTools MCP 的冷启动体积似乎并不算极端：**33 个工具**每轮占用 **`9,165` 个原始 Token**（单工具平均 **`278` Token**），远低于 [CUA Driver MCP](../tools/cua-driver.md)（`63` 个工具 = `63,122` Token）或 [Sentry MCP](../tools/sentry.md)（`79` 个工具 = `90,743` Token），但也比主打轻量 E2E 控制的 [Playwright MCP](../tools/playwright.md)（`25` 个工具 = `6,049` Token）高出 **`51.5%`**。

真正让 `chrome-devtools` 成为账单隐形推手的原因，是它在工作站配置中**长期常驻**。在我们实测的 5 服务常驻工作站基准中，`chrome-devtools` 与另外 4 个音视频及知识库服务并存（`davinci-resolve` `37` 工具 / `39,780` Token；`libtv` `70` 工具 / `38,413` Token；`chrome-devtools` `33` 工具 / `9,165` Token；`editroom` `44` 工具 / `8,502` Token；`gbrain` `9` 工具 / `3,471` Token），合计 **`193` 个工具 = `99,331` tok/轮**。接入 `hardfence mcp-diet` 折叠后，无论是整套 5 服务工作站还是单独的 `chrome-devtools`，每轮固定开销都会统一收敛至 **`387` tok/轮**（5 服务整栈降幅 **`-99.6%`**，单工具降幅 **`-95.8%`**）。

| 指标项 | 实测数值 | 工程说明 |
|---|---:|---|
| **数据来源边界** | `本机实测` | 本地 Antigravity 工作站 MCP 缓存快照（`33` 个规范化工具 Schema） |
| **注册工具数（`tools/list`）** | `33` | 覆盖页面交互、DOM/CSS、控制台、网络、Lighthouse、堆快照与性能追踪 |
| **原始每轮 Schema 开销** | `9,165` tok/轮 | `parameters` 规范化为 `inputSchema`；每次冷启动与缓存失效全量注入 |
| **单工具平均体积** | `278` tok | 高于 `playwright`（`242` tok/工具），受 CSS/环境模拟/Logpoint 规则拖累 |
| **精简后 Schema 体积** | `6,073` tok | **`-33.7%`**（`minify_tool_schema()` 剥离长说明与重复 `$schema`） |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | **`-95.8%`**（固定 `mcp_discover` + `mcp_invoke` 微内核） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,555` Token 说明文案 + 重复 `$schema` 与 `pageId` 样板 |

---

## Schema 解剖与 `top_heavy_tools` 明细

逐条核查 Chrome DevTools MCP 的 33 份工具定义，可以定位三个最核心的结构特征：

1. **零 `outputSchema` 与 `annotations` 噪音，但参数样板高频重复**：与 `Firecrawl MCP`（`outputSchema` 独占 `22,865` Token）或 [Playwright MCP](../tools/playwright.md)（`annotations` 占 `716` Token）不同，`chrome-devtools` 的 `outputSchema` 和 `annotations` 均为 `0`。全部 `9,165` Token 都消耗在工具名称、`1,555` Token 的 `description` 说明文案与输入参数结构中；其中 `33/33` 个工具重复声明 `"$schema": "https://json-schema.org/draft/2020-12/schema"` 与 `"additionalProperties": false`，且 **`31/33` 个工具重复粘贴完全一致的 `pageId` 对象定义**（`"Targets a specific page by ID."`）。
2. **高密度调试工具撑起三分之一开销**：排名前五的重型工具合计占用 **`2,905` 原始 Token（占全服务 `31.7%`）**：

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 核心膨胀成因 |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39.0%` | 11 个输入字段（`viewport`、`geolocation`、`userAgent`、`cpuThrottlingRate`、`extraHttpHeaders` 等）+ 5 组枚举 |
| 2 | `get_css_styles` | `602` | `266` | `-55.8%` | 仅 `description` 就占 **`307` Token**，详述 CSS 层叠优先级、`[overloaded]`、`var()` 解析与分页规范 |
| 3 | `set_logpoints` | `587` | `147` | `-75.0%` | 仅 2 个入参（`logpoints`、`pageId`），却附带 **`248` Token** 的长说明与断点语法示例 |
| 4 | `evaluate_script` | `581` | `316` | `-45.6%` | 8 个入参（`function`、`args`、`format` 枚举 `["function","script"]`、`filePath`、`sourcePath`、`dialogAction`、`waitForStableDom`、`pageId`） |
| 5 | `list_console_messages` | `423` | `355` | `-16.1%` | 6 个入参，包含 20 项 `types` 枚举列表（`"log"`、`"debug"`、`"info"`……`"issue"`）、`includeStackTraces` 与分页参数 |

在完整 33 个工具集合（`click`、`close_page`、`drag`、`emulate`、`evaluate_script`、`fill`、`fill_form`、`get_console_message`、`get_css_styles`、`get_network_request`、`handle_dialog`、`hover`、`lighthouse_audit`、`list_console_messages`、`list_network_requests`、`list_pages`、`navigate_page`、`new_page`、`performance_analyze_insight`、`performance_start_trace`、`performance_stop_trace`、`press_key`、`resize_page`、`screencast_start`、`screencast_stop`、`select_page`、`set_logpoints`、`take_heapsnapshot`、`take_screenshot`、`take_snapshot`、`type_text`、`upload_file`、`wait_for`）中，单靠静态压缩（`minify_tool_schema()`）只能把体积从 `9,165` 压到 `6,073` Token（`-33.7%`），因为 `emulate` 和 `list_console_messages` 等必须保留的枚举与深层对象依然占据逾六千 Token。

---

## 两层成本机制：Schema 常驻税与运行时对话雪崩

### 第一层：常驻挂载导致的 TTL 缓存失效与工具数上限
单独挂一个 `chrome-devtools`（`9,165` Token）看似尚可承受，但它最常见的使用形态是**作为全局常驻调试器与其他大体积 MCP 并行开启**。在我们的[视频与创作 MCP 横评](../roundups/video-mcp-token-benchmark.md)所测 5 服务工作站上，它与达芬奇、LibTV、EditRoom、GBrain 共同组成 **`193` 工具 = `99,331` tok/轮** 的庞大前缀（如果再开启 `comfy-mcp` 的 `39` 个工具 ≈ `19,341` tok/轮，总量更是突破 `118,000` tok/轮）。

只要你在等待前端构建、Lighthouse 跑分或本地视频导出时暂停超过 5 分钟，大模型供应商的 Prompt Cache TTL 就会过期，下一次交互立刻重新为这 `9,165` Token（及同栈所有服务）按高价缓存写入重新计费。此外，在 Cursor 这类限制 40 个工具上限的客户端中，单独一个 `chrome-devtools` 就占掉了 `33/40` 的配额。

### 第二层：`tools/call` 返回体雪崩（无障碍树、网络流与全量快照）
即便通过折叠代理把第一层压到了 `387` Token，Chrome DevTools MCP 在对话中段依然可能因为 **Layer 2 返回载荷过大**把上下文撑爆——所有返回值都会留在历史消息里，在后续每一轮追问中重复计费：

- **`includeSnapshot: true` 触发的连续重播**：`take_snapshot`（尤其开启 `verbose: true` 时）会吐出整棵页面的 UID 无障碍树；更危险的是 **`7` 个高频交互工具**（`click`、`drag`、`fill`、`fill_form`、`hover`、`press_key`、`upload_file`）都带有 `includeSnapshot` 开关，一旦设为 `true`，每次点击或输入都会把整页 DOM 快照再次塞回对话流。
- **未分页的控制台与网络请求风暴**：调用 `list_console_messages`（开启 `includeStackTraces: true`）或 `list_network_requests` 时，若省略 `pageIdx` 与 `pageSize` 分页参数，单次就能把几十条第三方埋点请求与压缩后的 JS 调用栈全量灌入上下文。
- **性能追踪与诊断大文件**：`take_screenshot`、`lighthouse_audit`、`performance_start_trace` / `performance_stop_trace`、`screencast_start` 与 `take_heapsnapshot` 若直接内联返回，单次即可制造数十 KB 至上 MB 的载荷冲击。

**Schema 内置防爆参数（实战必用）**：`chrome-devtools` 自身已经设计了完善的 Layer 2 节流阀——交互操作默认保持 `includeSnapshot: false`；列表查询（`get_css_styles`、`list_console_messages`、`list_network_requests`）务必传入 `pageIdx` 与 `pageSize`；在支持磁盘落盘的 **`9` 个工具**（`evaluate_script`、`get_network_request`、`lighthouse_audit`、`performance_start_trace`、`performance_stop_trace`、`screencast_start`、`take_heapsnapshot`、`take_screenshot`、`take_snapshot`）上优先指定 `filePath` 或 `outputDirPath`，让大产物留在本地磁盘而非聊天窗口。

---

## 6 套 MCP 省 Token 方案公平对比

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 `chrome-devtools` 的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 服务端正则 / BM25（`tool_search_tool_bm25_20251119`） | 初始约省 **~85%** | 绑定 Claude 生态，无法复用到 Cursor / Codex CLI / Antigravity；不压缩 Layer 2 返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多档压缩 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖本地编译态扩展包；缺少离线历史会话账单尸检与缓存失效归因 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | 守护进程 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削减（突破 40/128 工具上限） | 守护进程与审批机制对本地调试偏重；无 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离服务，支持单工具开关与描述覆盖 | 取决于人工工作区拆分粒度 | 需运行 Docker 与数据库；同一工作区内部不做自动 BM25 折叠；上游提示维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一层折叠（`9,165` tok/轮原样存在）；有一次性引导开销，须与第一层工具叠加 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截断 + `token-autopsy` | 单服务降 **95.8%**（`9,165 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；硬性要求 Python `>=3.11`；`16KB` 硬截断会丢弃超长尾部 DOM/网络行 |

### 各方案在浏览器调试场景的取舍
- **`hardfence` 的优势区**：当 `chrome-devtools` 长期挂在多服务本地 `stdio` 栈里时，`mcp-diet` 能零外部依赖地把整套 `193` 工具（`99,331` Token）或单服务 `9,165` Token 一律压平到 `387` tok/轮，同时用 `16KB` 硬截断兜底，防止一次忘加 `pageSize` 的 `list_network_requests` 瞬间写爆上下文。
- **`Terse` 与原生 `filePath` 的优势区**：如果你需要完整分析数百条网络请求 JSON 而不想触发 `16KB` 截断，`Terse` 能在无损保留全部字段的前提下将 JSON 返回压小 `40%–80%+`；而对于性能 trace、堆快照和截图，直接使用 `chrome-devtools` 自带的 `filePath` / `outputDirPath` 落盘更彻底。
- **`mcp-compressor` / `mcpproxy-go` 的优势区**：如果浏览器调试运行在 CI 容器的远程 Streamable HTTP 端点，或者同配置中混用了未审计的第三方 MCP 需要 TPA 防投毒隔离，`mcp-compressor` 与 `mcpproxy-go` 支持的传输协议与安全策略是纯 `stdio` 版的 `hardfence` 目前不具备的。

---

## 60 秒本地自测与场景选型建议

无需联网或上传配置，一分钟内就能测出你本地浏览器 MCP 的真实账单：

```bash
# 1. 扫描所有本地 stdio MCP 的冷启动 Schema 体积
uvx hardfence mcp-audit

# 2. 排查过去 7 天账单究竟烧在缓存失效还是快照/网络返回体膨胀
uvx hardfence autopsy --days 7

# 3. 将多服务 stdio 配置折叠为 387 tok/轮（随时可无损还原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 选型建议
1. **只使用 Claude Code**：开启官方 **Anthropic Tool Search（`defer_loading: true`）**，零代理即可省约 `85%`，同时保持 `includeSnapshot: false`。
2. **多客户端混用本地 `stdio` 栈（Claude Code / Cursor / Codex CLI / Antigravity）**：用 **`hardfence mcp-diet`**（5 服务基准 `99,331 → 387` tok/轮）或 **`mcp-compressor`**（`70%–97%`）折叠，一并解决 Cursor 的 40 工具限制。
3. **仅做常规无头网页点击与表单回归（不需要 CSS 级联、Logpoint 或内存堆快照）**：改用更轻的 [Playwright MCP](../tools/playwright.md)（`25` 工具 = `6,049` Token），或用 **MetaMCP** 把 `chrome-devtools`（33 工具 = 9,165 Token）隔离在独立前端工作区中按需开启。
4. **高频排查大型 JSON 网络列表与接口日志**：在折叠代理下层叠加 **Terse**，并强制配合 `pageIdx` / `pageSize` 分页。

---

## 常见问答（FAQ）

### 1. 为什么 Chrome DevTools MCP 只有 33 个工具却要 9,165 Token，而且在 5 服务工作站里特别显眼？
虽然它没有 `outputSchema` 和 `annotations`，但自带 `1,555` Token 的长文案（如 `get_css_styles` 单条说明占 `307` Token、`set_logpoints` 占 `248` Token）、高密度的多枚举参数（`emulate` 占 `712` Token、`list_console_messages` 含 20 项 `types` 枚举），以及 31–33 次重复的 `$schema` 与 `pageId` 定义。在 `193` 工具 / `99,331` tok/轮的 5 服务工作站中，只要它保持常驻，就会直接占用 33/40 的 Cursor 工具配额并放大每次缓存失效的重建账单。

### 2. Chrome DevTools MCP（`9,165` Token）和 Playwright MCP（`6,049` Token）哪个更省 Token？
按第一层冷启动 Schema 算，[Playwright MCP](../tools/playwright.md) 比 `chrome-devtools` 轻 **34.0%**（`6,049` vs. `9,165` Token，`25` 工具 vs. `33` 工具）。但 Playwright 不提供 CDP 层的 `get_css_styles`、`set_logpoints`、`performance_start_trace`、`take_heapsnapshot` 和 `lighthouse_audit`。日常 E2E 选 Playwright，深度样式/性能排障选 Chrome DevTools，多服务并存时用 `mcp-diet` 统一折到 `387` tok/轮即可。

### 3. `includeSnapshot: false`、`pageSize`/`pageIdx` 与 `filePath` 如何阻止 Layer 2 上下文雪崩？
保持 `includeSnapshot: false` 可以避免 `click`、`fill`、`drag`、`hover` 每次操作后重新把整棵无障碍树塞回历史记录；传入 `pageIdx` 与 `pageSize` 能限制 `get_css_styles`、`list_console_messages`、`list_network_requests` 的单次返回条数；而在 `evaluate_script`、`take_screenshot`、`take_snapshot`、`lighthouse_audit` 等 9 个工具上启用 `filePath` / `outputDirPath`，能把大体积追踪文件留在磁盘上，彻底阻断每轮对话重播。

### 4. 用 `defer_loading`、`mcp-compressor` 或 `hardfence mcp-diet` 折叠后，会不会影响 `pageId` 和 `uid` 的连续操作？
不会。Schema 折叠代理只负责在工具发现阶段按需返回精简或按需检索的 Schema（如 `mcp_discover` / `get_tool_schema`）；一旦模型通过 `mcp_invoke` 调用 `select_page`、`take_snapshot` 或 `click`，所有参数（`pageId`、`uid`）和底层有状态的 Chromium 浏览器会话都会原封不动地透传给 `chrome-devtools` 进程。

---

## 相关实测与延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [视频与创作类 MCP Token 消耗横评](../roundups/video-mcp-token-benchmark.md)
- [Playwright MCP Token 消耗实测](../tools/playwright.md)（`25` 工具 = `6,049` tok/轮）
- [CUA Driver MCP Token 消耗实测](../tools/cua-driver.md)（`63` 工具 = `63,122` tok/轮）
- [Sentry MCP Token 消耗实测](../tools/sentry.md)（`79` 工具 = `90,743` tok/轮）
