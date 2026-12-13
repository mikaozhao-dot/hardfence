[English](../../en/tools/after-effects.md) | [视频与创作类横评](../roundups/video-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [评测索引](../index.md)

# Adobe After Effects MCP Token 实测：57 个工具、22,250 Token，以及为什么贝塞尔关键帧 Schema 压不动？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 开源协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，[GitHub](https://github.com/mikaozhao-dot/hardfence)）。本文数据均源自可复现的本地 `tools/list` 实测抓包；文内如实说明 `hardfence` 的真实局限（仅支持 `stdio`、需 Python >=3.11、无 Web UI 与远程 HTTP/OAuth 代理、对超长响应采用 `16KB` 硬截断而非无损 JSON 压缩），并对全部 6 类竞品做基于工程事实的公平对比。

通过 MCP（Model Context Protocol）让 AI 直接操控 **Adobe After Effects**，可以把创建合成、驱动数据绑定模板、调节关键帧缓动曲线以及启动后台 `aerender` 渲染串成自动化管线。然而 AE 的参数结构复杂度极高：即便只有 57 个工具，`after-effects-mcp@1.13.0` 每轮也要吃掉 **22,250 Token**，而且单纯删减描述文本几乎省不下多少空间。

**数据来源边界**：**本机实测** —— 通过本地 `stdio` 探针（`mcp_probe.probe_server` 实跑 `npx -y after-effects-mcp@1.13.0`）采集完整 `tools/list` Schema，并严格沿用 `hardfence` 确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 测算。

---

## 核心实测指标与工作站基线背景

| 指标项 | 实测数值 | 说明与边界 |
| :--- | :---: | :--- |
| **数据来源标注** | **本机实测** | 本地 `stdio` 真实进程 `tools/list` 抓取 |
| **取证命令 (`evidence_ref`)** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`） |
| **注册工具数** | **57 个** | 注：GitHub 高星仓库 `Dakkshin/after-effects-mcp`（1,003★）在 `src/index.ts` 中注册 **13** 个 `server.tool()` |
| **原始 Schema 开销 / 轮** | **22,250 tok/轮** | 超过 Cursor 40 工具上限，单项目即成重负载 |
| **单工具平均体积** | **390 tok** | 缓动曲线、音频波形与数据绑定结构偏重 |
| **精简压缩后 (`minified`)** | **16,355 tok**（−26.5%） | 剥离说明后，`keyframeOptions` 骨架仍占 1.6 万+ |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | 收敛为 `mcp_discover` + `mcp_invoke` 双工具微内核 |
| **首层冷启动降幅** | **98.3%** | `22,250 → 387` tok/轮 |
| **膨胀诊断标签** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 重复嵌套的 `keyframeOptions` 联合类型与枚举约束 |

在日常动效工作站中，AE 往往与多款软件并发挂载。以我们的 5 项常驻基准为例：`davinci-resolve`（37 工具 = `39,780` tok/轮）、`libtv`（70 工具 = `38,413` tok/轮）、`chrome-devtools`（33 工具 = `9,165` tok/轮）、`editroom`（44 工具 = `8,502` tok/轮）与 `gbrain`（9 工具 = `3,471` tok/轮），**5 项合计 193 个工具 = 99,331 tok/轮**，经 `hardfence mcp-diet` 折叠后仅 **387 tok/轮（-99.6%）**。若再并入 `comfy-mcp`（**39 个工具 ≈ 19,341 tok/轮**，本地 `v0.10.0` 实测 `17,510`）与 `after-effects`（`+22,250` tok/轮），冷启动底盘将直接越过 **14 万 Token/轮**。

---

## 深度架构剖析：为什么 `22,250 → 16,355` 撞上了精简天花板？

拆解抓取到的 3,024 行 `after-effects-mcp@1.13.0` Schema 快照，可以清晰看到它在桥接 AE 引擎时的工程取舍，以及为什么“去描述文本”策略在这里效果有限：

1. **CEP Bridge 面板 + 共享桥接目录 + `aerender` 无头队列**：
   - `check-bridge` 负责校验 After Effects MCP Bridge 面板、AE 版本以及用于文件级 ExtendScript IPC 的共享桥接目录（shared bridge folder）。
   - `execute-script` 会在自动包裹 `app.beginUndoGroup` 的撤销组中执行任意 ExtendScript（`app`、`app.project`）；只读脚本则走 `run-script` 与 `get-results`。
   - 为避免卡死交互界面，该服务刻意区分了两条渲染路径：`start-render` 会阻塞 AE 主界面直到渲染队列跑完；而 `render-aerender` 默认先保存工程（`saveFirst: true`），再拉起独立的无头 `aerender` 后台进程，并由 `render-status` 按 PID 追踪日志。
2. **`keyframeOptions` 结构化骨架死扛精简压缩（整体仅降 26.5%，关键帧工具不到 15%）**：
   - 以 `set-effect-property`（`1,303` 原始 → `1,115` 精简，仅降 **14.4%**) 和 `set-effect-keyframe`（`1,261` 原始 → `1,074` 精简，仅降 **14.8%**) 为例，剥除所有 `description` 后仍保留了约 85% 的体积。
   - 根源在于其内置了完整的时间与空间贝塞尔 **`keyframeOptions`** Schema：`easyEase`、`easyEaseInfluence`（`0.1–100`）、`interpolationIn`/`interpolationOut`（`linear`/`bezier`/`hold`）、`temporalContinuous`、`temporalAutoBezier`、`roving`、`spatialTangentsIn`/`spatialTangentsOut`、`spatialContinuous`、`spatialAutoBezier`，以及用 **`anyOf`** 联合类型分别约束单值 `{speed, influence}` 与多维数组 `[{speed, influence}]` 的 `easeIn`/`easeOut`。这些属于 JSON Schema 校验语法本身，精简器无法在不破坏参数约束的前提下删掉。
   - 排名第一、第二的 `animate-to-audio`（`1,634` 原始 / `1,108` 精简）与 `animate-from-data`（`1,592` 原始 / `1,114` 精简）同样完整复制了这套 `keyframeOptions` 块，并叠加波形/数据归一化参数（`outputMin`、`outputMax`、`curve`: `linear`/`exponential`/`logarithmic`、`smoothingWindow`、`peakDecaySeconds`）。与 [Premiere Pro MCP](../tools/premiere-pro.md) 的静音检测类似，`analyze-audio-waveform` 与 `animate-to-audio` 仅原生直读 WAV，遇到 MP3/M4A/AAC 或视频音轨时会通过 `AE_FFMPEG_PATH` 调用本机 `ffmpeg`。
3. **500 行数据驱动模板与 RTL 自动排版**：
   - `populate-template`（`1,355` 原始 / `582` 精简）支持单次传入最多 `500` 行 `rows`，通过递归 `path` 数组向嵌套预合成（Precomposition）绑定 `text`、`footage` 或 `property`，并与 `create-text-layer`、`localize-comp`（`819` 原始）共用阿拉伯语/RTL 方向自动检测（`direction: auto|rtl|ltr`、`alignment`）。
4. **同名仓库口径差异（57 工具 vs 13 工具）**：
   - 社区搜索常看到的 GitHub 高星项目 `Dakkshin/after-effects-mcp`（1,003★）在 `src/index.ts` 中只定义了 **13** 个 `server.tool()`；而我们工作站实测的 npm 在线版本 `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`）则暴露了 **57** 个细粒度工具，以 4.4 倍工具覆盖面换来了每轮 `22,250` Token 的开销。

### `after-effects-mcp@1.13.0` 最耗费 Token 的 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 膨胀核心结构 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1,634** | **1,108** | −32.2% | 频段/平滑参数 + 完整嵌套 `keyframeOptions` |
| 2 | `animate-from-data` | **1,592** | **1,114** | −30.0% | 数据映射归一化参数 + `keyframeOptions` `anyOf` 分支 |
| 3 | `populate-template` | **1,355** | **582** | −57.0% | 嵌套预合成 `path` 绑定、500 行批量与 RTL 参数 |
| 4 | `set-effect-property` | **1,303** | **1,115** | **−14.4%** | 时间/空间贝塞尔 `keyframeOptions` 校验树 |
| 5 | `set-effect-keyframe` | **1,261** | **1,074** | **−14.8%** | 同款 `keyframeOptions` 骨架 + 效果 `matchName` 约束 |

---

## 两层成本解剖：第一层 Schema 税与第二层双料返回体膨胀

### 第一层：如何绕过 `16,355` Token 的精简硬壁垒？
既然纯文本精简最多把 AE 压到 `16,355` tok，只有 **按需发现折叠（Lazy Discovery）** 才能把首轮成本打下来。通过 `hardfence mcp-diet`，这 57 个工具在初始 `tools/list` 中只暴露 **387 Token** 的双工具微内核（`mcp_discover` + `mcp_invoke`，降幅 **−98.3%**）。仅当 AI 真正需要设置关键帧时，才通过 `mcp_discover` 按需拉取那一个工具的 `1,115` Token 精简 Schema，其余 56 个复杂 Schema 完全不占注意力窗口。

在 AE 工作流里，这种首层折叠尤为关键：**看一次内存预览（RAM Preview）或等一轮 `aerender` 出片，极易跨过 5 分钟 Prompt Caching 存活期。** 缓存一旦过期，未折叠的工作站会在你敲下一句「把缓动调柔和点」时，重新按全额输入或缓存写入计费。

### 第二层：JSON 列表 + 多模态图像双重膨胀
AE MCP 在运行期存在两条截然不同的返回体膨胀路径：
- **深层 DOM 与效果清单**：`list-available-effects` 的默认 `maxResults` 高达 `5000`（上限 `20,000`）；`list-project-items` 上限 `2,000`；`list-layer-effects` 支持 `includeProperties: true, maxDepth: 8`；`inspect-layer` 默认每项变换属性返回 `50` 个关键帧（上限 `500`）。
- **多模态帧图注入**：`see-frame`（默认 `maxWidth: 512`，设为 `0` 则回传最高 `4096` 原图）、`contact-sheet`（单次可拼最多 `64` 帧采样图）与 `match-reference`（并排对比图 + 差异图）会把图像载荷直接塞进会话历史，快速耗尽上下文。

---

## 6 款主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层级 | 客户端与传输支持 | 核心机制与实测节省 | 突出优势 | 真实短板与局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层（Schema） | 仅限 Claude API / Claude Code | 服务端正则/BM25 延迟加载；初始省约 **85%** | 零额外本地进程；原生维护 Claude 缓存前缀 | 锁定 Anthropic 生态，不适用于 Cursor/Codex/Antigravity；不处理 Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一层（Schema） | 通用（`stdio` / Streamable HTTP / SSE / OAuth） | Rust 核心（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`（>2万字符）；省 **70%–97%** | 原生兼容远程 HTTP/SSE/OAuth 与本地 `stdio`；压缩档位可调 | 依赖 Rust/PyO3/napi-rs 编译二进制；不含离线会话账单尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | 通用（`stdio` / HTTP / SSE） | Go 守护进程 + BM25（`retrieve_tools` 等）+ TPA 投毒隔离 | 兼顾工具投毒（TPA）隔离与 SARIF 扫描；突破 40/128 工具限制 | 常驻守护进程与 Web UI 对个人动效师略重；不做无损 JSON 返回压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层（工作区隔离） | 通用（`stdio` / HTTP / SSE） | Docker/Node.js + 数据库 + Web UI 工作区切换 | 直观分离“动效合成”与“代码开发”配置集 | 工作区内部不做自动单轮 BM25 折叠；上游仓库提示维护延迟 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二层（返回体）** | 通用 `stdio` 客户端 | 无损结构化编码（`__terse_dict__` + `__terse_table__`）；GitHub JSON 省 **59.1%**，冗余 JSON 省 **40%–80%+** | 无损压小 `list-available-effects` 与 `inspect-comp` 大数组；可与 Layer 1 串联 | **0%** 首层冷启动缩减；需叠加 Layer 1 折叠器才能压住冷启动税 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`1.1.3`，*作者项目*） | 第一层 + `16KB` 截断 + 审计 | 通用 `stdio` 客户端 | 纯 Python >=3.11 标准库 `<0.2ms` BM25（`387` tok/轮）+ `16KB`（`16,384 B`）硬截断 + `token-autopsy`；AE 降 **98.3%**（5 项基准降 **99.6%**） | 零外部依赖、AST 审计 0 联网；兼具折叠与缓存雪崩诊断 | **仅支持 `stdio`**（无 Web UI、无 HTTP/OAuth）；需 **Python >=3.11**；超长返回做硬截断而非 Terse 式无损结构编码 |

---

## 60 秒本地自测与选型建议

动手调优前，先用两步离线诊断摸清你的 AE MCP 消耗集中在冷启动还是运行期返回：

```bash
# 1. 保持 After Effects 与 Bridge 面板开启，本地扫描所有 MCP Schema 开销
uvx hardfence mcp-audit

# 2. 回溯近 7 天会话账单，定位缓存击穿与超大工具返回体
uvx hardfence autopsy --days 7
```

- **若 `mcp-audit` 确认 AE 占 `22,250` tok/轮**：将其接入 `hardfence mcp-diet`（`387` tok/轮）、`mcp-compressor`、`mcpproxy-go` 或 Claude `defer_loading: true`。
- **若 `autopsy` 显示频繁被图层树或效果列表撑爆**：在 Layer 1 代理下方串联 **Terse**，并将 `list-available-effects` 的 `maxResults` 控制在 `50`–`100`、调试关键帧时保持 `see-frame` 的 `maxWidth` 为 `512` 而非原生 4K（`0`）。

### 场景选型决策矩阵

| AE 自动化工作流场景 | 推荐配置 | 理由 |
| :--- | :--- | :--- |
| **纯 Claude Code + 轻量版 `Dakkshin` 13 工具服务** | Anthropic `defer_loading: true` | 官方原生延迟加载，无需引入本地代理 |
| **多软件动效工作站（`AE` + `PR` + 达芬奇 + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/轮） | 零依赖统一折叠全部 `stdio` 服务，并带 `16KB` 超长返回保险丝 |
| **重度 `populate-template` / `inspect-comp` 结构读取** | Layer 1 折叠代理 + **Terse** 串联 | 首层挡住 `keyframeOptions` 膨胀，二层无损压缩 JSON 列表 |
| **需要连接远程 HTTP/OAuth 服务或严格投毒隔离** | `mcp-compressor` 或 `mcpproxy-go` | 补齐远程传输认证与 TPA 安全隔离能力 |

---

## 常见问题 FAQ

### 1. 为什么单纯删减说明文字只能把 `after-effects-mcp@1.13.0` 压缩 26.5%（22,250 → 16,355）？
因为 `set-effect-property`（`1,303 → 1,115`，仅降 14.4%）和 `set-effect-keyframe`（`1,261 → 1,074`，仅降 14.8%）的重头在于结构化 `keyframeOptions` JSON Schema——包含 `anyOf` 单值/数组联合类型、空间切线、插值枚举与数值范围边界，这些字段不能靠精简描述文本消除。

### 2. 为什么网上有些文章写 AE MCP 只有 13 个工具，而这里实测是 57 个？
社区存在多个同名实现：GitHub 高星仓库 `Dakkshin/after-effects-mcp`（1,003★）在 `src/index.ts` 注册了 **13** 个 `server.tool()`；而本机实测的 npm 发行版 `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`）实际暴露了 **57** 个精细化工具（`22,250` 原始 Token）。

### 3. `hardfence` 的 `16KB` 硬截断会损坏 AE 效果列表或合成检查数据吗？
超过 `16,384` 字节的文本返回值会被截断并附带分页提示，防止一次失误的 `maxResults: 5000` 查询把整轮上下文打满。若确实需要完整读取大体积结构化 JSON，建议收窄查询范围或串联 **Terse** 做无损结构压缩。

### 4. 在自动化脚本里，应该优先用 `start-render` 还是 `render-aerender`？
长链路自动化推荐 `render-aerender`。`start-render` 会阻塞 AE 主界面直到队列结束；而 `render-aerender` 通过后台无头进程渲染已保存的 `.aep`，并结合 `render-status` 轮询 PID 日志，不会卡死 CEP Bridge 心跳。

---

## 相关评测与索引导航

- **总榜旗舰篇**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **所属分类横评**：[视频与创作类 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- **同分类后期工具评测**：[Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **中文总索引**：[简体中文评测索引](../index.md)
