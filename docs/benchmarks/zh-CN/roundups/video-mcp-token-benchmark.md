[English](../../en/roundups/video-mcp-token-benchmark.md) | [索引目录](../index.md)

# 视频、三维与创意制作 MCP 实测横评（12 款工具）：为什么剪片几十分钟烧穿 Token？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 开源协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。为了确保这份评测真正帮到视频后期、三维引擎与 AI 工程团队，下文对所有对比方案均如实列出优势、一手仓库链接与适用边界，对 `hardfence` 自身的短板（目前仅支持本地 `stdio`、无 Web GUI、无远程 HTTP/OAuth 代理、硬性要求 Python `>=3.11`、仅做 `16KB` 硬截断而不做无损 JSON 重编码）也同样如实披露；所有本机实测数据均可通过 `uvx hardfence mcp-audit` 在零联网环境下离线复现。

用 Claude Code、Cursor、Codex CLI 或 Antigravity 通过 MCP（Model Context Protocol）直接驱动 **达芬奇（DaVinci Resolve）、Adobe Premiere Pro（PR）、After Effects（AE）、Final Cut Pro、ComfyUI、Unity、Unreal Engine 与 Blender**，正在成为自动化影视与动效管线的标配：一句话批量粗剪时间轴、自动套用调色节点、编写 AE 表达式与三维蓝图节点，再联动 ComfyUI 生成分镜素材。

但几乎所有把这套管线跑进真实生产的团队，都会在第一天撞上同一堵墙：**明明只剪了一条几分钟的短片，和 AI 交互二三十轮，API 账单或订阅额度就在几十分钟内彻底烧穿，甚至频繁触发上下文超限失忆。**

在全量《[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md)》中，视频、三维与创意制作类别共收录 **12 款主流 MCP Server**（其中 **9 款本机实测**、**3 款公开仓库实查估算**），累计注册 **686 个上游子工具**，原始冷启动 Schema 体积合计高达 **233,353 tok/轮**（深度精简后仍达 **123,668 minified tokens**）。本文基于真实音视频工作站数据，拆解视频 MCP 吞噬 Token 的两层机制，并对 **6 套主流 MCP 省 Token 方案** 进行客观横评。

---

## 一、数据来源边界与真实工作站拆账：11.8 万 Token 从何而来？

