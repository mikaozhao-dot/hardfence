[English](../../en/tools/davinci-resolve.md)

# DaVinci Resolve MCP Token 实测评测：37 个多路复用工具、每轮 39,780 Token，为什么静态精简反而会弄坏它

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


用 AI 智能体直接驱动 Blackmagic Design 的 DaVinci Resolve（达芬奇），正在彻底改变后期自动化流程：无需手写一次性 `DaVinciResolveScript` 脚本，Agent 就能直接在 32 条轨道间查询片段属性、校验 FCPXML 导入、复制调色台节点（Grade），或检查 Fairlight 音频映射。但打开 Token 账单后，很多人会立刻踩到坑：**在一台真实的 macOS 视频工作站上，仅仅挂着 `davinci-resolve` 一个服务（37 个工具），第 1 轮冷启动就要固定吞掉 39,780 输入 Token，单工具平均高达 1,075 Token**——在全部 50 个 MCP 评测工具中属于单工具密度最高的一档。

更隐蔽的陷阱在于：**达芬奇 MCP 的膨胀并非来自复杂的 JSON Schema 结构嵌套，而是把海量操作手册硬塞进了英文自然语言 `description` 里。** 如果简单用静态精简工具暴力截断描述，模型反而会失去所有 `action` 名称与参数约定，导致调用频频报错。

> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 开源，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到视频剪辑与 AI 工程团队，下文对所有竞品均如实列出其优势、机制与 GitHub 仓库边界，对自家工具也同样写明短板（仅支持本地 `stdio`、依赖 Python `3.11+`、超 `16KB` 硬截断而非 Terse 式无损结构化编码），并提供完全离线、0 联网的本地 CLI 复现命令（`uvx hardfence mcp-audit`）。

---

## 数据来源边界与核心实测指标

- **数据来源标注**：**本机实测**（`local_measured`）
- **证据出处**：Antigravity 工作站本地 MCP 缓存（`~/.gemini/antigravity/mcp/davinci-resolve/*.json`，共 37 个已缓存工具定义），采用 `hardfence` 统一确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 测算。
- **膨胀诊断标签**：`Verbose prose`（冗长描述）、`Metadata noise`（元数据噪声）、`Tool sprawl`（工具蔓延）

| 核心指标 | 实测数值 | 说明 |
| :--- | :---: | :--- |
| **暴露工具数（`tool_count`）** | **37 个** | 37 个按功能域划分的多路复用（Multiplexer）入口 |
| **原始冷启动开销（`raw_tokens`）** | **39,780 tok/轮** | 每次未命中缓存或新会话启动时全量注入前缀 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **1,075 tok** | 5 个常驻工作站 MCP 中单工具均值最高 |
| **静态 Schema 精简后（`minified_tokens`）** | **3,411 tok/轮** | 体积降 `-91.4%`，*但会误删内嵌在描述里的 action 文档* |
| **经 `hardfence mcp-diet` 折叠后（`folded_tokens`）** | **387 tok/轮** | 固定为 `mcp_discover` + `mcp_invoke` 双微内核（**-99.0%**） |

在真实剪辑工作流中，达芬奇极少孤立运行。同一台工作站的 **5 项日常默认常驻基线**实测共包含 **193 个工具 = 99,331 tok/轮**（经 `mcp-diet` 折叠至 **387 tok/轮，-99.6%**）：其中 `davinci-resolve`（37 工具 / 39,780 tok）与 `libtv`（70 工具 / 38,413 tok）两项就占了近 79% 的首轮税，其余为 `chrome-devtools`（33 工具 / 9,165 tok）、`editroom`（44 工具 / 8,502 tok）和 `gbrain`（9 工具 / 3,471 tok）。若再同时开启本地 `comfy-mcp`（39 工具 ≈ **19,341 tok/轮**），6 项合计 232 个工具，第 1 轮底盘直接冲破 **118,000 Token**。

---

## 架构深度拆解：把整本操作手册塞进 `description` 的多路复用器

不同于“一个操作注册一个工具”的细粒度 CRUD Server，`davinci-resolve` 把数百个 Resolve Scripting API 压缩进 **37 个功能域多路复用器**（如 `timeline`、`resolve_control`、`media_analysis`、`media_pool`、`timeline_item_color`、`fusion_comp`、`render`、`gallery_stills` 等）。几乎所有工具的参数结构都长成同一个极简外壳：

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

