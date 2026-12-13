[English](../../en/tools/libtv.md)

# LibTV MCP Token 实测评测：70 个画布工具、每轮 38,413 Token，为何 `$defs`/`oneOf` 结构无法靠静态精简解决

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


将 AI 智能体接入 LibTV 后，分镜撰写、音色设计、画布节点编排、视频生成与成片导出都能在一个节点画布里自动完成。但在真实创作工作站上，**仅 `libtv` 一个服务就注册了 70 个工具，第 1 轮冷启动固定消耗 38,413 输入 Token**（平均每个工具 `549` Token）。

更关键的是，`libtv` 与达芬奇（`davinci-resolve`，`39,780` Token）暴露出截然不同的工程特征：**静态 Schema 精简在 `libtv` 上几乎失效**。达芬奇靠截断长文本描述就能把体积压掉 `91.4%`，而 **`libtv` 经过静态精简后仍然高达 23,787 Token——仅节省 `-38.1%`，体积依然是 `hardfence` 387 Token 折叠微内核的 61 倍**。原因在于 `libtv` 把大量业务校验写进了结构化的 JSON Schema `$defs`、`oneOf` 分支判别器、长度限制和 `sha256` 版本哈希正则里，删不掉也压不动。

> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 开源，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到视频剪辑与 AI 工程团队，下文对所有竞品均如实列出其优势、机制与 GitHub 仓库边界，对自家工具也同样写明短板（仅支持本地 `stdio`、依赖 Python `3.11+`、超 `16KB` 硬截断而非 Terse 式无损结构化编码），并提供完全离线、0 联网的本地 CLI 复现命令（`uvx hardfence mcp-audit`）。

---

## 数据来源边界与核心实测指标

- **数据来源标注**：**本机实测**（`local_measured`）
- **证据出处**：Antigravity 工作站本地 MCP 缓存（`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`，共 70 个已缓存工具定义），采用 `hardfence` 统一确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 测算。
- **膨胀诊断标签**：`Verbose prose`（冗长描述）、`Deep schemas`（深层嵌套 Schema）、`Redundant enums`（冗余枚举）

| 核心指标 | 实测数值 | 说明 |
| :--- | :---: | :--- |
| **暴露工具数（`tool_count`）** | **70 个** | 覆盖剧本、画布图谱、音色、视频生成、Agent 托管与导出 |
| **原始冷启动开销（`raw_tokens`）** | **38,413 tok/轮** | 工作站 5 项常驻服务中排名第 2 的消耗大户 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **549 tok** | 由深层 `$defs` 与图谱边更新契约推高 |
| **静态 Schema 精简后（`minified_tokens`）** | **23,787 tok/轮** | 仅减少 **`-38.1%`**——结构化 JSON Schema 抗静态压缩 |
| **经 `hardfence mcp-diet` 折叠后（`folded_tokens`）** | **387 tok/轮** | 固定为 `mcp_discover` + `mcp_invoke` 双微内核（**-99.0%**） |

在工作站的 **5 项日常默认常驻基线**中，共 **193 个工具 = 99,331 tok/轮**（折叠后 **387 tok/轮，-99.6%**）：`davinci-resolve`（37 工具 / 39,780 tok）与 `libtv`（70 工具 / 38,413 tok）两项合计吞掉了近 80% 的首轮预算，其余为 `chrome-devtools`（33 工具 / 9,165 tok）、`editroom`（44 工具 / 8,502 tok）和 `gbrain`（9 工具 / 3,471 tok）。若再叠加上本地 `comfy-mcp`（39 工具 ≈ **19,341 tok/轮**），6 个服务共 232 个工具的首轮基线直接突破 **118,000 Token**。

---

## 架构深度拆解：画布有向图、`$defs` 与长耗时异步编排

与把逻辑藏进纯文本描述的多路复用器不同，`libtv` 将 **70 个强类型 Pydantic 风格工具**拆进 5 大功能域：

