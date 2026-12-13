[English](../../en/tools/final-cut-pro.md) | [视频与创作类横评](../roundups/video-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [评测索引](../index.md)

# Final Cut Pro MCP (`fcp-mcp-server`) Token 实测：为什么收拢到 15 个聚合工具，依然要烧 9,171 Token？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 开源协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，[GitHub](https://github.com/mikaozhao-dot/hardfence)）。下文数据全部来自可复现的本地 `tools/list` 探针抓包；文中明确交代 `hardfence` 的工程取舍（目前仅支持 `stdio`、需 Python >=3.11、无 Web UI 与远程 HTTP/OAuth 代理、对超长响应采用 `16KB` 硬截断而非无损 JSON 压缩），并对 6 套主流方案一视同仁地客观对比。

在 macOS 上，**Final Cut Pro MCP (`fcp-mcp-server`)** 避开了 Adobe 系列脆弱的 CEP 面板通信，转而采用在磁盘上直接读写 FCPXML 与 `.fcpxmld` 工程包的文件优先架构；同时，作者还刻意把数十项剪辑操作聚合成了区区 **15 个动作路由工具**。按直觉，15 个工具应该非常轻巧——但本地实测显示，它每轮依然吞掉 **9,171 原始 Token**（单工具均值 **611 tok**），且超过一半的体积都死死压在唯一一个工具身上。

**数据来源边界**：**本机实测** —— 通过本地 `stdio` 探针（`mcp_probe.probe_server` 实跑 `uvx fcp-mcp-server`）采集完整 `tools/list` Schema，并严格按 `hardfence` 确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算。

---

## 核心实测指标与工作站基线背景

| 指标项 | 实测数值 | 说明与边界 |
| :--- | :---: | :--- |
| **数据来源标注** | **本机实测** | 本地 `stdio` 真实进程 `tools/list` 抓取 |
| **取证命令 (`evidence_ref`)** | `uvx fcp-mcp-server` | `fcp-mcp-server` PyPI `stdio` 服务 |
| **注册工具数** | **15 个** | 粗粒度动作路由式聚合设计 |
| **原始 Schema 开销 / 轮** | **9,171 tok/轮** | 其中仅 `edit` 一项就占 **4,798** tok（52.3%） |
| **单工具平均体积** | **611 tok** | 单体均值甚至高于 `libtv`（549）与 `after-effects`（390） |
| **精简压缩后 (`minified`)** | **6,762 tok**（−26.3%） | `edit` 精简后仍高达 **4,596 tok**（仅降 4.2%） |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | 闲置轮次收敛为 `mcp_discover` + `mcp_invoke` |
| **首层冷启动降幅** | **95.8%** | `9,171 → 387` tok/轮 |
| **膨胀诊断标签** | `Verbose prose`, `Redundant enums` | `edit` 内部嵌套条件分支 `allOf` / `if-then` 校验树 |

如果单看 FCP 一个服务，`9,171` tok 似乎远温和于 [Premiere Pro MCP](../tools/premiere-pro.md)（`38,042`）或 [DaVinci Resolve MCP](../tools/davinci-resolve.md)（`39,780`）。但在真实工作站上，剪辑师通常还会并发挂载素材库、浏览器与生图管线。以我们的 5 项常驻基准为例：`davinci-resolve`（37 工具 = `39,780` tok/轮）、`libtv`（70 工具 = `38,413` tok/轮）、`chrome-devtools`（33 工具 = `9,165` tok/轮）、`editroom`（44 工具 = `8,502` tok/轮）与 `gbrain`（9 工具 = `3,471` tok/轮），**5 项合计 193 个工具 = 99,331 tok/轮**，经 `hardfence mcp-diet` 折叠后压至 **387 tok/轮（-99.6%）**。再叠加上 `comfy-mcp`（**39 个工具 ≈ 19,341 tok/轮**，本地 `v0.10.0` 实测 `17,510`）与 `fcp-mcp-server`（`+9,171` tok/轮），第一轮冷启动上下文就会突破 **12.78 万 Token**。

---

## 深度架构拆解：FCPXML 文件安全锁，以及为什么“工具聚合”救不了 `edit`？

逐行检查抓取到的 1,609 行 `fcp-mcp-server` Schema 快照，可以提炼出两条极具启发性的工程结论：

1. **FCPXML / `.fcpxmld` 文件优先引擎 + `expected_sha256` 乐观锁**：
   - 与 [Premiere Pro MCP](../tools/premiere-pro.md) 和 [After Effects MCP](../tools/after-effects.md) 依赖运行期 CEP/ExtendScript 注入不同，`fcp-mcp-server` 直接在磁盘读写 `.fcpxml` / `.fcpxmld` 工程文件，并设计了严密的防写坏机制：
     - **编号副本与可逆撤销**：每次写入都会生成一个新的带编号同级文件（从不原地覆写），并配套 `organize.undo` 日志（归档至 `undone/` 目录）以及可由 `FCP_MCP_INDEX=off` 开关的本地 SQLite 分析缓存（`index.db`）。
     - **哈希并发防漂移**：几乎所有接收 `filepath` 的操作都支持 **`expected_sha256`** 参数；每次写入结果与 `inspect.analyze_timeline` 都会回报当前文件 SHA-256，若磁盘工程被外部改动，后续调用会直接拒绝执行。
     - **安全回流 Final Cut Pro**：`deliver.push_to_fcp` 默认拒绝推送未经过渲染预览审核的剪辑（除非显式传 `confirm_unreviewed=true`）；`watch`（`watch_start`、`watch_status`、`watch_stop`、`watch_pull`）则持续监听 FCP 导出目录中的 `Cmd-E` XML 投递。
2. **为什么把接口收拢成 15 个路由工具，仍要烧掉 `9,171` Token（`edit` 独占 52.3%）？**
   - `fcp-mcp-server` 将全部功能压缩到了 15 个动作路由工具中（`inspect`、`diagnose`、`edit`、`mark`、`generate`、`transcript`、`deliver`、`preview`、`watch`、`index`、`scenes`、`organize`、`find`、`view`、`gen`）。
   - 然而，**仅 `edit` 这一个工具就占用了 `4,798` 原始 Token（精简后 `4,596` tok）**——独占整套服务器 **52.3%** 的体积，且精简压缩只削掉了微不足道的 **4.2%**！
   - **Schema 膨胀根因**：`edit` 在 `action.enum` 里复用 **27 个剪辑动作**，同时内嵌了一棵庞大的 Draft-07/2020-12 **`allOf` / `if-then` 条件校验树**，用来约束 `set_animation_curve`、`set_keyframes`、`delete_keyframes`、`batch_keyframes`、`set_speed_curve` 与 `reset_speed`。更致命的是，在 `set_keyframes` 和 `batch_keyframes` 两处内部，又各自**嵌套了包含 5 路独立 `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` 分支的 `allOf`**，重复写出完全一致的 `interp`/`curve`（`["linear"]`）和 `not` 互斥规则，再外加三次贝塞尔 `control_in`/`control_out`、有理数时间码正则（`^\d+(?:/[1-9]\d*)?s$`）与 `tolerance` 参数。这些 `allOf`/`if`/`then`/`not` 属于结构化校验关键字，去描述文本的精简器根本删不动（`4,798 → 4,596`）。
3. **多模态时间线视图、本地转录与按需生成门控**：
   - `view` 携带 MCP Apps 交互视图 URI（`_meta.ui.resourceUri: "ui://fcp/timeline"`），输出轨道、片段、标记、缓存词与胶片缩略图。
   - `preview` 支持生成 720p 内联代理（`burn_in`）、`phone` 布局联系表及剪辑点抽帧 `look`；`transcript` 提供本地转录以支持文本式剪辑与口癖词剔除；`scenes` 优先走 `PySceneDetect` 并支持 `ffmpeg` 兜底。
   - `gen` 实现了“先报价、再确认”的生成式补帧/扩画工作流（支持 `fal` 的 `kling-2.5`/`wan-2.5` 与 `gemini` 的 `veo-3.1`），受 `quote_id + confirm=true`、`FCP_MCP_GEN_MAX_USD`（默认 `$5`）预算上限及 `ffprobe` 校验保护。

### `fcp-mcp-server` 最耗费 Token 的 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 占全服务比例 | 核心膨胀来源 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4,798** | **4,596** | **52.3%** | 27 动作枚举 + 嵌套 `allOf`/`if-then` 关键帧与变速曲线校验树 |
| 2 | `inspect` | **587** | **442** | 6.4% | 15 个只读动作 + `list_keyframes`/`list_speed_points` 条件分支 |
| 3 | `gen` | **386** | **114** | 4.2% | 先报价后确认参数与 `fal`/`gemini` 模型说明文本 |
| 4 | `organize` | **363** | **124** | 4.0% | 工程包整理、`undo` 回滚与编号副本清理说明 |
| 5 | `find` | **331** | **113** | 3.6% | 跨片段与转录词检索过滤条件 |

---

## 两层成本解剖：第一层聚合反模式与第二层时间线载荷

### 第一层：“少工具≠低 Token”以及按需展开的真实代价
`fcp-mcp-server` 是一个经典反例：**仅仅把 100 个接口合并成 15 个路由工具，并不能自动消灭 Layer 1 Schema 膨胀**——如果其中一个路由（`edit`）把所有条件校验树塞进同一张 JSON Schema，单工具照样高达 `4,798` Token。

接入 `hardfence mcp-diet` 后，闲置轮次的冷启动开销可以从 **`9,171 → 387` tok/轮（降幅 −95.8%）**，在纯对话规划、字幕检索或同时挂着多台服务时省下近 8,800 tok/轮。**但这里必须交代一个诚实的运行期细节**：一旦 AI 需要修改时间线或关键帧并调用 `mcp_discover("edit")`，由于 `edit` 自身的 `allOf`/`if-then` 结构删不掉，那一轮按需发现仍会拿到 `edit` 的 **`4,596` Token 精简 Schema**。只有从服务端拆解 `edit` 的条件分支，才能进一步压低单次展开体积。

### 第二层：时间线视图、内联代理与转录数组
执行过程中，`view.view_timeline`（轨道 + 标记 + 词级转录 + 缩略图）、`inspect`（`list_clips`、`list_keyframes`）、`preview` 内联图像与 `transcript` 长词表会快速拉高历史消息长度。由于 `hardfence` 采用 `16KB`（`16,384` 字节）硬截断而非无损 JSON 编码，高频拉取大片段列表的流程更适合叠加 **Terse**。

---

## 6 款主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层级 | 客户端与传输支持 | 核心机制与实测节省 | 突出优势 | 真实短板与局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层（Schema） | 仅限 Claude API / Claude Code | 服务端正则/BM25 延迟加载；初始省约 **85%** | 零额外本地进程；原生维护 Claude 缓存前缀 | 绑定 Anthropic 生态，无法在 Cursor/Codex/Antigravity 生效；不压 Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一层（Schema） | 通用（`stdio` / Streamable HTTP / SSE / OAuth） | Rust 核心（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`（>2万字符）；省 **70%–97%** | 兼容远程 HTTP/SSE/OAuth 与本地 `stdio`；压缩档位可调 | 依赖 Rust/PyO3/napi-rs 编译组件；缺少离线会话账单尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | 通用（`stdio` / HTTP / SSE） | Go 守护进程 + BM25（`retrieve_tools` 等）+ TPA 投毒隔离 | 兼顾工具投毒（TPA）隔离与 SARIF 扫描；突破 40/128 工具限制 | 常驻守护进程与审批后台对个人 macOS FCP 剪辑师略重；不做无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层（工作区隔离） | 通用（`stdio` / HTTP / SSE） | Docker/Node.js + 数据库 + Web UI 工作区切换 | 可视化隔离“FCP 剪辑”与“日常编码”配置组 | 工作区内部不做单轮自动 BM25 折叠；上游仓库提示维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二层（返回体）** | 通用 `stdio` 客户端 | 无损紧凑编码（`__terse_dict__` + `__terse_table__`）；GitHub JSON 省 **59.1%**，冗余 JSON 省 **40%–80%+** | 无损压缩 `inspect.list_clips` 与 `transcript` 大数组；可叠加 Layer 1 工具 | **0%** 冷启动缩减（压不到 `edit` 的 `4,798` Schema）；需配合 Layer 1 折叠器 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`1.1.3`，*作者项目*） | 第一层 + `16KB` 截断 + 审计 | 通用 `stdio` 客户端 | 纯 Python >=3.11 标准库 `<0.2ms` BM25（`387` tok/轮）+ `16KB`（`16,384 B`）硬截断 + `token-autopsy`；FCP 降 **95.8%**（5 项基准降 **99.6%**） | 零外部依赖、AST 审计 0 联网；集折叠与缓存雪崩诊断于一体 | **仅支持 `stdio`**（无 Web UI、无 HTTP/OAuth）；需 **Python >=3.11**；超长返回做硬截断而非 Terse 式无损结构编码 |

---

## 60 秒本地自测与选型建议

先在 macOS 终端核查当前工作站配置下 FCP 与其他服务各自占了多少预算：

```bash
# 1. 本地只读扫描当前全部 MCP Schema 体积（0 联网）
uvx hardfence mcp-audit

# 2. 分析近 7 天会话账单，区分首层缓存失效与二层时间线返回膨胀
uvx hardfence autopsy --days 7
```

- **若 `mcp-audit` 显示 FCP（`9,171`）与达芬奇、AE 或浏览器工具叠在一起**：用 `hardfence mcp-diet`（`387` tok/轮）、`mcp-compressor` 或 `defer_loading` 统一折叠 `stdio` 入口。
- **若 `autopsy` 发现长工程频繁被 `inspect` / `transcript` JSON 撑爆**：在 Layer 1 代理下叠加 **Terse**，保持 `FCP_MCP_INDEX` 开启以利用本地缓存，并按片段路径与时间区间分页检查。

### 场景选型决策矩阵

| Final Cut Pro 工作流场景 | 推荐方案 | 理由 |
| :--- | :--- | :--- |
| **纯 Claude Code + 单挂 FCP** | Anthropic `defer_loading: true` | 零外部进程即可把 `edit` 延迟到真正剪辑时加载 |
| **macOS 多软件工作站（`FCP` + 达芬奇 + `AE` + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/轮） | 消除整机 `10万+` 冷启动底盘，且不占 FCP 内存 |
| **长篇纪录片反复读 `list_clips` 与转录稿** | Layer 1 折叠代理 + **Terse** 串联 | 同时管住冷启动 Schema 与高重复结构化 JSON 返回 |
| **团队混连远程 HTTP/OAuth 服务或需要投毒审计** | `mcp-compressor` 或 `mcpproxy-go` | 提供远程传输认证或 TPA 安全隔离 |

---

## 常见问题 FAQ

### 1. 为什么 `fcp-mcp-server` 只有 15 个工具，还要消耗 9,171 Token？
因为其中仅 **`edit` 一个工具就占了 4,798 原始 Token（全服务 52.3%）**——它把 27 个剪辑动作和复杂的 Draft-07/2020-12 `allOf` / `if-then` 关键帧与变速校验树全部塞进了同一份 Schema。

### 2. 为什么精简压缩对 `edit` 几乎无效（4,798 → 4,596，仅降 4.2%）？
精简压缩主要剔除 `description` 文本，而 `edit` 的体积几乎全部来自结构化 JSON Schema 关键字（`allOf`、`if`、`then`、`not`、有理数时间码正则以及 `set_keyframes`/`batch_keyframes` 内重复 5 遍的属性条件分支），这些无法在不破坏校验逻辑的情况下删除。

### 3. 运行 `uvx hardfence mcp-audit` 审计 `fcp-mcp-server` 时，必须打开 Final Cut Pro 吗？
不需要。不同于依赖 CEP 面板心跳的 Premiere Pro 或 After Effects 桥接，`fcp-mcp-server` 是直接操作 FCPXML / `.fcpxmld` 的文件优先服务，即使 FCP 图形界面关闭也能正常响应 `tools/list` 探测；后续再通过 `deliver.push_to_fcp` 或 `watch` 回流 FCP。

### 4. 用了 `hardfence mcp-diet` 后，真正调用 `edit` 时会发生什么？
在非编辑轮次，整套服务器的常驻开销只有 `387` Token；当模型确实需要剪辑或打关键帧并调用 `mcp_discover("edit")` 时，`mcp-diet` 会在当轮按需返回 `edit` 的 `4,596` Token 精简 Schema——既保证参数校验完整，又避免了每轮闲置时白白背负 `9,171` Token。

---

## 相关评测与索引导航

- **总榜旗舰篇**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **所属分类横评**：[视频与创作类 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- **同分类后期工具评测**：[DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **中文总索引**：[简体中文评测索引](../index.md)