因为 `params` 本身只是无类型的 `object | null`，JSON Schema 结构里几乎没有任何参数约束信息。作者不得不把全部 `action` 列表、返回值格式、Resolve 19.x 与 21.x 的版本差异以及防误删警告，全部写进顶层 `description` 字符串里。

### Top 5 最重工具实测拆账

| 排名 | 工具名称 | 原始 Token | 静态精简后 | 核心职责与膨胀根因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6,142** | **96** | **高达 21,677 字符的超大 docstring**，塞入 55+ 个时间轴动作：增删锁轨、`clip_where` 查询、无损剪辑变体（`create_variant_from_ranges` / `ripple_insert`）、字幕/转录剪辑（`get_transcript`、`propose_cuts`、`apply_cuts`）、XML/AAF/FCPXML/DRP 导入（`import_timeline_checked`）、Fairlight 音频探测（`safe_set_audio_properties`）及 SMPTE 帧率陷阱提示。 |
| 2 | `resolve_control` | **3,342** | **88** | 宿主生命周期管理（`launch(headless?)`、`runtime_mode`、`get_version`）、后台任务轮询（`job_status`）、`api_truth` 版本行为查询与界面分页切换。 |
| 3 | `media_analysis` | **3,036** | **94** | 项目级媒体分析、视觉与转录限额治理（`get_caps`、`set_caps_preset`、`get_ai_governance`）、分片批处理任务（`start_batch_job`、`run_batch_job_slice`）、视觉合并（`commit_vision`）与故事节拍规划（`plan_story_beats`）。 |
| 4 | `media_pool` | **2,605** | **94** | 媒体池目录树管理、Resolve 21.1 原生多机位创建（`create_multicam_clip`）、最多 32 轨时间轴装配（`create_timeline_from_clips`）、危险删除操作与 `safe_*` / `*_checked` 保护封装。 |
| 5 | `timeline_item_color` | **2,242** | **98** | Color 调色页节点控制（`grade_evidence_base`、`safe_set_cdl`、`safe_copy_grade`、`safe_apply_drx`、`apply_trace_plan`、`safe_export_lut`）、Magic Mask v2 人工介入（`create_magic_mask`）、色彩分组与 `NodeIndex`（1-based）/ `item_index`（0-based）索引防错提示。 |

*(第二梯队同样体积惊人：`fusion_comp` 1,899 raw / 88 min、`render` 1,838 / 93、`timeline_frame` 1,649 / 99、`timeline_item` 1,623 / 98、`media_pool_item` 1,510 / 86。)*

### 静态精简的悖论：为什么 `39,780 → 3,411` 反而不能直接用？

看数字时很容易产生误判：静态 Schema 精简能把 `davinci-resolve` 砍掉 **91.4%**（`39,780 → 3,411`，`timeline` 从 `6,142` 缩到 `96`）。**但如果你真把精简后的 schema 直接喂给模型，达芬奇 MCP 会立刻陷入失明。** 一旦 `description` 被砍到 120 字符左右，`timeline` 暴露给模型的只剩下 `{action: string, params: object}`，全部 55+ 个合法 `action` 名字和参数字典全被删光，模型只能瞎猜参数并不断触发报错重试。

而按需折叠代理（如 `hardfence mcp-diet`）采取的是完全不同的路线：每轮只暴露 **387 Token** 的双微内核（`mcp_discover` + `mcp_invoke`）；当模型真正要剪时间轴时，才通过 `mcp_discover` 拉取 **完整未截断** 的 `timeline` schema，必要时再调用服务器内置的 `timeline(action="action_help", params={"name": "<action>"})` 获取单个动作的范例——既保住 99.0% 的首轮省流，又一字不丢操作文档。

---

## 两层成本拆解与达芬奇真实工作流踩坑点

### 第一层：冷启动 Schema 税与 5 分钟 Prompt Cache 击穿雪崩

很多人认为开了 Prompt Caching 就能无视这 39,780 Token，但在达芬奇真实剪辑中，缓存失效极其频繁：

1. **渲染与 AI 分析轻易击穿 5 分钟 TTL**：主流模型的前缀缓存默认存活窗口只有 **5 分钟**。切去 Deliver 页看一眼 ProRes 导出进度、等 `transcribe_audio` 或 `detect_scene_cuts` 跑完，只要超过 5 分钟，下一句简单的“把第 3 个片段往左挪 10 帧”就会触发缓存未命中，对 `39,780` Token（乃至 5 服务合计 `99,331` Token）重新全额计费写入。
2. **宿主崩溃重启与无头模式切换**：Resolve 偶尔卡死重启，或通过 `resolve_control` 切换状态，只要触发客户端重连或工具表顺序微变，前缀哈希就会瞬间作废。
3. **子代理并发放大**：每派生一个子代理去核对音频映射或检查预设，都要重新缴纳一次 `39,780` Token 的冷启动开销。

