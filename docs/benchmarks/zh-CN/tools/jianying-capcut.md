# 剪映 / CapCut MCP（`jianying-mcp`）Token 消耗评测：20 个实装工具、文档字典陷阱与 94.2% 折叠优化

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/jianying-capcut.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [视频与创作类 MCP 横评](../roundups/video-mcp-token-benchmark.md) | [评测索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 开源，PyPI：`hardfence v1.1.3`，Official MCP Registry：[`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。为了保证这篇评测真正能帮到视频剪辑与 AI 工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（如仅支持本地 `stdio`、依赖 Python 3.11+、超 `16KB` 硬截断而非无损编码），并提供完全离线、0 联网的本地 CLI 复现审计命令（`uvx hardfence mcp-audit`）。

在中文短视频自动化管线中，开源项目 [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) 是最常被用于生成剪映本地草稿的 MCP 实现。经公开仓库 Python AST 确定性提取，其实际注册的 **20 个工具每轮消耗 6,718 原始 Token**（平均 **336 tok/工具**）。

`6,718` Token 的总量背后藏着一个典型的 FastMCP 反模式：`add_text_segment` 单个工具就占 **1,434 Token（占全服务 21.3%）**，因为它把 `style`、`clip_settings`、`border`、`background` 四个字典的 30 个嵌套键名全部写进中文 docstring，而在 JSON Schema 里只留了无类型 `object`。如果盲目做静态描述裁剪压到 `2,347` Token（`-65.1%`），模型就会丢掉全部字典规范；采用按需折叠（`mcp_discover`），才能平时稳在 **387 tok/轮（`-94.2%`）**、用时再加载完整字典契约。

---

## 数据来源边界与核心实测指标

| 指标维度 | 实测数值 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源标注** | **公开仓库实查估算**（`public_repo_extracted`） | 对公开仓库 FastMCP `@mcp.tool()` 源码执行 AST 确定性提取 |
| **证据引用** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)（commit `f312beac6091c9580e85edb4094878916b7b983d`，`jianyingdraft/tool/*.py`） | 统一公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **实际注册工具数** | **20 个** | 分布在 6 个模块（`draft`、`track`、`video`、`text`、`audio`、`utility`） |
| **原始 Schema 固定税（第一层）** | **6,718 tok/轮** | 中文多字节 UTF-8 文档显著抬高按字节折算密度 |
| **单工具平均体积** | **336 tok/工具** | 主要被 `add_text_segment`（1,434）与 `add_video_segment`（937）拉高 |
| **静态精简后体积** | **2,347 tok/轮**（`-65.1%`） | **单独使用有风险**：会裁掉嵌套在中文注释里的字典键名 |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮**（`-94.2%`） | `mcp_discover` + `mcp_invoke` 按需返回完整参数定义 |
| **膨胀诊断标签** | `Verbose prose`、`Deep schemas` | 平均描述 518.3 字符（18/20 多段长文档）；Schema 最大深度 `4` |

> **实查边界核验：** 直接核查 commit `f312beac6091c9580e85edb4094878916b7b983d` 的 `jianyingdraft/server.py` 与 `jianyingdraft/tool/*.py` 确认：**代码库仅实装 20 个工具，且没有任何贴纸工具**；虽然 `README.md` 提及 `add_text_bubble` 与 `add_text_effect`，但 `jianyingdraft/tool/text_tool.py` 中**并未实现这两个函数**。

---

## 架构拆解：20 个实装工具与“静态精简陷阱”

`jianyingdraft/tool/` 下的 6 个文件构成顺序草稿组装管线：

- **`draft_tool.py`（3）：** `rules`、`create_draft`、`export_draft`
- **`track_tool.py`（1）：** `create_track`
- **`video_tool.py`（8）：** `add_video_segment`、`add_video_animation`、`add_video_transition`、`add_video_keyframe`、`add_video_filter`、`add_video_background_filling`、`add_video_mask`、`add_video_effect`
- **`text_tool.py`（2）：** `add_text_segment`、`add_text_animation`
- **`audio_tool.py`（4）：** `add_audio_segment`、`add_audio_effect`、`add_audio_fade`、`add_audio_keyframe`
- **`utility_tool.py`（2）：** `find_effects_by_type`、`parse_media_info`

### `jianying-mcp` 最重 Top 5 工具拆账

| 排名 | 工具名称 | 原始 | 精简后 | 降幅 | Schema 与 Docstring 膨胀成因 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1,434** | **182** | -87.3% | **2,984 字符中文 docstring**内嵌 4 个 Python 默认字典（`style` 12 键、`clip_settings` 7 键、`border`/`stroke_style` 3 键、`background` 8 键，共 **30 个嵌套键**）+ 4 段 `Examples:`；Schema 仅标注 `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79.3% | **1,815 字符 docstring**：详述 `target_start_end` 与 `source_start_end` 重叠规则、`clip_settings` 默认字典、`ToolResponse` 返回及 4 段 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80.5% | **975 字符 docstring**：列出 11 种 `property_name`（`position_x/y`、`rotation`、`scale_x/y`、`uniform_scale`、`alpha`、`saturation`、`contrast`、`brightness`、`volume`）及互斥规则，而 Schema 中仅是普通 `string` |
| 4 | `add_audio_segment` | **463** | **174** | -62.4% | **599 字符 docstring**：说明 `target_start_end`、`source_start_end`、`speed`、`volume` 与 `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55.1% | **469 字符 docstring** + 10 个参数（`video_segment_id`、`mask_type`、`center_x/y`、`size`、`rotation`、`feather`、`invert`、`rect_width`、`round_corner`） |

### 为什么不能只靠静态删描述？
1. **`Dict[str, Any]` 注释契约陷阱（`add_text_segment`：`1,434 → 182`）**：`font`、`style`、`clip_settings`、`border`、`background` 在 Schema 里只有 `anyOf[object, null]`，全部 30 个子键定义只存在于中文 docstring。一刀切删成 120 字符会省下 87.3% Token，却让模型频繁写错参数键。
2. **深度 4 的 `anyOf` 嵌套**：`add_audio_effect`（`334 → 126`）与 `add_video_effect`（`208 → 111`）的 `Optional[List[Optional[float]]]` 会展开成 `anyOf → array → items → anyOf[number, null]` 4 层嵌套。

`hardfence mcp-diet` 平时把全部 20 个工具压至 **387 tok/轮（`-94.2%`）**，只在排版字幕时通过 `mcp_discover` 返回完整未截断的 `add_text_segment` 定义。

---

## 两层成本机制拆解：ID 串联长链路与 `limit=None` 目录

### 第一层：中文 UTF-8 密度与多服务叠加
单挂载 `jianying-mcp` 占 `6,718` Token；一旦并入多服务视频栈——例如参考 5 服务工作站基线（**193 工具 = 99,331 → 387 tok/轮，`-99.6%`**：`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471）或叠加 `comfy-mcp`（**39 工具 ≈ 19,341 tok/轮**）——首轮载荷与 5 分钟 Prompt Cache 过期重写入开销仍会迅速叠加。

### 第二层：`tools/call` 链式重播与 `limit=None` 倾泻
草稿链路需按顺序跨多轮串联：`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`，每步 `ToolResponse` JSON 都会写入上下文重播。更需警惕的是 **`find_effects_by_type(limit=None)`**（`381 → 117`）：覆盖 15 类特效/字体/动画资源，但 `limit` 默认 `None`（*"None表示返回全部"*），极易一次性倾泻全量资源目录；`add_text_animation` 出错时也会返回 `suggestions: all_suggestions` 全量数组。

---

## 6 款主流 MCP 省 Token 方案公平对比

| 方案名称 | 治理层级与传输 | 实测 / 公开节省幅度 | 核心优势 | 真实局限与适用边界 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一层（`managed-api`、`mcp_toolset`） | 初始省约 **85%**（Anthropic 工程基准） | 0 本地代理；原生守护缓存边界；按需展开完整 `add_text_segment` 注释 | 仅限 Anthropic API 与 Claude Code（Cursor/Codex/Antigravity 不可用）；仍传输全量定义；无第二层截断 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`） | 第一层（`stdio`、`streamable-http`、`sse` + OAuth） | 初始省 **70%–97%**；可选 `--shrinkfit`（>2 万字符） | Rust 核心（`Apache-2.0`）+ Python/TS 绑定；支持 HTTP/SSE/OAuth；可恢复 `--shrinkfit` | 依赖编译型 Rust/PyO3/napi-rs 二进制；无离线账单与缓存雪崩尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全（`stdio`、`streamable-http`、`sse`） | BM25 top-K 大幅降首轮（突破 40/128 工具上限） | Go 单二进制 + Web UI；TPA 投毒隔离与 SARIF 扫描 | 守护进程与审批流对本地草稿脚本偏重；不做第二层 JSON 无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层隔离（`stdio`、`streamable-http`、`sse`） | 取决于人工拆分 Workspace 粒度 | Docker/Node.js + Web GUI 隔离工作区与单工具开关 | 需 Docker + 数据库；工作区内不做每轮 BM25 折叠；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)**（`v0.52.2`） | 第二层（`stdio`，Python） | GitHub 载荷省 **59.1%**；冗余 JSON 省 **40%–80%+**；MCP 结果降 **22.6%** | 无损结构化序列化（`__terse_dict__`、`__terse_table__`）；可叠加在折叠代理下 | **不压缩第一层 `tools/list` Schema**；有一次性引导开销；需叠加折叠代理才省首轮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`v1.1.3`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计（`stdio`，Python `>=3.11`） | 剪映 MCP 降 **94.2%**（`6,718 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | 纯 Python 标准库（0 依赖、AST 审计 0 联网）；`<0.2ms` BM25 折叠；`16KB` 截断兜底 `limit=None` 爆库；离线尸检 | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；Python `>=3.11`；超 `16KB`（`16,384 B`）硬截断而非 Terse 式无损编码 |

---

## 场景选型决策表与 60 秒 CLI 自测

| 你的真实场景 | 推荐方案 | 原因 |
| :--- | :--- | :--- |
| **只用 Claude Code** | **Anthropic Tool Search（`defer_loading`）** | 原生省约 85% 并完整展开字典注释 |
| **在 Cursor / Codex / Claude 本地跑剪映草稿** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | 压至 `387 tok/轮`（`-94.2%`），保留 `style` 等 30 键说明并 `16KB` 护栏防爆库 |
| **混接远程 HTTP / OAuth MCP** | **Atlassian Labs `mcp-compressor`** | 兼容 Streamable HTTP、SSE、OAuth 与 `--shrinkfit` |
| **接入野生第三方开源剪辑插件** | **`mcpproxy-go`** | BM25 按需召回 + TPA 隔离与 SARIF 扫描 |
| **高频拉取 `find_effects_by_type` 全表且不截断** | **第一层折叠代理 + `Terse`** | 折叠压平首轮，Terse 无损压缩特效 JSON 数组 |

执行三条零联网命令，并要求 Agent 调用 `find_effects_by_type` 时显式传 `keyword` 与 `limit`：

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 高频问答 FAQ

### 1. `hey-jian-wei/jianying-mcp` 仓库包含贴纸或 `add_text_bubble` 工具吗？
不包含。经核验 commit `f312beac6091c9580e85edb4094878916b7b983d` 下的 `jianyingdraft/server.py` 与 `jianyingdraft/tool/*.py`，实际注册工具严格为 **20 个**，**没有贴纸工具**；`README.md` 列出的 `add_text_bubble` 与 `add_text_effect` 也并未在 `text_tool.py` 实现。

### 2. 为什么不能对 `jianying-mcp` 单独做激进的静态描述精简？
`add_text_segment`（`1,434` 原始 Token）把 `style`、`clip_settings`、`border`、`background` 写成无类型 `Optional[Dict[str, Any]]`，30 个嵌套键全写在中文 docstring 里。静态精简到 `182` Token 会删空这些契约；`mcp_discover` 既能平时省 **94.2%**（`6,718 → 387`），又能在用时返回完整说明。

### 3. 剪映 MCP 在第二层（`tools/call`）有哪些烧钱点？
一是顺序 ID 串联每步回传的 `ToolResponse` JSON 持续重播；二是 `find_effects_by_type` 默认 `limit=None`（返回全部）导致全量特效/字体目录倾泻。

### 4. 为什么仅 20 个工具的 `jianying-mcp` 会触发 `Deep schemas`？
FastMCP 把 `add_video_effect` 和 `add_audio_effect` 的 `Optional[List[Optional[float]]]` 展开成了深度 4 的 JSON Schema（`anyOf → array → items → anyOf[number, null]`）。

### 5. 这篇评测数据是本机实测还是公开仓库提取？
明确标注为**公开仓库实查估算**（`public_repo_extracted`），基于 `hey-jian-wei/jianying-mcp`（commit `f312beac6091c9580e85edb4094878916b7b983d`）确定性提取，与本机 5 服务基线（`193` 工具 = `99,331 → 387 tok/轮`）采用完全一致的 `schema_minifier.py` 公式。

---

## 相关评测延伸
- [50 个 MCP 工具 Token 消耗实测总表](../roundups/50-mcp-token-benchmark.md)
- [视频与创作类 MCP 省 Token 深度横评](../roundups/video-mcp-token-benchmark.md)
- [EditRoom MCP Token 消耗实测](../tools/editroom.md)
- [Adobe Premiere Pro MCP Token 消耗评测](../tools/premiere-pro.md)
- [DaVinci Resolve MCP Token 消耗实测](../tools/davinci-resolve.md)
- [全部评测索引](../index.md)
