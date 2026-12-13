**语言：** [English](../../en/tools/playwright.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# Playwright MCP（`@playwright/mcp`）Token 消耗实测：极简文案、抗压缩 `anyOf` 与无障碍树膨胀

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文对所有同类方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 与 Terse——均如实列出其架构原理、优势与适用边界，对 `hardfence` 自家短板（目前仅支持 `stdio`、无 Web UI 与远程 HTTP/OAuth 代理、依赖 Python `>=3.11`、超长响应采用 `16KB` / `16,384` 字节硬截断而非无损 JSON 压缩）也同样如实披露。文内所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

> **数据来源边界——本机实测（`local_measured`）**：本文全部指标来自**本机实测**（本地 stdio 实测 `npx -y @playwright/mcp --headless --isolated`，现场采集 `25` 个工具的 `tools/list` 返回），并统一使用 `hardfence` 确定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算。

---

## 核心结论与实测快照

微软官方维护的 `@playwright/mcp` 是浏览器自动化领域 Schema 最精干的实现之一。全部 **25 个工具**的原始 `tools/list` 开销仅为 **`6,049` tok/轮**（单工具平均 **`242` Token**），比 [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` 工具 = `9,165` Token）轻 **`34.0%`**，比原生桌面 GUI 自动化工具 [CUA Driver MCP](../tools/cua-driver.md)（`63` 工具 = `63,122` Token）轻 **`90.4%`**，也远低于 [Firecrawl MCP](../tools/firecrawl.md)（`39` 工具 = `52,954` Token）。

但实测却揭示了一个反直觉现象：**单纯对 Playwright 做 Schema 静态精简几乎压不下去。** 运行确定性 `minify_tool_schema()` 只能把 `6,049` 压到 `3,782` Token，降幅仅 **`37.5%`**（而 `cua-driver` 和 `firecrawl` 单靠精简就能降 `69.6%` 与 `69.5%`）。原因在于 Playwright 本身的 `description` 已经极度克制（25 个工具合计仅 `499` Token），真正占位的是必须保留的结构化契约（`anyOf` 可空枚举、`element` + `target` 交互定义）与 `annotations` 元数据（`716` Token）。只有通过 `hardfence mcp-diet` 执行按需折叠，才能把这 25 个工具统一压至 **`387` tok/轮（`-93.6%`）**。

| 指标项 | 实测数值 | 工程说明 |
|---|---:|---|
| **数据来源边界** | `本机实测` | 本地 stdio 实测（`npx -y @playwright/mcp --headless --isolated`，`25` 个工具） |
| **注册工具数（`tools/list`）** | `25` | 涵盖导航、ARIA 无障碍快照、交互、媒体模拟、网络/控制台与标签页 |
| **原始每轮 Schema 开销** | `6,049` tok/轮 | `499` Token 极简文案 + `716` Token `annotations` + `anyOf` 联合类型 |
| **单工具平均体积** | `242` tok | 2A 浏览器与网页抓取组中单轮原始起步体积最小 |
| **精简后 Schema 体积** | `3,782` tok | 仅降 **`-37.5%`**，因浅层 `anyOf` 结构无法被安全剔除 |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | **`-93.6%`**（`mcp_discover` + `mcp_invoke` 微内核） |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations` 噪音、重复 `$schema` 与 `element`/`target` |

---

## Schema 解剖与 `top_heavy_tools` 明细

拆解 `@playwright/mcp` 现场抓回的 25 个工具 Schema，能看出它与“长文案型”MCP 截然不同的构成：

1. **短文案与全覆盖 `annotations` 形成倒挂**：全部 25 个工具的 `description` 总计只有 **`499` Token**（平均每个工具不到 20 Token）；但 MCP `annotations`（`title`、`readOnlyHint`、`destructiveHint`、`openWorldHint`）覆盖了 **`25/25` 个工具**，独占 **`716` Token（占原始 Schema 总量的 `11.8%`）**，元数据开销反超功能描述本身。
2. **重复的 Draft 2020-12 声明与交互参数样板**：全部 `25` 个工具均附带 `"$schema": "https://json-schema.org/draft/2020-12/schema"` 与 `"additionalProperties": false`；其中 `7` 个交互工具重复声明相同的 `"element"`（权限提示文本）与 `"target"`（快照引用或选择器）字段。
3. **`anyOf` 联合类型抵抗静态精简**：排名前五的重型工具如下：

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 核心膨胀成因 |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47.5%` | 6 个入参（`element`、`target`、`type` 枚举 `["png","jpeg","webp"]`、`filename`、`fullPage`、`scale` 枚举 `["css","device"]`） |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18.7%`** | 5 个参数全部采用嵌套 `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` 联合类型，精简几乎无效 |
| 3 | `browser_fill_form` | `350` | `171` | `-51.1%` | 嵌套 `fields` 对象数组（含 `element`、`target`、`name`、5 项 `type` 枚举与 `value`） |
| 4 | `browser_find` | `349` | `154` | `-55.9%` | `text`、`regex`、`filename`；说明中明确标注“比抓取完整快照更省开销” |
| 5 | `browser_drop` | `325` | `223` | `-31.4%` | `element`、`target`、`paths` 数组，以及带 `propertyNames` + `additionalProperties` 的 `data` 映射 |

完整 25 工具列表包括：`browser_close`、`browser_resize`、`browser_console_messages`、`browser_handle_dialog`、`browser_emulate_media`、`browser_evaluate`、`browser_file_upload`、`browser_drop`、`browser_find`、`browser_fill_form`、`browser_press_key`、`browser_type`、`browser_navigate`、`browser_navigate_back`、`browser_network_requests`、`browser_network_request`、`browser_run_code_unsafe`、`browser_take_screenshot`、`browser_snapshot`、`browser_click`、`browser_drag`、`browser_hover`、`browser_select_option`、`browser_tabs`、`browser_wait_for`。值得安全团队额外留意的是，`browser_run_code_unsafe` 在其 Schema 描述中明确标注了 `"RCE-equivalent"`（等效远程代码执行）风险，多租户或共享工作站应评估是否放行。

---

## 两层成本机制：6,049 Token 的轻量服务为什么仍会撑爆会话？

### 第一层：单挂载尚可承受，多服务并存立触红线
如果只为专项 E2E 测试单挂 `@playwright/mcp`，`6,049` tok/轮（精简后 `3,782`）尚在可控区间；当然用 `hardfence mcp-diet` 折到 `387` tok/轮仍能每轮净省 `5,662` Token（`-93.6%`）。

但在真实全栈开发环境中，`25` 个工具叠加其他服务会迅速撞上两堵墙：
- **Cursor 40 工具上限**：把 Playwright（`25` 工具）与 `GitHub MCP`（`158` 工具）甚至 `filesystem`（`16` 工具）并排挂载时，立刻超出 Cursor 的 40 工具限制。
- **工作站前缀膨胀联动**：参考我们 5 个常驻服务的真实工作站基准（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合计 **`193` 工具 = `99,331` tok/轮**），未折叠时再叠加 Playwright 会把冷启动推高到 `105,000+` Token；而纳入 `mcp-diet` 后，整套多服务栈依然锁定在 `387` tok/轮（5 服务基准降幅 `-99.6%`）。

### 第二层：`tools/call` 无障碍快照与截图雪崩
Playwright 真正吞噬额度的是 **Layer 2（`tools/call`）** 的页面状态回传：

- **全量 `browser_snapshot` 膨胀**：Playwright 依赖结构化 ARIA 无障碍快照定位元素。在复杂后台管理系统或信息流页面上，一次不加限制的 `browser_snapshot`（尤其当传入 `boxes: true` 附带坐标框时）单次就会向对话历史灌入 **10,000–35,000+ Token** 的结构文本，并在后续每一轮继续重播。
- **内联截图与静态资源网络噪音**：调用 `browser_take_screenshot` 时若不传 `filename`，图像数据会直接塞进消息体；调用 `browser_network_requests`（带 `static: true`）或 `browser_console_messages`（带 `all: true`）则会将大量静态资源和冗余日志写入上下文。

**Playwright 自带的 3 个 Layer 2 止血开关：**
1. **用 `browser_find` 代替全量 `browser_snapshot`**：通过 `text` 或 `regex` 精准检索无障碍树局部节点（官方文档直言 `"cheaper than capturing the whole snapshot"`）。
2. **用 `depth` 与 `target` 收窄 `browser_snapshot`**：把快照范围限制在目标容器节点与浅层深度，避免每次扫整棵 `document`。
3. **在 8 个工具上启用 `filename` 落盘**：`browser_console_messages`、`browser_evaluate`、`browser_find`、`browser_network_requests`、`browser_network_request`、`browser_run_code_unsafe`、`browser_take_screenshot` 与 `browser_snapshot` 全部支持 `filename` 参数，把大体积输出写进本地文件而非对话流。

---

## 6 套 MCP 省 Token 方案公平对比

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 `@playwright/mcp` 的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 服务端正则 / BM25（`tool_search_tool_bm25_20251119`） | 初始约省 **~85%** | 仅限 Claude 生态，无法跨 Cursor / Codex CLI / Antigravity；不压缩 Layer 2 快照返回 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多档压缩 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖编译态扩展库；缺少针对 Layer 2 快照重播的离线账单尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | 守护进程 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削减（突破 40/128 工具上限） | 可借审批门控拦截 `browser_run_code_unsafe`，但个人跑 E2E 偏重；无 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离，支持单工具开关与描述覆盖 | 取决于人工工作区拆分粒度 | 适合用开关单独关掉 `browser_run_code_unsafe`，但需 Docker/DB 且工作区内不做按轮折叠；上游维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一层折叠；擅长压缩 `browser_network_requests` 类 JSON，但对纯 YAML 文本型 ARIA 树收益有限 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截断 + `token-autopsy` | Playwright 降 **93.6%**（`6,049 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截断会直接裁掉超长 `browser_snapshot` 尾部而非无损压缩 |

---

## 60 秒本地自测与场景选型建议

用一分钟确认你的 Playwright 会话究竟卡在多服务 Schema 税还是 Layer 2 快照重播：

```bash
# 1. 扫描本地 stdio 配置的冷启动 Schema 开销（0 联网）
uvx hardfence mcp-audit

# 2. 拆解过去 7 天会话账单，识别快照滚雪球与缓存失效
uvx hardfence autopsy --days 7

# 3. 将 Playwright 与同栈服务折叠为 387 tok/轮（随时可还原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 选型建议
1. **单独挂载 Playwright 跑短周期 E2E（总工具数 `<30`）**：可以保持直连减少发现轮次，但在提示词中强制要求优先用 `browser_find`、`browser_snapshot` 传 `depth`/`target`，并在截图与网络抓包时指定 `filename`。
2. **Playwright 与 `chrome-devtools`、`cua-driver`、`github` 或 `firecrawl` 并存**：使用 **`hardfence mcp-diet`**（Playwright 单项 `-93.6%`，5 服务工作站基准 `99,331 → 387` tok/轮 `-99.6%`）或 **`mcp-compressor`** 折叠全栈。
3. **团队需要硬性禁用或审批 `browser_run_code_unsafe`**：利用 **MetaMCP** 单工具开关直接关闭高危工具，或通过 **`mcpproxy-go`** 配置高危调用审批。
4. **纯 Claude Code 环境**：直接启用原生 **Anthropic Tool Search（`defer_loading: true`）**。

---

## 常见问答（FAQ）

### 1. `@playwright/mcp` 只有 25 个工具、6,049 Token，算不算小到可以不做 Schema 折叠？
如果你的配置里**只挂了** Playwright 且会话较短，`6,049` tok/轮的负担尚可接受，直连还能省掉一次发现调用。但只要同时挂载了其他重型研发工具——例如 `GitHub MCP`（`158` 工具 / `48,589` Token）或 [Firecrawl MCP](../tools/firecrawl.md)（`39` 工具 / `52,954` Token）——或者受到 Cursor 40 工具数限制，`mcp-diet` 把全栈压平到 `387` tok/轮（Playwright 单项 `-93.6%`）就能同时消除工具上限与冷启动前缀成本。

### 2. 为什么静态精简只能把 Playwright 压缩 `37.5%`（`6,049 → 3,782`），而 `mcp-diet` 能压掉 `93.6%`（`→ 387`）？
因为 Playwright 的 25 个工具 `description` 总计只有 `499` Token，删文案几乎榨不出水分；真正占体积的是全覆盖的 `annotations`（`716` Token）、`browser_fill_form` 的嵌套 `fields` 数组，以及 `browser_emulate_media` 中 5 个浅层 `anyOf` 可空枚举（静态精简仅降 `18.7%`，`369 → 300`）。只有按需发现折叠（`mcp_discover` + `mcp_invoke`）才能彻底把 Turn-1 上下文与这 25 个结构定义解耦，降至 `387` Token。

### 3. `browser_find`、`browser_snapshot` 和 `browser_take_screenshot`，哪个在 Layer 2 最省 Token？
`browser_find` 最省，它只按 `text` 或 `regex` 在无障碍树里做局部匹配；其次是带 `target` 与 `depth` 限制（且 `boxes: false`）的 `browser_snapshot`；如果不传 `filename` 落盘，全量 `browser_snapshot` 或直接内联回传图片的 `browser_take_screenshot` 会让后续对话消耗高出 10–50 倍。

### 4. Playwright E2E 会话应该把 `hardfence mcp-diet` 和 `Terse` 或 `filename` 落盘搭配使用吗？
优先开启 `@playwright/mcp` 原生的 `filename` 落盘参数（覆盖 `browser_snapshot`、`browser_take_screenshot`、`browser_network_requests`、`browser_console_messages` 等 8 个工具），因为写入磁盘文件的输出不占任何对话 Token。在此基础上部署 `hardfence mcp-diet`（`387` tok/轮 + `16KB` 异常大返回截断护栏）即可覆盖绝大部分开销；只有当你必须让模型直接内联读取大段 `browser_network_requests` JSON 列表时，才需要再叠加 `Terse`。

---

## 相关实测与延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Chrome DevTools MCP Token 消耗实测](../tools/chrome-devtools.md)（`33` 工具 = `9,165` tok/轮）
- [CUA Driver MCP Token 消耗实测](../tools/cua-driver.md)（`63` 工具 = `63,122` tok/轮）
- [Firecrawl MCP Token 消耗实测](../tools/firecrawl.md)（`39` 工具 = `52,954` tok/轮）