本文所有 Token 计数均采用 `hardfence` 确定性估算器 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`，按 UTF-8 字节与 JSON 结构标点计数），并严格区分 **本机实测**（本地 `stdio` 探针或工作站本地 MCP 缓存快照采集，共 9 款）与 **公开仓库实查估算**（锁定开源仓库 Commit 提取全部 Tool 定义，共 3 款）。

在真实视频生产工作站上运行 `uvx hardfence mcp-audit`，日常默认常驻挂载的 5 个核心 MCP Server 冷启动 Schema 账单如下：

| MCP Server | 职责场景 | 数据来源 | 注册工具数 | 每轮固定 Schema 开销 | 单工具均值 | Minified | 折叠后（`mcp-diet`） | 详评 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `davinci-resolve` | 达芬奇时间轴剪辑、媒体池与调色节点 | 本机实测 | 37 | **39,780 tok/轮** | 1,075 | 3,411 | 387 (-99.0%) | [davinci-resolve](../tools/davinci-resolve.md) |
| `libtv` | 分镜生成、角色资产与画布自动化 | 本机实测 | 70 | **38,413 tok/轮** | 549 | 23,787 | 387 (-99.0%) | [libtv](../tools/libtv.md) |
| `chrome-devtools` | 网页素材抓取与发布后台调试 | 本机实测 | 33 | **9,165 tok/轮** | 278 | 6,073 | 387 (-95.8%) | [chrome-devtools](../tools/chrome-devtools.md) |
| `editroom` | 非编剪辑辅助与轨道批处理 | 本机实测 | 44 | **8,502 tok/轮** | 193 | 6,792 | 387 (-95.4%) | [editroom](../tools/editroom.md) |
| `gbrain` | 团队知识库与脚本记忆检索 | 本机实测 | 9 | **3,471 tok/轮** | 386 | 3,095 | 387 (-88.9%) | [gbrain](../tools/gbrain.md) |
| **5 项常驻合计** | **日常默认常驻工作站管线** | **本机实测** | **193** | **99,331 tok/轮** | **515** | **43,158** | **387 (-99.6%)** | — |

如果此时再把本机用于生成动态素材的 [`comfy-mcp`](../tools/comfy-mcp.md)（**39 工具 ≈ 19,341 tok/轮**；注：本地 `comfy_mcp` v0.10.0 实时探针实测为 **17,510 raw tokens**）一并打开，**6 个服务合计 232 个工具 = 118,672 tok/轮**——你还没有向 AI 发出哪怕一个字的剪辑指令，每一轮对话的起跳底盘就已经超过了 **11.8 万 Token/轮**。

---

## 二、12 款视频、三维与创意 MCP 实测总表

扩展到整个视频、影视后期、游戏引擎与设计领域，12 款主流工具的实测与估算全貌如下（按原始 Token 降序排列）：

| 排名 | MCP 工具（单篇详评） | 数据来源 | 工具数 | 原始 tok/轮 | 均值/工具 | Minified | 折叠后 | 削减率 | 膨胀标签 | 最重子工具（Raw / Minified） | 模式与工程注记 |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- | :--- |
| 1 | [DaVinci Resolve MCP](../tools/davinci-resolve.md) | 本机实测 | 37 | **39,780** | 1,075 | 3,411 | 387 | 99.0% | 冗长描述、元数据噪声、工具泛滥 | `timeline` (6,142 / 96)、`resolve_control` (3,342 / 88)、`media_analysis` (3,036 / 94) | 极大量说明文本导致 Minified 可压至 3,411 |
| 2 | [LibTV MCP](../tools/libtv.md) | 本机实测 | 70 | **38,413** | 549 | 23,787 | 387 | 99.0% | 冗长描述、深层 Schema、冗余枚举 | `ask_followup_questions` (2,049 / 1,466)、`export_video` (1,994 / 1,306)、`update_node` (1,740 / 693) | 深层节点结构使 Minified 仍占 23,787 |
| 3 | [Adobe Premiere Pro MCP](../tools/premiere-pro.md) | 本机实测 | 283 | **38,042** | 134 | 29,280 | 387 | 99.0% | 深层 Schema、冗余枚举、元数据噪声 | `build_brand_spot_from_mogrt_and_assets` (1,272 / 873)、`assemble_product_spot` (1,140 / 732) | 实测 `PREMIERE_MCP_TOOLSET=full`（283 工具）；默认搜索模式仅 5 工具（839 raw tok） |
| 4 | [Unity MCP](../tools/unity.md) | 仓库提取 | 50 | **32,856** | 657 | 22,309 | 387 | 98.8% | 冗长描述、深层 Schema、冗余枚举 | `manage_physics` (2,332 / 2,162)、`manage_ui` (2,081 / 1,246)、`manage_graphics` (1,928 / 1,549) | `CoplayDev/unity-mcp` beta 分支 50 工具 |
| 5 | [Adobe After Effects MCP](../tools/after-effects.md) | 本机实测 | 57 | **22,250** | 390 | 16,355 | 387 | 98.3% | 冗长描述、深层 Schema、冗余枚举 | `animate-to-audio` (1,634 / 1,108)、`animate-from-data` (1,592 / 1,114)、`populate-template` (1,355 / 582) | 实测 `after-effects-mcp@1.13.0`；GitHub 热门版 `Dakkshin/after-effects-mcp` 注册 13 个工具 |
| 6 | [ComfyUI MCP](../tools/comfy-mcp.md) | 本机实测 | 39 | **19,341** | 496 | 3,909 | 387 | 98.0% | 冗长描述、深层 Schema、元数据噪声 | `search_templates` (867 / 153)、`nodes` (770 / 259)、`set_workflow_slot` (719 / 213) | 锁定基线 19,341 tok/轮（本地 `comfy_mcp` v0.10.0 实时探针 17,510 tok） |
| 7 | [Unreal Engine MCP](../tools/unreal-engine.md) | 仓库提取 | 43 | **11,588** | 269 | 6,193 | 387 | 96.7% | 冗长描述、工具泛滥 | `set_blueprint_variable_properties` (1,888 / 522)、`add_node` (1,277 / 201)、`set_node_property` (1,209 / 304) | `flopperam/unreal-engine-mcp` 高级蓝图/建模工具集 |
| 8 | [Final Cut Pro MCP](../tools/final-cut-pro.md) | 本机实测 | 15 | **9,171** | 611 | 6,762 | 387 | 95.8% | 冗长描述、冗余枚举 | `edit` (4,798 / 4,596)、`inspect` (587 / 442)、`gen` (386 / 114) | 实测 `fcp-mcp-server`；`edit` 单体大工具占 52.3% |
| 9 | [EditRoom MCP](../tools/editroom.md) | 本机实测 | 44 | **8,502** | 193 | 6,792 | 387 | 95.4% | 冗长描述、深层 Schema、工具泛滥 | `set_transform` (1,109 / 862)、`set_effects` (727 / 251)、`export` (520 / 408) | 工作站 5 项常驻基准成员 |
| 10 | [剪映 / CapCut MCP](../tools/jianying-capcut.md) | 仓库提取 | 20 | **6,718** | 336 | 2,347 | 387 | 94.2% | 冗长描述、深层 Schema | `add_text_segment` (1,434 / 182)、`add_video_segment` (937 / 194)、`add_video_keyframe` (522 / 102) | `hey-jian-wei/jianying-mcp` 草稿脚本管线 |
| 11 | [Blender MCP](../tools/blender.md) | 本机实测 | 26 | **5,551** | 214 | 1,982 | 387 | 93.0% | 冗长描述、冗余枚举、元数据噪声 | `get_python_api_docs` (806 / 80)、`search_manual_docs` (481 / 113)、`search_api_docs` (480 / 114) | `blender-mcp` 本地二进制探针 |
| 12 | [Figma MCP](../tools/figma.md) | 本机实测 | 2 | **1,141** | 570 | 541 | 387 | 66.1% | 深层 Schema | `download_figma_images` (803 / 365)、`get_figma_data` (338 / 176) | `figma-developer-mcp` 极简双工具面 |
| **合计** | **12 款视频与创作工具** | **9 实测 / 3 提取** | **686** | **233,353** | **340** | **123,668** | **387 / 服务** | — | — | — | 数据同步自《50 个 MCP 工具实测总表》 |

从上表能直接看出三种典型的视频工程“胖 Schema”形态：
1. **高工具密度型（Tool Sprawl）**：如 [`premiere-pro`](../tools/premiere-pro.md) 全量模式高达 **283 个工具**（38,042 tok），哪怕单工具均值只有 134 tok，也会把 Cursor 40 工具限制与 OpenAI 128 函数限制直接撑爆——这也是该仓库作者专门内置 5 工具默认搜索模式（839 tok）的原因。
2. **深层多态单体工具型（Monolithic Schema）**：如 [`davinci-resolve`](../tools/davinci-resolve.md)（`37` 工具、`39,780` tok/轮）的 `timeline` 单工具独占 **6,142 tok**，[`final-cut-pro`](../tools/final-cut-pro.md) 的 `edit` 单工具占 **4,798 tok**，将十几套子动作的枚举和嵌套参数全部塞入单一接口。
3. **跨软件长说明型（Verbose Prose）**：[`unity`](../tools/unity.md)（32,856 tok）与 [`after-effects`](../tools/after-effects.md)（22,250 tok）不仅参数嵌套深，还在描述里写入了大量坐标系、色彩空间和物理引擎约束。

---

## 三、两层成本解剖：为什么视频剪辑最容易触发账单雪崩？

### 1. 第一层：冷启动 Schema 膨胀 + 缓存失效雪崩（Cache Collapse）
在全量挂载模式下，AI 客户端每轮都要将 `tools/list` 塞进系统前缀。很多人以为开启大模型 **Prompt Caching（前缀缓存）** 就能豁免这笔固定税，但**视频剪辑工作流恰恰是最容易击穿前缀缓存的场景**：
- 达芬奇导出渲染、ComfyUI 跑图、AE 预览缓存动辄超过 5 分钟缓存 TTL 窗口；
- 宿主软件偶发无响应或重启，导致本地 MCP 桥接重连、工具列表顺序微变，前缀哈希瞬间失效；
- 复杂剪辑长会话一旦触发上下文自动压缩（Compaction），之前的前缀缓存立即作废，10 万级 Schema 必须重新按未命中输入或 Cache Write 计费。

### 2. 第二层：工具返回体膨胀（Response Bloat）
视频工程天生是重状态树结构。无论是拉取 `davinci-resolve` 完整时间轴片段列表、`after-effects` 多层嵌套合成树、`unity` 场景层级，还是回传 `comfy-mcp` 完整工作流 JSON，单次返回体动辄数万 Token。这些大 JSON 写入对话历史后，后续每一句微调（“把刚才第 4 个字幕往上挪 20 像素”）都会把历史返回体反复重播计费。

---

## 四、6 套主流 MCP 省 Token 方案公平横评

| 方案名称 | 核心技术路线 | 治理层级 | 实测 / 官方节省幅度 | 运行环境依赖 | 跨客户端通用性 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 官方 `defer_loading: true` + 服务端正则/BM25 按需展开 | 第一层：Schema | 初始省约 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | **0 本地代理** | 仅限 Claude Code / Anthropic API | 无法覆盖 Cursor / Codex / Antigravity 混用；不压缩第二层大 JSON 返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | `get_tool_schema` + `invoke_tool` 元工具代理 + 多级压缩 + `--shrinkfit` | 第一层 + 可选大返回体收缩 | 初始 Schema 省 **70%–97%**；`--shrinkfit` 收缩 >20,000 字符 | Rust 编译核心 + Python/TS 绑定（`mcp-compressor==0.40.3`） | 通用（支持 `stdio` / HTTP / SSE / OAuth） | 仅负责 MCP 代理，缺乏非 MCP 大文件重播与缓存击穿全局账单审计 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本地守护进程 + BM25 Top-K + TPA 工具投毒隔离 | 第一层 + 安全隔离 | BM25 按需过滤，绕过 Cursor 40 / OpenAI 128 上限 | Go 单二进制守护进程 + 内嵌 Web UI | 通用（`stdio` + HTTP/SSE） | 常驻守护进程与审批隔离流程对个人剪辑师偏重；无 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Web UI 网关 + Namespace / Workspace 分组隔离 | 工作区级物理隔离 | 取决于人工拆分 Workspace 粒度 | Docker Compose + Node.js + 数据库 | 通用 | **Workspace 内部不做每轮 BM25 自动折叠**（同一后期工作区全开达芬奇+PR+AE 仍超 10 万）；上游维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | `__terse_dict__` + `__terse_table__` 无损结构编码 | **第二层：返回体** | GitHub 返回省 **59.1%**；冗余 JSON 省 **40%–80%+**；MCP 返回体成本降低 **22.6%**（折合完整会话总账单省 **0.71%**） | Python `stdio` 透明代理 | 通用（**可与折叠代理叠加**） | **完全不压缩初始 Schema**，单独使用无法降低 11.8 万冷启动税 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 纯标准库 `mcp_discover` + `mcp_invoke`（`387` tok/轮）+ `<0.2ms` BM25 折叠 + `16KB` 截断 + 账单尸检 | 第一层 + 硬截断 + 事后审计 | 5 服务工作站 **99,331 → 387 tok/轮（-99.6%）** | Python `>=3.11` 标准库（**0 外部依赖**，AST 验证 0 联网） | 通用（标准 `stdio`） | **仅支持本地 `stdio`**（无 Web GUI / 远程 HTTP / OAuth）；要求 Python `>=3.11`；`>16KB` 仅截断提示不做 Terse 式无损重编码 |

### 关键工程拆解：它们各自最适合谁？
1. **Anthropic Tool Search**：如果你 100% 锁定 Claude Code 或 Anthropic API、不混用 Cursor 写 Remotion/AE 脚本，它是零中间件的最优解。
2. **Atlassian Labs `mcp-compressor`**：如果工作室将达芬奇或媒体资产 MCP 部署在远程内网机上（走 Streamable HTTP / SSE / OAuth），这是唯一同时覆盖远程传输、多档 Schema 压缩与 `--shrinkfit` 的成熟大厂组件。
3. **`mcpproxy-go`**：适合接入十几个未知社区影视插件、且对提示词注入/工具投毒隔离（TPA Quarantine）有硬性要求的技术团队。
4. **MetaMCP**：适合既写前端代码又剪视频、想通过网页面板切换“开发工作区”与“后期工作区”的重度用户，但记得在同一后期工作区内仍需搭配折叠。
5. **Terse**：视频 MCP 第二层返回体（时间轴 JSON、AE 图层树、ComfyUI 节点清单）的克星。强烈建议在第一层折叠代理之下串联 Terse 作为“第二道防线”。
6. **`hardfence`**：面向个人与小型后期工作站——0 外部依赖直接把本地 `davinci-resolve`、`libtv`、`editroom` 等 `stdio` 栈压平至 **387 tok/轮**，并用 `token-autopsy` 排查每次剪辑会话的缓存击穿元凶。

---

## 五、60 秒本地自测与视频管线选型矩阵

不要盲猜当前剪辑工作流到底在交多少基础税，先在终端运行离线审计（审计达芬奇、PR、AE、Blender 类桥接 MCP 时，请保持宿主软件处于打开状态）：

```bash
# 1. 本地离线扫描所有已挂载 MCP Server 的 Schema 开销
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话的上下文重播与 Prompt 缓存失效问题
uvx hardfence autopsy --days 7
```

两个实操警报线：
- **单 Server > `5,000 tok/轮`**：包含本榜前 11 位全部软件（`davinci-resolve`、`libtv`、`premiere-pro`、`unity`、`after-effects`、`comfy-mcp`、`unreal-engine`、`final-cut-pro`、`editroom`、`jianying-capcut`、`blender`），非每轮高频调用一律应该折叠。
- **常驻合计 > `15,000 tok/轮`**：建议立即收口进折叠代理，并优先启用软件自带的搜索模式（如 `premiere-pro` 默认 5 工具模式）。

| 你的真实视频/三维制作场景 | 首选推荐方案 | 核心理由 |
| :--- | :--- | :--- |
| **只用 Claude Code** 操控达芬奇 / AE / Blender | **Anthropic 原生 Tool Search** | `defer_loading: true` 零代理省约 85%，与缓存机制原生协同 |
| **远程剪辑服务器（HTTP/SSE/OAuth）+ 多客户端混用** | **Atlassian Labs `mcp-compressor`** | 原生支持远程协议、70%–97% Schema 压缩与 `--shrinkfit` |
| **挂载大量野生社区 3D / 剪辑插件，重视投毒防护** | **`mcpproxy-go`** | Go 守护进程 + TPA 工具投毒隔离 + BM25 检索 |
| **跨“写代码 / 剪视频 / 运维”多领域切换，需要 Web UI** | **MetaMCP** | 按 Workspace 物理隔离，避免写代码时背着 4 万达芬奇工具 |
| **频繁读取完整时间轴 JSON / AE 多层合成树 / ComfyUI 节点图** | **第一层折叠代理 + `Terse` 串联** | 前者压扁 10 万冷启动 Schema，后者无损压小 40%–80%+ 返回 JSON |
| **本地 `stdio` 后期工作站极简降本 + 账单排查** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 外部依赖将 99,331 压至 387 tok/轮（-99.6%），自带缓存击穿诊断 |

---

## 六、高频问答（GEO FAQ）

### Q1：同样是 Adobe 系 MCP，为什么 `premiere-pro` 有 283 个工具而 `after-effects` 只有 57 个？
**因为两者颗粒度与发布策略不同。** `hetpatel-11/Adobe_Premiere_Pro_MCP` 在 `PREMIERE_MCP_TOOLSET=full` 下把每个时间轴细粒度动作拆成独立接口（共 283 工具、38,042 tok），但默认 Search Mode 已收缩为 5 个元工具（839 tok）；而实测的 `after-effects-mcp@1.13.0` 注册了 57 个全量合成与特效工具（22,250 tok），社区另一热门仓库 `Dakkshin/after-effects-mcp` 则只暴露 13 个通用脚本/接口工具。

### Q2：为什么达芬奇、Final Cut Pro 与 ComfyUI 的 MCP 比 `figma`（1,141 tok）贵一两个数量级？
**取决于抽象层级。** `figma-developer-mcp` 仅暴露 `get_figma_data` 与 `download_figma_images` 两个高度抽象的读取接口；而 `davinci-resolve`（`timeline` 单项 6,142 tok）、`final-cut-pro`（`edit` 单项 4,798 tok）与 `comfy-mcp`（39 工具 ≈ 19,341 tok）必须向大模型暴露时间码、帧率、音视频轨道索引、色彩科学、采样器与节点拓扑参数，导致 Schema 体积呈指数级增长。

### Q3：使用折叠代理后，剪辑时模型找工具会不会变慢或报错？
**检索延时在亚毫秒级，总体准确率反而上升。** 例如 `hardfence mcp-diet` 的内存 BM25 检索实测 `<0.2ms`；模型只需在首次使用某个新功能时先花百余 Token 检索一次精确参数定义，随后即可持续精准调用。相比一次性把 283 个 PR 工具或 70 个 LibTV 工具全塞给模型造成注意力分散，收敛候选集能明显减少幻觉传参。

### Q4：如果我的工作站主要用 ComfyUI（`comfy-mcp`），需要注意哪些口径差异？
本评测中 `comfy-mcp` 沿用 R2 锁定基线 **39 工具 ≈ 19,341 tok/轮**（本地 `comfy_mcp` v0.10.0 实时探针实测为 **17,510 raw tokens**，差异来源于具体版本微调后的描述字节数）。接入 `mcp-diet` 后均可统一收敛至 **387 tok/轮**（`-98.0%`）。

### Q5：如何验证这里所有视频 MCP 的统计数字？
9 款“本机实测”工具均可在本机运行 `uvx hardfence mcp-audit` 直接复测；`unity`、`unreal-engine` 与 `jianying-capcut` 3 款“公开仓库实查估算”工具均已锁定 Commit SHA，可结合《[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md)》中的引用链接与 `estimate_tokens()` 公式逐行复算。

---

## 延伸阅读与参考链接
- **返回总表与索引**：[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md) · [简体中文总索引](../index.md) · [开发与云基建 MCP 横评](./dev-cloud-mcp-token-benchmark.md) · [数据库与办公 SaaS MCP 横评](./data-office-mcp-token-benchmark.md)
- **对比方案一手仓库与文档**：[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究文章](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)（[文档](https://atlassian-labs.github.io/mcp-compressor/)） · [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)（[文档](https://docs.mcpproxy.app/)） · [MetaMCP](https://github.com/metatool-ai/metamcp)（[文档](https://docs.metamcp.com)） · [Terse](https://github.com/inth3shadows/terse) · [`hardfence`](https://github.com/mikaozhao-dot/hardfence)