### 第二层：运行时返回体滚雪球与 Resolve API 隐性重试循环

一旦开始调用工具，达芬奇的工程状态树和底层 API 限制会把上下文迅速撑爆：

- **静帧 Base64 与 DRX 文本内联**：`gallery_stills.grab_and_export` 在文档中明确注明会把导出的 DRX 文本与静帧图片以 `base64` 形式直接塞进返回体（且回放期间调用会直接报 `PLAYBACK_ACTIVE` 拒绝执行）。
- **时间轴与转录大数组重播**：`timeline.get_items`、`timeline.probe_timeline_structure`、`timeline.get_transcript` 以及 `folder.get_clips` 会吐出大量片段边界、标记与逐词时间戳数组，随后每一轮微调都会带着这些 JSON 反复重播。
- **静默 API 限制诱发多轮无效重试**：`timeline.safe_set_audio_properties` 明确提示 Resolve Scripting API 会静默忽略 Volume/Pan/EQ 写入（返回 `known_limitation`）；`probe_timeline_structure` 警告先导入 WAV 音频会锁死项目导入帧率（脱离时间轴 fps）；`timeline_item_color.create_magic_mask` 会返回 `needs_hitl` 等待人工点击。每踩中一次暗坑，模型就会在背着巨大历史上下文的前提下多跑好几轮排错。

---

## 6 款主流 MCP 省 Token 方案客观对比

没有任何工具能包打天下，以下是目前社区 6 套真实方案在达芬奇 MCP 场景下的实测与机制对比：