1. **项目、剧本与连续性校验**：`create_project`、`create_script_v2`、`write_screenplay`、`check_continuity`、`read_project_context`
2. **画布节点图与有向边修改**：`create_node`、`update_node`、`delete_node`、`read_node`、`manage_group`、`apply_asset_to_canvas`
3. **模型检索、音色与生成执行**：`search_models`、`get_model`、`generate_video`、`generation_submit`、`design_voice`、`synthesize_speech`
4. **无头 Agent 托管与交互卡片**：`run_agent`、`get_agent_status`、`steer_agent_run`、`ask_followup_questions`、`answer_agent_questions`
5. **时间轴装配与交付导出**：`apply_timeline_edit`、`export_readiness`、`export_video`、`prepare_project_delivery`

由于 `libtv` 直接在 JSON Schema 中用 `$defs`、`oneOf` 判别分支、`minLength`/`maxLength` 边界以及 `sha256-[a-f0-9]{64}` 正则（用于 `expectedRevision` 和 `idempotencyKey`）约束调用参数，单纯裁剪描述文字几乎减不掉 Schema 的骨架体积。

### Top 5 最重工具实测拆账

| 排名 | 工具名称 | 原始 Token | 静态精简后 | 核心职责与结构膨胀点 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2,049** | **1,466** | 渲染交互式结构化追问卡片（最多 3 个问题、视觉预览、音色试听、跳过/刷新次级按钮及最多 12 个 `skill_template_selection` 候选）。内含 **6 个嵌套 `$defs`**（`FollowupAction`、`FollowupContext`、`FollowupFieldInput`、`FollowupOption`、`SecondaryAction`、`SkillTemplateIdentity`），精简后仍占 `1,466` Token。 |
| 2 | `export_video` | **1,994** | **1,306** | 提交幂等的长耗时合成/导出任务（`clips`、`audio_tracks`、`subtitles`、`reuse_clip_node_key`、`resume_task_id`），内含 **5 个嵌套 `$defs`**（`ExportAudioTrack`、`ExportClip`、`ExportTransition`、`SubtitleCue`、`SubtitleTrack`），强制毫秒归一、`>=0.2s` 转场最小时长与 `0.01s` ASS 字幕时间精度校验。 |
| 3 | `update_node` | **1,740** | **693** | 原子更新节点参数、展示名与**有向画布引用边**（`leftAdd`、`leftEnsure`、`leftRemove`、`rightAdd`、`rightEnsure`、`rightRemove`），强制 `expectedRevision` 乐观锁、`idempotencyKey` 与 `run=true` 触发执行。 |
| 4 | `create_node` | **1,609** | **618** | 原子创建画布节点、左右引用边及分组布局坐标（`x`/`y`、`nodeType`、`model`、`params`、`idempotencyKey`、`run`），且调用前必须先查 `search_models` + `get_model` 获取 `inputContract`。 |
| 5 | `generate_video` | **1,385** | **689** | 校验（`run=false`）或执行（`run=true`）视频生成节点，支持 `startFrameNode`、`endFrameNode`、`referenceAudioNodes`、`referenceImageNodes`、`referenceVideoNodes` 与 `{{Node <nodeId>}}` 提示词插值。 |

*(紧随其后的重型工具同样由结构主导：`prepare_project_delivery` 1,343 raw / 950 min；`run_agent` 1,318 / 881；`export_readiness` 1,187 / 866；`apply_timeline_edit` 1,166 / 1,046——内嵌 10 种 `oneOf` 剪辑操作分支，静态精简总共只省下 120 Token！)*

---

## 两层成本拆解：`libtv` 如何同时在首轮与生成期间持续失血

### 第一层：为什么 `$defs` / `oneOf` 必须靠按需折叠，而不是静态精简

从原始 **38,413 Token** 跑完静态精简后，`libtv` 的 70 个工具仍然重达 **23,787 Token**——相当于单次会话一上来就吃掉 200k 上下文的 ~12%。真正把首轮开销压下来的唯一途径是按需召回（BM25 折叠）：`hardfence mcp-diet` 将全部 70 个工具收拢到 **387 Token**（`-99.0%`）；只有当模型真正要组装视频或修改画布边时，再通过 `mcp_discover`（默认返回 Top-4 最相关工具）拉取完整的 `$defs` 和 `expectedRevision` 约束，既不浪费首轮预算，也不破坏 Pydantic 参数校验。

