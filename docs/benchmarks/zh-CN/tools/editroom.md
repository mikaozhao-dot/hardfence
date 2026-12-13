# EditRoom MCP Token 消耗实测：44 个工具、扁平宽参数膨胀与 95.4% 折叠实测

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/editroom.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [视频与创作类 MCP 横评](../roundups/video-mcp-token-benchmark.md) | [评测索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 开源，PyPI：`hardfence v1.1.3`，Official MCP Registry：[`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。为了保证这篇评测真正能帮到视频剪辑与 AI 工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（如仅支持本地 `stdio`、依赖 Python 3.11+、超 `16KB` 硬截断而非无损编码），并提供完全离线、0 联网的本地 CLI 复现审计命令（`uvx hardfence mcp-audit`）。

单看表面，**EditRoom MCP** 比动辄上千 Token/工具的达芬奇（DaVinci Resolve MCP）清爽得多：平均描述仅 167 字符，工作站缓存 Schema 里也不含 `$schema`、`title`、`outputSchema` 或 `annotations` 元数据噪声。但本机实测显示，它的 **44 个工具每轮仍固定消耗 8,502 Token**——更反直觉的是，静态 Schema 精简对它**只能压掉 20.1%（仍剩 6,792 Token）**。

为什么写法如此克制的非编 MCP 却精简不动？原因在于 EditRoom 把剪辑能力拆成 44 个独立工具，且核心接口带极宽的扁平参数面（仅 `set_transform` 就平铺 24 个字段），同时在日常生产中常与其他重型创意 MCP 并行常驻。理清这层结构及 `get_project`、`get_transcript(words=true)` 等第二层载荷膨胀，就能理解为什么按需 BM25 折叠比静态删描述更有效。

---

## 数据来源边界与核心实测指标

| 指标维度 | 实测数值 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源标注** | **本机实测**（`local_measured`） | 基于本地工作站 MCP 工具定义直接测算 |
| **证据引用** | `Antigravity workstation MCP cache (~/.gemini/antigravity/mcp/editroom/*.json, 44 cached tool definitions)` | 统一公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **暴露工具总数** | **44 个** | 覆盖媒体库、时间轴、变换/特效/调色/字幕、工程与导出 |
| **原始 Schema 固定税（第一层）** | **8,502 tok/轮** | 每轮会话前缀必缴 |
| **单工具平均体积** | **193 tok/工具** | 单体看似不大，但 44 个工具叠加成规模膨胀 |
| **静态精简后体积** | **6,792 tok/轮**（`-20.1%`） | 仅省 1,710 Token，宽平参数骨架无法被静态压扁 |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮**（`-95.4%`） | 固定收敛为 `mcp_discover` + `mcp_invoke` 双微内核 |
| **膨胀诊断标签** | `Verbose prose`、`Deep schemas`、`Tool sprawl` | 宽平参数面与 44 工具蔓延为主因 |

### 工作站 5 服务常驻基线中的位置

真实视频工作流中 EditRoom 极少单独运行。在日常 macOS 视频工作站上，它与其他 4 个服务共同构成 5 服务常驻管线：

| MCP Server | 工作站职责 | 工具数 | 原始 Schema 开销 | 单工具均值 |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 达芬奇时间轴、调色节点、媒体池与交付 | 37 | 39,780 tok/轮 | 1,075 tok |
| `libtv` | 分镜生成、节点画布与异步视频资产 | 70 | 38,413 tok/轮 | 549 tok |
| `chrome-devtools` | 浏览器调试、DOM/CSS 检查与发布后台 | 33 | 9,165 tok/轮 | 278 tok |
| **`editroom`** | **轻量非编组装、语音字幕、混音与导出** | **44** | **8,502 tok/轮** | **193 tok** |
| `gbrain` | 团队知识库与脚本记忆检索 | 9 | 3,471 tok/轮 | 386 tok |
| **5 项常驻合计** | **日常视频工作站默认基线** | **193** | **99,331 tok/轮** | **515 tok** |
| **折叠后（`hardfence mcp-diet`）** | **跨 5 个 Server 统一双入口微内核** | **2** | **387 tok/轮** | **-99.6%** |

若再同时打开本机 `comfy-mcp`（锁定基线 **39 个工具 ≈ 19,341 tok/轮**；本机 `comfy_mcp` v0.10.0 实时探测为 `17,510` 原始 Token），6 服务总计达到 **232 个工具、118,672 tok/轮（>118,000）**，在首句指令发出前就已占满大半上下文。

---

## 架构拆解：44 个工具分布与 `-20.1%` 精简瓶颈

`editroom` 的 44 个工具清晰分为四层：

1. **媒体库检索与 AI 看片（8 个）：** `import_media`、`download_media`、`list_media`、`analyze_media`、`look_at_media`、`note_media`、`search_media`、`get_transcript`。
2. **时间轴与片段操作（13 个）：** `add_clip`、`add_solid`、`add_title`、`add_track`、`delete_clips`、`detach_audio`、`duplicate_clip`、`freeze_frame`、`move_clip`、`reverse_clip`、`split_clip`、`trim_clip`、`auto_edit`。
3. **变换、特效、调色、音频与字幕（12 个）：** `list_looks`、`set_audio`、`set_captions`、`set_effects`、`set_grade`、`set_solid_color`、`set_speed`、`set_speed_ramp`、`set_title_style`、`set_transform`、`set_transition`、`set_track`。
4. **工程、序列、标记、回放与导出（11 个）：** `get_project`、`save_project`、`history`、`set_sequence`、`set_in_out`、`set_marker`、`delete_markers`、`playback`、`get_frame`、`export`、`export_status`。

不同于 [`davinci-resolve`](../tools/davinci-resolve.md) 把 55+ 个动作塞进 `{action, params}` 多路复用器，EditRoom 为每个动作单独建工具并平铺字段。这让定义本身不含 Pydantic `title`、`outputSchema` 或 `annotations` 垃圾，但也使静态精简触及硬底线——宽平参数骨架（`set_transform` 24 字段、`set_title_style` 16 字段、`export` 12 字段、`set_grade` 12 字段）无法靠删描述消除。

### EditRoom MCP 最重 Top 5 工具拆账

| 排名 | 工具名称 | 原始 | 精简后 | 降幅 | Schema 参数与膨胀成因 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1,109** | **862** | -22.3% | **24 个扁平参数**（`clip_id`、`focus_x/y`、`from_focus_x/y`、`reset`、`scale`、`x/x_from/x_move/x_seconds/x_smooth/x_start`、`y/y_from/y_move/y_seconds/y_smooth/y_start`、`zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`）+ 3 组 `["in","in_out","out","off"]` 枚举 |
| 2 | `set_effects` | **727** | **251** | -65.5% | **6 个参数**（`clip_id` + 5 个无子结构类型的 `object`：`green_screen`、`hue_saturation`、`levels`、`mask`、`voice_isolation`）；子键与范围全写在描述文本（`desc_len=931`）里 |
| 3 | `export` | **520** | **408** | -21.5% | **12 个参数**（`codec`、`format`、`height`、`include_audio`、`loudness`、`name`、`quality`、`range_only`、`reframe_x/y`、`shape`、`wait`）+ 4 组枚举 + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38.0% | **7 个参数**（`clip_ids`、`edit`、`hidden`、`highlight`、`position`、`remove`、`size`）；`edit` 为 `{at, text}` 对象数组（Schema 深度 `3`） |
| 5 | `set_title_style` | **488** | **465** | -4.7% | **16 个参数**（`bold`、`clip_id`、`color`、`font`、`outline*`、`shadow*`、`size`、`text`、`x`、`y`），`desc_len=58`——纯参数骨架 |

注意 `set_effects` 的精简假象：它从 `727` 降到 `251` **靠的是把 `green_screen.threshold`、`levels.midtones`、`mask.corners`、`voice_isolation.amount` 等写在描述里的子键规范一并裁掉**，极易造成模型传参出错。`hardfence mcp-diet` 则在平时把全部 44 个工具压至 **387 tok/轮（`-95.4%`）**，仅在调特效时通过 `mcp_discover` 返回未截断的完整参数定义。

---

## 两层成本机制拆解：第一层缓存雪崩 vs 第二层媒体载荷

### 第一层：冷启动 `tools/list` 与缓存失效
EditRoom 单独为 `8,502 tok/轮`，但叠加进 5 服务栈后共同构成 `99,331` Token 首轮地基。此外 `export(wait=true)` 最长阻塞约 4 分钟，`analyze_media`、`get_transcript` 和 `voice_isolation` 在 Mac 后台运行。只要审片或等待转写超过 **5 分钟 Prompt Cache TTL**，下一句微调就会触发全量前缀缓存失效重算。

### 第二层：`tools/call` 返回体滚雪球风险
- **`get_project`**：一次性导出全序列规格及**每条轨道上的每个片段**，多轨工程每核对一次就会在上下文重复重播海量 JSON。
- **`get_transcript(words=true)`**：返回整段素材的**逐字起止时间戳**；日常剪辑保持 `words=false` 或先用 `search_media` 定位更省流。
- **`list_media`**：倒出库内全量元数据与 `notes`。
- **`look_at_media` 与 `get_frame`**：分别返回最多 **12 帧网格图**与 640px 播放头帧图，高频抽检会推高多模态历史账单。
- **`set_captions` 与 `analyze_media`**：返回全量字幕列表或打分片段与节拍数组。

---

## 6 款主流 MCP 省 Token 方案公平对比

| 方案名称 | 治理层级与传输 | 实测 / 公开节省幅度 | 核心优势 | 真实局限与适用边界 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一层（`managed-api`、`mcp_toolset`） | 初始省约 **85%**（Anthropic 工程基准） | 0 本地代理；原生守护缓存边界；提升选型准确率 | 仅限 Anthropic API 与 Claude Code（Cursor/Codex/Antigravity 不可用）；仍传输全量定义；无第二层截断 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`） | 第一层（`stdio`、`streamable-http`、`sse` + OAuth） | 初始省 **70%–97%**；可选 `--shrinkfit`（>2 万字符） | Rust 核心（`Apache-2.0`）+ Python/TS 绑定；支持 HTTP/SSE/OAuth；可恢复 `--shrinkfit` | 依赖编译型 Rust/PyO3/napi-rs 二进制；无离线账单与缓存雪崩尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全（`stdio`、`streamable-http`、`sse`） | BM25 top-K 大幅降首轮（突破 40/128 工具上限） | Go 单二进制 + Web UI；TPA 投毒隔离与 SARIF 扫描 | 常驻守护进程与审批流对单机个人剪辑偏重；不做第二层 JSON 无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层隔离（`stdio`、`streamable-http`、`sse`） | 取决于人工拆分 Workspace 粒度 | Docker/Node.js + Web GUI 隔离工作区与单工具开关 | 需 Docker + 数据库；工作区内不做每轮 BM25 折叠；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)**（`v0.52.2`） | 第二层（`stdio`，Python） | GitHub 载荷省 **59.1%**；冗余 JSON 省 **40%–80%+**；MCP 结果降 **22.6%** | 无损结构化序列化（`__terse_dict__`、`__terse_table__`）；可叠加在折叠代理下 | **不压缩第一层 `tools/list` Schema**；有一次性引导开销；需叠加折叠代理才省首轮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`v1.1.3`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计（`stdio`，Python `>=3.11`） | EditRoom（44 工具）降 **95.4%**（`8,502 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | 纯 Python 标准库（0 依赖、AST 审计 0 联网）；`<0.2ms` BM25 折叠；离线 `mcp-audit` 与 `token-autopsy` | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；Python `>=3.11`；超 `16KB`（`16,384 B`）硬截断而非 Terse 式无损编码 |

---

## 场景选型决策表与 60 秒 CLI 自测

| 你的真实场景 | 推荐方案 | 原因 |
| :--- | :--- | :--- |
| **只用 Claude Code / Anthropic API** | **Anthropic Tool Search（`defer_loading`）** | 零中间件原生省约 85% |
| **混用 Cursor / Claude / Codex，追求零依赖本地折叠** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | EditRoom（44 工具）`8,502 → 387`（`-95.4%`），5 服务栈 `99,331 → 387`（`-99.6%`） |
| **EditRoom 混接远程 HTTP / OAuth MCP** | **Atlassian Labs `mcp-compressor`** | 原生支持 Streamable HTTP、SSE、OAuth 与 `--shrinkfit` |
| **挂载第三方未知创意插件，重视投毒隔离** | **`mcpproxy-go`** | BM25 按需召回 + TPA 隔离与 SARIF 扫描 |
| **长会话频繁调用 `get_project` / `get_transcript`** | **第一层折叠代理 + `Terse`** | 折叠压平首轮，Terse 再将重复 JSON 压缩 40–80%+ |

三条纯离线命令（0 联网）即可测出本地账单并开启折叠：

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 高频问答 FAQ

### 1. 为什么静态精简只能把 EditRoom MCP 压掉 20.1%？
EditRoom 原本没有 `$schema`、`title`、`outputSchema` 或 `annotations` 噪声，且描述很短（平均 167.1 字符）。它的 `8,502` Token 主要落在 `set_transform`（24 属性 / 精简后 `862`）和 `set_title_style`（16 属性 / `465`）等宽平参数面上，必须靠 BM25 折叠（`8,502 → 387`，`-95.4%`）才能移出首轮。

### 2. 用 `hardfence mcp-diet` 折叠后，会丢失 `set_effects` 子参数说明吗？
不会。静态截断把 `set_effects` 压成 `251` Token 时会丢掉描述里的 `green_screen`、`hue_saturation`、`levels`、`mask`、`voice_isolation` 子键说明；而 `mcp_discover` 会在需要调特效时按需返回完整未截断 Schema。

### 3. EditRoom 哪些调用最容易在第二层造成上下文滚雪球？
`get_project`（全序列与所有片段）、`get_transcript(words=true)`（逐字时间戳）、`list_media`（全库元数据与笔记）、`look_at_media`（最多 12 帧网格图）以及 `get_frame`（640px 帧图）。默认保持 `words=false` 并优先 `search_media` 最省流。

### 4. EditRoom 在多服务视频工作站里占多少比例？
单算 EditRoom 为 `44` 工具 `8,502 tok/轮`（均 `193 tok`）；在 5 服务工作站基线中与 `davinci-resolve`（`39,780`）、`libtv`（`38,413`）、`chrome-devtools`（`9,165`）、`gbrain`（`3,471`）共同组成 **193 工具 = 99,331 tok/轮**，折叠后降为 **387 tok/轮（-99.6%）**。

### 5. `Terse` 可以和 `hardfence mcp-diet` 叠加用在 EditRoom 上吗？
可以。`mcp-diet` 治理第一层（`tools/list`），`Terse` 治理第二层（16KB–50KB 内重复 JSON 的无损压缩），两者正交叠加可同时压住首轮税与历史重播税。

---

## 相关评测延伸
- [50 个 MCP 工具 Token 消耗实测总表](../roundups/50-mcp-token-benchmark.md)
- [视频与创作类 MCP 省 Token 深度横评](../roundups/video-mcp-token-benchmark.md)
- [DaVinci Resolve MCP Token 消耗实测](../tools/davinci-resolve.md)
- [剪映 / CapCut MCP Token 消耗评测](../tools/jianying-capcut.md)
- [Final Cut Pro MCP Token 消耗实测](../tools/final-cut-pro.md)
- [全部评测索引](../index.md)