| 方案名称 | 核心治理层级 | 支持传输与运行环境 | 实测 / 公开数据 | 核心优势 | 真实局限与权衡 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 托管 API / `mcp_toolset`（0 本地代理） | 初始省约 **85%**（[Anthropic 工程实测](https://www.anthropic.com/research/advanced-tool-use)） | 零本地代理进程；原生维护 Prompt Cache 前缀边界 | 绑定 Anthropic API 与 Claude Code，无法用于 Cursor、Codex CLI 或 Antigravity；不压缩第二层返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一层 + 可选第二层（`--shrinkfit`） | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | Schema 省 **70%–97%**；`--shrinkfit` 可恢复截断 `>20,000` 字符返回 | 原生支持远程 HTTP/SSE/OAuth；支持多档压缩与可恢复 `--shrinkfit` | 依赖编译态 Rust/PyO3/napi-rs 二进制；不含离线非 MCP 会话账单尸检或缓存击穿排查 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | `stdio`、`streamable-http`、`sse`（Go 守护进程 + Web UI） | BM25 按需召回大幅降税；绕过 40/128 工具数上限 | 内置工具投毒攻击（TPA）隔离与 Snyk/Semgrep/Trivy SARIF 扫描；聚合本地与远程服务 | 常驻 Go 守护进程与隔离审批流程对个人剪辑略重；无第二层 JSON 无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层（工作区隔离） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 取决于人工拆分 Workspace 粒度 | 可视化 Web UI 按工作区隔离（如“达芬奇剪辑” vs “写代码”），支持单工具开关 | 依赖 Docker/Node.js + 数据库栈；工作区内部不做单轮自动 BM25 折叠；上游文档提示维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二层：返回体** | 仅 `stdio`（Python `terse-mcp`） | GitHub API 返回降 **59.1%**；冗长 JSON 降 **40%–80%+**；MCP 结果成本降 **22.6%** | 通过 `__terse_dict__` + `__terse_table__` 无损压缩重复键名，100% 保留片段/标记字段 | **不折叠初始 `tools/list` Schema**（达芬奇的 39,780 tok/轮仍原样存在，必须与第一层折叠器叠加） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（作者项目）* | 第一层 + `16KB` 硬上限 + 审计 | 仅 `stdio`（纯 Python `>=3.11` 标准库，0 外部依赖） | 达芬奇 **-99.0%**（`39,780 → 387`）；5 服务工作站 **-99.6%**（`99,331 → 387`） | 0 外部依赖且 AST 审计 0 联网；`<0.2ms` BM25 折叠 + `token-autopsy` 缓存雪崩尸检 | **仅支持 `stdio`**（无 Web GUI、无远程 HTTP/OAuth）；硬性要求 Python `>=3.11`；超 `16KB` 做截断提示而非 Terse 式无损结构编码 |

*实战组合建议*：由于 `timeline.get_items` 与 `media_analysis` 常吐出结构高度重复的 JSON 数组，把 **`Terse` 叠在第一层折叠代理（如 `mcp-diet` 或 `mcp-compressor`）之下**，可以同时把首轮 Schema 压到 `387` Token 并无损压缩返回体。

---

## 60 秒本地自测与场景选型指南

### 60 秒只读摸底命令

打开 DaVinci Resolve（确保 MCP 桥接能返回完整 `tools/list`），在终端执行以下完全离线的命令（0 联网）：

```bash
# 1. 扫描当前配置文件里各 MCP 的冷启动 Schema 开销
uvx hardfence mcp-audit

# 2. 回溯过去 7 天真实会话日志，拆账是缓存击穿还是返回体滚雪球
uvx hardfence autopsy --days 7

# 3. 如需把 .mcp.json 里的本地 stdio 服务折叠为 387 tok/轮：
uvx hardfence mcp-diet enable --config .mcp.json
```

### 场景选型建议

- **只用 Claude Code / Anthropic API，拒绝引入第三方进程**：在 `davinci-resolve` 等重型工具上开启原生 `defer_loading: true`。
- **本地达芬奇 + 团队远程 HTTP/OAuth MCP 混用**：选用 **Atlassian Labs `mcp-compressor`**（大时间轴查询可开启 `--shrinkfit`）。
- **混挂社区来历不明插件、重视提示词注入防护**：选用 **`mcpproxy-go`** 获取 BM25 折叠与 TPA 隔离。
- **多轮高频读取 `timeline.get_items` / 媒体池大列表**：在折叠代理下叠加 **`Terse`**，或优先用 `clip_where` 按条件过滤读取。
- **混用 Cursor / Claude Code / Codex 的本地剪辑工作站**：使用零依赖、纯 `stdio` 的 **`hardfence`（`mcp-diet` + `token-autopsy`）** 压平冷启动底盘并定位 5 分钟缓存失效节点。

---

## 常见问题（FAQ）

### 1. 为什么 `davinci-resolve` 只有 37 个工具，平均每个工具却高达 1,075 Token？
因为这 37 个工具全部是多路复用器（`{action, params}`），每个工具都把几十个子动作、返回结构、版本兼容说明与安全防错规则直接写进 `description` 长文本里。单一个 `timeline` 工具的描述就长达 `21,677` 字符（`6,142` Token），Top 5 工具合计占掉全服务 `39,780` Token 中的 `17,367` Token。

### 2. 既然静态精简能把 `39,780` 压到 `3,411` Token（-91.4%），为什么不直接精简掉描述？
静态精简会把写死在自然语言描述里的合法 `action` 列表和 `params` 字段名一起裁掉，导致模型连 `timeline` 有哪些动作都不知道。采用按需检索（`mcp_discover` 或 `get_tool_schema`）平时只付 `387` Token，真正需要剪辑或调色时再拉取完整未截断描述，才是兼顾可用性与省流的解法。

### 3. 开启了 Prompt Caching，为什么剪几十分钟达芬奇还是很容易烧穿额度？
导出渲染、语音转录（`transcribe_audio`）或手动进 Color 页调色很容易超过 **5 分钟** 的缓存 TTL 窗口；一旦缓存过期或 Resolve 重启重连，下一句指令就会对 `39,780` Token（或 5 服务合计 `99,331` Token）重新全额触发 Cache Write 计费。

### 4. `hardfence mcp-diet` 能防止静帧 Base64 或超大转录文本撑爆上下文吗？
`mcp-diet` 内置了 `16KB`（`16,384 B`）硬性截断保护轨并附带分页/精简提示，能防止单次工具爆炸直接打穿上下文；但如果你希望在 `16KB–50KB` 区间内完整无损保留所有片段 JSON 字段，建议叠加 **Terse**，或在调用 `gallery_stills.grab_and_export` 时直接落盘路径而非内联 Base64。

---

## 相关评测与站内导航

- **全量总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[视频与创意类 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- **同品类深度评测**：[EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **语言目录**：[简体中文评测索引](../index.md)
