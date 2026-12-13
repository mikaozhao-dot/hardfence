**语言：** [English](../../en/tools/cua-driver.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# CUA Driver MCP（`cua-driver`）Token 消耗实测：63 个工具 63,122 Token，以及客户端缓存为什么会隐藏 33.7% 的开销

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文对所有同类方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 与 Terse——均如实列出其架构原理、优势与适用边界，对 `hardfence` 自家短板（目前仅支持 `stdio`、无 Web UI 与远程 HTTP/OAuth 代理、依赖 Python `>=3.11`、超长响应采用 `16KB` / `16,384` 字节硬截断而非无损 JSON 压缩）也同样如实披露。文内所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

> **数据来源边界——本机实测（`local_measured`）**：本文全部指标来自**本机实测**（本地 stdio 实测 `cua-driver mcp`，`63` 个工具 = `63,122` 原始 Token；同时对照本机 Antigravity 客户端规范化缓存快照 `41,836` Token 解释口径差异），并统一使用 `hardfence` 确定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算。

---

## 核心结论与实测快照

`cua-driver` 是面向 macOS 原生桌面与 GUI 操控的计算机使用（Computer Use）MCP 服务，一次性注册了 **63 个工具**，覆盖应用与窗口生命周期、虚拟副屏（`agent_display`）、无障碍树读取、像素坐标点击/拖拽、光标特效、轨迹录制回放以及内置浏览器桥接。如此庞大的能力面带来了惊人的第一层冷启动账单：实时 `stdio` 探针测得 `cua-driver mcp` 的 `tools/list` 原始体量高达 **`63,122` tok/轮**（单工具平均 **`1,002` Token**）——超过了 `Firecrawl MCP`（`52,954` Token），更是 [Playwright MCP](../tools/playwright.md)（`6,049`）、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`9,165`）与 [Filesystem MCP](../tools/filesystem.md)（`16` 工具 = `5,769`）三者之和的近三倍。

仅 `get_window_state` 这 **1 个工具就重达 `3,995` Token**，比我们 5 服务常驻工作站基准（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合计 **`193` 工具 = `99,331` tok/轮 → 折叠后 `387` tok/轮，`-99.6%`**）中 `gbrain` 全部 `9` 个工具（`3,471` Token）还要贵。好消息是 `cua-driver` 超过 `55%` 的体积来自 `outputSchema`、长文档说明与元数据——接入 `hardfence mcp-diet` 折叠后，全套 63 个工具可一步压至 **`387` tok/轮（`-99.4%`）**。

| 指标项 | 实测数值 | 工程说明 |
|---|---:|---|
| **数据来源边界** | `本机实测` | 本地 stdio 实测 `cua-driver mcp`（`63` 个实时工具） |
| **注册工具数（`tools/list`）** | `63` | 覆盖原生窗口/无障碍树、键鼠输入、剪贴板、光标、内嵌浏览器与录制脚本 |
| **原始每轮 Schema 开销（实时 `stdio`）** | `63,122` tok/轮 | 完整协议输出，含 `outputSchema`、`annotations`、`risk` 与 `capabilities` |
| **Antigravity 客户端缓存快照** | `41,836` tok/轮 | 客户端剥离 `outputSchema` / `annotations` / `risk` / `capabilities`（少 `33.7%`） |
| **单工具平均体积** | `1,002` tok | 2A 组仅次于 `firecrawl`（`1,358`）的高密度重型工具集 |
| **精简后 Schema 体积** | `19,211` tok | **`-69.6%`**（`minify_tool_schema()` 剥离长说明与输出/元数据块） |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | **`-99.4%`**（固定 `mcp_discover` + `mcp_invoke` 微内核） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16,089` Token `outputSchema` + `15,323` Token `description` 长文案 |

---

## 实时探针 vs. 客户端缓存差异，及 `top_heavy_tools` 明细

### 为什么实时 `cua-driver mcp`（`63,122`）比 Antigravity 缓存（`41,836`）多出 2.1 万 Token？
很多开发者只翻看 IDE 本地缓存文件时会低估 `cua-driver` 的真实体积。把实时 `stdio` `tools/list` 与 Antigravity 缓存快照逐字段对比，可以精确算出这 `21,286` Token 的去向：

- **实时 `cua-driver mcp` 输出（`63,122` Token）**：保留完整 MCP 协议结构：
  - **`outputSchema`（`34/63` 个工具）**：`16,089` Token（占总体积 **`25.5%`**）
  - **`description` 长说明（`63/63` 个工具）**：`15,323` Token（占 **`24.3%`**）
  - **`annotations`（`63/63` 个工具）**：`1,728` Token（占 **`2.7%`**）
  - **`risk` 风险标记（`63/63` 个工具）**：`1,629` Token（占 **`2.6%`**）
  - **`capabilities` 能力描述（`63/63` 个工具）**：**`817` Token（占 `1.3%`）**
  - **`deprecated` 标记（`3/63` 个工具）+ JSON 键名封包与 `inputSchema`→`parameters` 规范化差异**：`142` Token（`0.2%`）+ `881` Token（`1.4%`，后两项合计 `1,023` Token）
- **Antigravity 客户端缓存（`41,836` Token）**：逐一核查全部 `63` 份缓存工具 JSON（如 `get_window_state.json`）可见，Antigravity 仅保存 `['name', 'description', 'parameters']`，在入库前剔除了 `outputSchema`、`annotations`、`risk`、`capabilities` 与 `deprecated`（精确累加 `16,089 + 1,728 + 1,629 + 817 + 142 + 881 = 21,286` Token，与 `63,122 - 41,836 = 21,286` 完全吻合）。因此直接透传 `tools/list` 的标准客户端每轮吞下全部 **`63,122` Token**，而即便经过 Antigravity 裁剪，每次冷启动依然要交 **`41,836` Token**。

### 体积前五的重型工具（`top_heavy_tools`）

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 核心膨胀成因 |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3,995` | `685` | `-82.9%` | `20` 个入参（`since`、`query`、`tree_format`、`include_screenshot`、`screenshot_out_file`、`max_depth`、`max_elements` 等）；`description` = `996` tok；`outputSchema` = `1,120` tok |
| 2 | `start_session` | `2,428` | `809` | `-66.7%` | `5` 个入参（`capture_scope`、`cursor_badge`、`cursor_motion`、`cursor_theme`、`session`）；长说明 + `outputSchema` = `593` tok |
| 3 | `drag` | `2,263` | `761` | `-66.4%` | `17` 个入参（`delivery_mode`、`ui_tree_revision`、`from_x/y`、`to_x/y`、`from_zoom`、`scope`、`post_action_wait`）；`description` = `542` tok；`outputSchema` = `606` tok |
| 4 | `click` | `2,218` | `704` | `-68.3%` | `18` 个入参（`element_token`、`capture_id`、`debug_image_out`、`delivery_mode`、`x`、`y`、`ui_tree_revision`）；`description` = `451` tok；`outputSchema` = `606` tok |
| 5 | `hotkey` | `2,179` | `579` | `-73.4%` | `12` 个入参；`description` = `656` tok；`outputSchema` = `606` tok |

除前五名外，`start_recording`（`1,175` Token 描述）和 `run_steps`（`1,145` Token 描述）也自带整页宏脚本语法手册。放眼全量 63 个工具（涵盖 `list_apps`、`list_windows`、`get_window_state`、`verify_state`、`launch_app`、`kill_app`、`agent_display`、`bring_to_front`、`set_window_frame`、`invoke_menu`、`click`/`drag`/`hotkey`/`scroll`、`clipboard_read/write`、5 个 `agent_cursor` 工具、11 个 `browser_*` 内嵌浏览器工具以及录制/宏会话工具），单做 `minify_tool_schema()` 虽然能砍掉 `69.6%`（`63,122 → 19,211` Token），但仍留有近两万 Token；只有折叠进 `mcp-diet` 才能降到 **`387` tok/轮（`-99.4%`）**。

---

## 两层成本机制：6.3 万冷启动重税 vs. 无障碍树与截图雪崩

### 第一层：单服务直接击穿 40 工具上限
`cua-driver` 自己就注册了 `63` 个工具，无需任何其他服务配合就能直接超出 Cursor 的 40 工具硬上限；其 `63,122` 原始 Token（即便按 Antigravity 缓存算也有 `41,836` Token）足以在 Turn 1 吃掉 200k 窗口的五分之一到三分之一。若它还和本地开发工具（如 [Filesystem MCP](../tools/filesystem.md) `16` 工具 / `5,769` Token）或类似我们 5 服务常驻工作站基准（`193` 工具 = `99,331` tok/轮）的环境并存，每等待一次超过 5 分钟的桌面任务或派发子代理，都会触发一次天价缓存重建。

### 第二层：`tools/call` 无障碍树与 Base64 截图滚雪球
桌面 GUI 自动化是高频“观察 → 操作 → 再观察”循环，**Layer 2 返回膨胀**的杀伤力极强：
- **全量树与双格式翻倍**：调用 `get_window_state` 时若传入 `full_output: true`（最多吐出 `2,000` 个 UI 节点）或 `tree_format: "both"`（同时返回 Markdown 树与完整 JSON 节点数组），单步即可制造数万 Token 的上下文增量；不带过滤调用 `list_windows` / `get_desktop_state` 也会拉回后台所有无关窗口。
- **内联 Base64 截图炸弹**：若开启 `include_screenshot: true` 却未指定 `screenshot_out_file`，高分辨率 PNG 会以 Base64 或多模态图像块形式永久留在历史消息里反复计费。

**`cua-driver` 内置的 Layer 2 防爆设计：** `cua-driver` 在 `get_window_state` 参数层已经提供了非常专业的节流手段——默认 **`tree_format: "markdown"`**、`max_elements: 250`、`max_depth: 25` 与 **`include_screenshot: false`**；支持 **`since: "latest"`**（或快照 ID）做增量 UI 差异比对，避免每点击一次就重传整棵窗口树；支持 **`query`** 子串过滤精准提取目标控件；并支持 **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` 把截图写到磁盘，彻底绕开聊天上下文。

---

## 6 套 MCP 省 Token 方案公平对比

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 `cua-driver` 的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 服务端正则 / BM25（`tool_search_tool_bm25_20251119`） | 初始约省 **~85%** | 仅限 Claude 生态，无法覆盖 Codex CLI / Cursor / Antigravity 桌面代理；不管理 Layer 2 树差异 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多档压缩 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖编译态扩展库；`--shrinkfit` 可兜底 >2 万字符树输出，但缺少离线 `token-autopsy` 缓存诊断 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | 守护进程 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削减（突破 40/128 工具上限） | 适合对 `kill_app` / `run_script` 等高危桌面动作设审批门禁，但个人本地跑偏重；无 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离服务，支持单工具开关与描述覆盖 | 取决于人工工作区拆分粒度 | 能把 `cua-driver` 从日常写代码工作区隔离开，但进入桌面操控工作区后 63 个工具仍全量注入；上游维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一层折叠（`63,122` Token 冷启动税纹丝不动）；需叠加第一层工具，仅在返回 JSON 元素数组时优势明显 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截断 + `token-autopsy` | `cua-driver` 降 **99.4%**（`63,122 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截断会裁掉超长无障碍树，需配合 `since: "latest"` / `query` |

---

## 60 秒本地自测与场景选型建议

一分钟查清你本机的 `cua-driver` 究竟交了 `63,122` 还是 `41,836` Token，以及是否存在 Layer 2 树膨胀：

```bash
# 1. 实测本地 stdio 配置的真实冷启动体积（0 联网）
uvx hardfence mcp-audit

# 2. 审计过去 7 天的会话重播与缓存雪崩来源
uvx hardfence autopsy --days 7

# 3. 将 cua-driver 的 63 个工具折叠至 387 tok/轮（随时可还原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 选型建议
1. **纯网页任务（不涉及原生 macOS Finder、达芬奇或系统弹窗）**：直接改用 [Playwright MCP](../tools/playwright.md)（`25` 工具 / `6,049` Token）或 [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` 工具 / `9,165` Token），初始体量直降 `85%–90%`。
2. **在 Cursor / Codex CLI / Antigravity / Claude Code 中操控原生桌面软件**：务必用 **`hardfence mcp-diet`**（`63,122 → 387` tok/轮，**`-99.4%`**）或 **`mcp-compressor`** 折叠 `cua-driver mcp`，并在调用规则里写死 `since: "latest"`、`query`、`tree_format: "markdown"` 与 `screenshot_out_file`。
3. **仅使用 Claude Code**：直接启用原生 **Anthropic Tool Search（`defer_loading: true`）**。
4. **多人环境需对 `kill_app` / `run_script` 做权限审批隔离**：使用 **`mcpproxy-go`**（`call_tool_destructive` 门禁）或 **MetaMCP** 单工具开关。

---

## 常见问答（FAQ）

### 1. 为什么实时 `cua-driver mcp` 测出 63,122 原始 Token，而 Antigravity 缓存快照只有 41,836 Token？
因为实时 `cua-driver mcp` 的 `tools/list` 返回了完整协议字段，其中 `34/63` 个工具带的 `outputSchema` 占 `16,089` Token、`63/63` 个工具带的 `annotations` 占 `1,728` Token、`risk` 占 `1,629` Token、`capabilities` 占 `817` Token、`deprecated`（`3/63` 个工具）占 `142` Token，外加 JSON 键名封包与 `inputSchema`→`parameters` 规范化带来的 `881` Token 差异（后两项合计 `1,023` Token，总差额 `21,286` Token）。Antigravity 在本地缓存标准化时会剔除这些扩展字段，只留 `name`、`description` 和 `parameters`（`41,836` Token）；但普通透传 `stdio` 客户端每轮会完整吃下全部 `63,122` Token。

### 2. 为什么单单一个 `get_window_state` 就要 3,995 Token？`hardfence mcp-diet` 对 `cua-driver` 能省多少？
`get_window_state` 集齐了 `20` 个复杂入参（`since`、`query`、`tree_format`、`screenshot_out_file`、`max_depth`、`max_elements` 等）、`996` Token 的详尽操作说明与 `1,120` Token 的 `outputSchema`——单工具体积就超过了 `gbrain` 全部 `9` 个工具之和（`3,471` Token）。通过 `hardfence mcp-diet` 折叠后，全套 63 个工具统一缩为 `387` tok/轮，降幅达 **`-99.4%`**。

### 3. `since: "latest"`、`query` 和 `screenshot_out_file` 如何阻止原生 GUI 自动化中的 Layer 2 上下文爆炸？
`since: "latest"` 让 `get_window_state` 只回传上次快照之后的增量变化元素，避免每次点击重传 250+ 节点；`query` 按关键字在服务端预过滤控件树；`screenshot_out_file`（配合 `include_screenshot: false` 按需截屏）把视觉校验图片落盘，避免 Base64 图像数据进入历史消息反复计费。

### 4. 什么时候应该用 `playwright`（`6,049` tok）或 `chrome-devtools`（`9,165` tok）替代 `cua-driver`（`63,122` tok）？
只要操作对象局限在浏览器页面内部（DOM 表单回归、CSS/网络/控制台调试），优先选用 [Playwright MCP](../tools/playwright.md) 或 [Chrome DevTools MCP](../tools/chrome-devtools.md)，它们冷启动低 `85%–90%` 且无需抢占系统焦点；只有当任务涉及原生 macOS 应用、系统文件对话框或跨桌面软件串联时，才需要请出 `cua-driver`。

---

## 相关实测与延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token 消耗实测](../tools/playwright.md)（`25` 工具 = `6,049` tok/轮）
- [Chrome DevTools MCP Token 消耗实测](../tools/chrome-devtools.md)（`33` 工具 = `9,165` tok/轮）
- [Filesystem MCP Token 消耗实测](../tools/filesystem.md)（`16` 工具 = `5,769` tok/轮）