此外，**5 分钟 Prompt Cache 过期**在 AIGC 视频生成中尤为常见：提交一次多镜头 `generate_video` 或 `run_agent` 任务并等待 5–8 分钟渲染完成，前缀缓存大概率已经失效，下一轮查状态就会重新对 `38,413`（或 5 服务合计 `99,331`）Token 全额触发 Cache Write 计费。

### 第二层：单写锁轮询与全量画布快照滚雪球

在运行期，`libtv` 的画布编排模式会从三个方向放大 `tools/call` 返回体：

1. **单写锁（Single-Writer Lock）轮询噪音**：`run_agent` 在后台无头执行时会持有画布单写锁，迫使调用方频繁轮询 `get_agent_status`、`task_status` 或 `get_web_operation_status`（比对 `cop_` 写入回执与任务 ID），每次轮询返回的 JSON 都会留在历史消息里反复重播。
2. **全量画布投影（Canvas Snapshot）重播**：调用 `read_project` 或 `get_project_snapshot` 会一次性拉回所有节点、有向边、分组结构、版本号和持久化媒体 URL；在多轮改稿中，这批数千 Token 的节点 JSON 会一路滚雪球。
3. **模型契约查询与交付清单**：创建节点前必跑的 `search_models` + `get_model`（`inputContract`）、包含最多 12 个模板候选的 `ask_followup_questions`，以及支持最多 100 项、最大 `1 MiB` UTF-8 文本的 `prepare_project_delivery`，都会在中后段快速推高上下文水位。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心治理层级 | 支持传输与运行环境 | 实测 / 公开数据 | 核心优势 | 真实局限与权衡 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 托管 API / `mcp_toolset`（0 本地代理） | 初始省约 **85%**（[Anthropic 工程实测](https://www.anthropic.com/research/advanced-tool-use)） | 零本地进程；原生维护 Prompt Cache 前缀边界 | 仅限 Anthropic API 与 Claude Code（Cursor/Codex CLI/Antigravity 不可用）；不压缩画布快照与轮询返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一层 + 可选第二层（`--shrinkfit`） | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | Schema 省 **70%–97%**；`--shrinkfit` 可恢复截断 `>20,000` 字符返回 | 若你的生成式画布 MCP 走远程 Streamable HTTP/SSE + OAuth，该方案支持最完整 | 依赖编译态 Rust/PyO3/napi-rs 二进制；不含离线账单尸检与缓存失效分析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | `stdio`、`streamable-http`、`sse`（Go 守护进程 + Web UI） | BM25 按需召回大幅降税；绕过 Cursor 40 / OpenAI 128 工具上限 | **可绕过 Cursor 40 工具硬上限**（`libtv` 单服务就达 **70** 个工具！）；带 TPA 投毒隔离与 SARIF 扫描 | 守护进程 + Web UI + 隔离审批对个人用户偏重；无第二层 JSON 无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层（工作区隔离） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 取决于人工拆分 Workspace 粒度 | 可视化 Web UI 把 AIGC 画布与代码开发工作区物理隔开 | 需要 Docker/Node.js + 数据库；进入“视频工作区”后内部 **70** 个 LibTV 工具仍全量加载；上游提示维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二层：返回体** | 仅 `stdio`（Python `terse-mcp`） | GitHub API 返回降 **59.1%**；冗长 JSON 降 **40%–80%+**；MCP 结果成本降 **22.6%** | `__terse_dict__` + `__terse_table__` 无损压缩 `get_project_snapshot` / `search_models` 里的重复节点列表 | **不折叠初始 Schema**（38,413 tok/轮照交不误，需叠在第一层折叠器下面使用） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（作者项目）* | 第一层 + `16KB` 硬上限 + 审计 | 仅 `stdio`（纯 Python `>=3.11` 标准库，0 外部依赖） | LibTV（70 工具）**-99.0%**（`38,413 → 387`）；5 服务工作站 **-99.6%**（`99,331 → 387`） | 0 外部依赖且 AST 审计 0 联网；`<0.2ms` BM25 折叠 + `token-autopsy` 缓存击穿尸检 | **目前仅支持 `stdio`**（远程 HTTP/SSE 需配 stdio 桥或选 `mcp-compressor`/`mcpproxy-go`）；要求 Python `>=3.11`；超 `16KB` 硬截断而非 Terse 无损编码 |

*关于客户端工具数上限的提示*：仅 `libtv` 一个服务就包含 **70 个工具**，已超过 Cursor 默认 40 工具的建议阈值。通过 `mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 做入口折叠，不仅省 Token，还能同步消除客户端工具数超限报错。

---

## 60 秒本地自测与场景选型指南

### 60 秒离线诊断命令

```bash
# 1. 扫描本地配置文件中各 MCP 的冷启动 Schema 体积与重型工具排序
uvx hardfence mcp-audit

# 2. 审计过去 7 天会话账单，确认主要是 5 分钟缓存失效还是画布快照膨胀
uvx hardfence autopsy --days 7

# 3. 如需把 .mcp.json 里的本地 stdio 服务一键折叠到 387 tok/轮：
uvx hardfence mcp-diet enable --config .mcp.json
```

### 场景选型建议

- **LibTV 通过远程 Streamable HTTP / SSE / OAuth 接入**：首选 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（`hardfence` 目前仅支持 `stdio`）。
- **纯 Claude Code / Anthropic API 环境且不想装代理**：为 `libtv` 开启原生 `defer_loading: true`。
- **长会话里频繁拉取 `get_project_snapshot` / `search_models` 大列表**：在第一层折叠代理下叠加 **`Terse`**，实现画布 JSON 无损压缩。
- **本地混跑 LibTV + 达芬奇 + EditRoom 的多客户端工作站**：使用零依赖 **`hardfence`（`mcp-diet` + `token-autopsy`）**，把 193 个常驻工具的 `99,331` tok/轮直接压平至 `387` tok/轮（`-99.6%`）。

---

## 常见问题（FAQ）

### 1. 为什么静态精简只能把 `libtv` 从 38,413 降到 23,787 Token（仅 -38.1%）？
因为 `libtv` 把大量校验规则直接写进了 JSON Schema 结构层——包括 `ask_followup_questions`（6 个 `$defs`）、`export_video`（5 个 `$defs`）、`apply_timeline_edit`（10 个 `oneOf` 分支）以及 `sha256` 乐观锁正则。静态精简只能裁文字说明，裁不动结构，必须用按需召回折叠才能压到 `387` Token（`-99.0%`）。

### 2. 把 `libtv` 折叠进 `mcp_discover` + `mcp_invoke` 后，会不会丢失 `expectedRevision` 或 `$defs` 校验规则？
不会。当模型通过 `mcp_discover` 搜索“导出视频”或“更新节点边”时，`mcp-diet` 会动态返回最匹配工具的完整 Schema（包含全部 `$defs` 与 `idempotencyKey` 正则约束），只是不再在每一轮把其余 60 多个无关工具一并塞进上下文。

### 3. 为什么生成视频期间我只轮询了几次状态，Token 账单还是涨得很快？
一方面，`generate_video` 或 `run_agent` 执行经常超过 **5 分钟 Prompt Cache 存活窗口**，导致下一次状态轮询重新为 `38,413`（或 5 服务 `99,331`）Token 付费写入缓存；另一方面，`read_project` / `get_project_snapshot` 返回的完整节点图谱会在后续对话中不断重播。

### 4. 如果 `read_project` 或 `prepare_project_delivery` 返回超过 `16KB`，`hardfence` 会怎么处理？
`mcp-diet` 会在 `16KB`（`16,384 B`）处做确定性截断并提示模型改用更窄的查询（例如用 `read_node` 读取单个节点而非全画布快照）。若业务必须完整保留超长 JSON 返回体，可配合 **Terse** 或 Atlassian `mcp-compressor --shrinkfit` 使用。

---

## 相关评测与站内导航

- **全量总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[视频与创意类 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- **同品类深度评测**：[ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **语言目录**：[简体中文评测索引](../index.md)
