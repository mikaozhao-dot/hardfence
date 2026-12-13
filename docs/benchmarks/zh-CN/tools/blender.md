# Blender MCP（`blender-mcp`）Token 消耗实测：官方 26 工具、RST 文档膨胀与 93.0% 折叠优化

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/blender.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [视频与创作类 MCP 横评](../roundups/video-mcp-token-benchmark.md) | [评测索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 开源，PyPI：`hardfence v1.1.3`，Official MCP Registry：[`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。为了保证这篇评测真正能帮到 3D 美术与 AI 工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（如仅支持本地 `stdio`、依赖 Python 3.11+、超 `16KB` 硬截断而非无损编码），并提供完全离线、0 联网的本地 CLI 复现审计命令（`uvx hardfence mcp-audit`）。

提到“Blender MCP”，很多人会联想到接了 Polyhaven 或 Sketchfab 的社区资产插件。但在本机对 Claude Desktop 官方扩展 **Blender Lab `blender-mcp`**（`ant.dir.gh.blender.blender-mcp`）执行真实 `stdio` 探测后，看到的是一套截然不同的工程化 **26 工具架构**：每轮固定消耗 **5,551 原始 Token**（平均 **214 tok/工具**）。

更出乎意料的是，官方 `blender-mcp` 首轮最大的开销并非 3D 几何参数，而是**仅仅 3 个内置 RST 文档检索工具**（`get_python_api_docs`、`search_manual_docs`、`search_api_docs`）——它们就占了 **1,767 Token（31.8%）**，再加上 Pydantic 生成的 `title`/`outputSchema`/`annotations` 元数据噪声及交互式/`*_for_cli` 成对拆分。经 `hardfence mcp-diet` 折叠后，首轮开销压至 **387 tok/轮（`-93.0%`）**。

---

## 数据来源边界与核心实测指标

| 指标维度 | 实测数值 | 口径说明 |
| :--- | :--- | :--- |
| **数据来源标注** | **本机实测**（`local_measured`） | 通过 `mcp_probe.probe_server` 对本机 `stdio` 进程真实探测 |
| **证据引用** | Claude Desktop Extension `ant.dir.gh.blender.blender-mcp`（Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp)，扩展 `v1.0.1` / 包 `v1.0.0`，`GPL-3.0-or-later`） | 统一公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **暴露工具总数** | **26 个** | 交互式 + `--background` CLI `bpy`、RST 文档、`.blend` 诊断、场景/视口 |
| **原始 Schema 固定税（第一层）** | **5,551 tok/轮** | 仅 3 个 RST 文档工具即占 `1,767` Token（`31.8%`） |
| **单工具平均体积** | **214 tok/工具** | 受 `get_python_api_docs`（806）与全套 Pydantic 元数据拉高 |
| **静态精简后体积** | **1,982 tok/轮**（`-64.3%`） | 剥离 `title`、`outputSchema`、`annotations` 与长 RST 检索说明 |
| **折叠后开销（`hardfence mcp-diet`）** | **387 tok/轮**（`-93.0%`） | 固定 `mcp_discover` + `mcp_invoke` 双微内核 |
| **膨胀诊断标签** | `Verbose prose`、`Redundant enums`、`Metadata noise` | 含 `56` 个 `title`、`24/26` `outputSchema`、`26/26` `annotations` 及 22 项枚举 |

> **生态版本边界说明：** 本次实测对象为 **Blender Lab 官方 `blender-mcp`**（`https://projects.blender.org/lab/blender_mcp`），其 26 个已核验工具中**不包含任何** Polyhaven、Sketchfab、Hyper3D Rodin 或混元 3D 接口。社区分支 `ahujasid/blender-mcp` 属于独立的第三方资产聚合实现，本文不将其工具混入本次 26 工具实测口径。

---

## 架构拆解：官方 26 工具分布与三类膨胀源

Blender Lab `blender-mcp` 将 26 个工具分为六组：

1. **Python `bpy` 执行（2）：** `execute_blender_code`（连接交互式插件返回 `result` 字典）与 `execute_blender_code_for_cli`（`blender --background <blend_file>`）。
2. **内置 RST 文档检索（3）：** `get_python_api_docs`、`search_manual_docs`、`search_api_docs`。
3. **`.blend` 工程诊断——交互式 + `*_for_cli` 双套配对（10）：** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` 及 5 个 `*_for_cli` 镜像。
4. **场景图结构检视（2）：** `get_objects_summary`、`get_object_detail_summary`。
5. **视口截图、布局与出图（5）：** `get_screenshot_of_area_as_image`、`get_screenshot_of_window_as_image`、`get_screenshot_of_window_as_json`、`render_thumbnail_to_path`、`render_viewport_to_path`。
6. **工作区跳转（4）：** `jump_to_tab_by_name`、`jump_to_tab_by_space_type`、`jump_to_view3d_object_by_name`、`jump_to_view3d_object_data_by_name`。

### Blender Lab `blender-mcp` 最重 Top 5 工具拆账

| 排名 | 工具名称 | 原始 | 精简后 | 降幅 | 膨胀成因拆解 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90.1% | **2,459 字符文档**：详述 `*` / `X.*` 通配语法与 6 种 `kind` 返回态（`exact` 含 32 KB 截断、`namespace`、`definition`、`partial`、`suggestions`、`missing`）+ `outputSchema` & `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76.5% | **1,065 字符文档**：解释内置用户手册 RST 分词、停用词剔除、`context` 与 `index` 章节扩展 + `outputSchema` & `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76.3% | **1,074 字符文档**：镜像覆盖 Python API RST 全文检索说明 + `outputSchema` & `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33.9% | **22 项 `area_ui_type` 枚举**（`VIEW_3D` 至 `PREFERENCES`）+ `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71.0% | **345 字符文档**说明 `bpy`、`result` 字典及后台模式禁用说明 + `outputSchema` + `annotations`（`destructiveHint: true`） |

三大成因共同解释了 `5,551 → 1,982`（`-64.3%`）的精简空间：RST 检索指南（`1,767` Token = `31.8%`）、FastMCP 元数据（`56` 个 `title`、`24/26` `outputSchema`、`26/26` `annotations`），以及 6 对交互式/`*_for_cli` 镜像工具。

---

## 两层成本机制拆解：多服务叠税与场景树/截图载荷

### 第一层：3D + AIGC 管线叠加与渲染缓存击穿
将 Blender（`5,551`）与 [`comfy-mcp`](../tools/comfy-mcp.md)（`39` 工具 ≈ `19,341 tok/轮` 锁定基线；本机 `v0.10.0` 探测 `17,510` Token）并列挂载即超 `24,800 tok/轮`；若纳入 5 服务工作站基线（**193 工具 = 99,331 → 387 tok/轮，`-99.6%`**：`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471），首轮静态 Schema 飙破 `104,000` Token。Cycles/EEVEE 视口渲染（`render_viewport_to_path`）极易超过 **5 分钟 Prompt Cache TTL**，触发全量缓存重建计费。

### 第二层：`tools/call` 返回体膨胀要点
- **`get_objects_summary` 与 `get_object_detail_summary`**：复杂场景会倒出完整集合层级树、变换、修改器、约束与材质链接。
- **`get_screenshot_of_area_as_image` 与 `get_screenshot_of_window_as_image`**：默认 `size_limit_in_bytes=0`，直接把整张 base64 PNG 写入对话历史；日常校验优先用 `render_thumbnail_to_path` 或 `get_screenshot_of_window_as_json`。
- **`get_python_api_docs` 与 `search_*_docs`**：分别可达 **32 KB** RST + `examples`（`{path, content}`），或默认 `max_results=20` 配合 `index` 扩至整章。
- **`execute_blender_code`**：`bpy` 塞入 `result` 字典的数据会原样写进上下文并跨轮重播。

---

## 6 款主流 MCP 省 Token 方案公平对比

| 方案名称 | 治理层级与传输 | 实测 / 公开节省幅度 | 核心优势 | 真实局限与适用边界 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一层（`managed-api`、`mcp_toolset`） | 初始省约 **85%**（Anthropic 工程基准） | 0 本地代理；原生守护缓存边界；提升选型准确率 | 仅限 Anthropic API 与 Claude Code（Cursor/Codex/Antigravity 不可用）；仍传输全量定义；无第二层截断 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`） | 第一层（`stdio`、`streamable-http`、`sse` + OAuth） | 初始省 **70%–97%**；可选 `--shrinkfit`（>2 万字符） | Rust 核心（`Apache-2.0`）+ Python/TS 绑定；支持 HTTP/SSE/OAuth；可恢复 `--shrinkfit` | 依赖编译型 Rust/PyO3/napi-rs 二进制；无离线账单与缓存雪崩尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全（`stdio`、`streamable-http`、`sse`） | BM25 top-K 大幅降首轮（突破 40/128 工具上限） | Go 单二进制 + Web UI；TPA 投毒隔离与 SARIF 扫描 | 守护进程与审批流对单机 3D 创作偏重；不做第二层 JSON 无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层隔离（`stdio`、`streamable-http`、`sse`） | 取决于人工拆分 Workspace 粒度 | Docker/Node.js + Web GUI 隔离工作区与单工具开关 | 需 Docker + 数据库；工作区内不做每轮 BM25 折叠；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)**（`v0.52.2`） | 第二层（`stdio`，Python） | GitHub 载荷省 **59.1%**；冗余 JSON 省 **40%–80%+**；MCP 结果降 **22.6%** | 无损结构化序列化（`__terse_dict__`、`__terse_table__`）；可叠加在折叠代理下 | **不压缩第一层 `tools/list` Schema**；有一次性引导开销；需叠加折叠代理才省首轮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`v1.1.3`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计（`stdio`，Python `>=3.11`） | Blender 降 **93.0%**（`5,551 → 387`）；5 服务工作站降 **99.6%**（`99,331 → 387`） | 纯 Python 标准库（0 依赖、AST 审计 0 联网）；`<0.2ms` BM25 折叠；`16KB` 护栏防 32 KB RST/场景爆库；离线尸检 | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；Python `>=3.11`；超 `16KB`（`16,384 B`）硬截断而非 Terse 式无损编码 |

---

## 场景选型决策表与 60 秒 CLI 自测

| 你的真实场景 | 推荐方案 | 原因 |
| :--- | :--- | :--- |
| **只在 Claude Desktop / Claude Code 调用 `blender-mcp`** | **Anthropic Tool Search（`defer_loading`）** | 零中间件原生省约 85% |
| **跨客户端（Cursor + Claude + Codex）跑 Blender + ComfyUI** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | `blender-mcp` `5,551 → 387`（`-93.0%`），配合 `comfy-mcp`（39 工具，`19,341 → 387`）并用 `16KB` 护栏兜底 |
| **本地 Blender 混接远程 HTTP / OAuth 资产服务** | **Atlassian Labs `mcp-compressor`** | 原生兼容 Streamable HTTP、SSE、OAuth 与 `--shrinkfit` |
| **工作室接入第三方社区 3D / 游戏引擎插件** | **`mcpproxy-go`** | BM25 按需加载 + TPA 隔离与 SARIF 扫描 |
| **无损检视大型 `get_objects_summary` 场景层级 JSON** | **第一层折叠代理 + `Terse`** | 折叠压低首轮，Terse 将集合/物体 JSON 压缩 40–80%+ |

三条纯离线命令（0 联网）即可排查本地 3D 管线并开启折叠：

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 高频问答 FAQ

### 1. 为什么这篇 Blender MCP 评测里没有 Polyhaven、Sketchfab 或 Hyper3D Rodin？
因为本机实测的是 **Blender Lab 官方 `blender-mcp`**（`ant.dir.gh.blender.blender-mcp`，`https://projects.blender.org/lab/blender_mcp`），其 26 个工具聚焦在 `bpy` 执行、内置 RST 文档、`.blend` 诊断、场景摘要、截图/渲染与工作区切换，**不含任何资产市场工具**；Polyhaven/Sketchfab/Hyper3D 属于社区分支 `ahujasid/blender-mcp`。

### 2. 为什么 3 个文档工具就占了 Blender MCP 31.8% 的 Token？
`get_python_api_docs`（`806`）、`search_manual_docs`（`481`）与 `search_api_docs`（`480`）把检索语法、停用词策略和 6 种返回态说明写进描述，叠加 `outputSchema` 与 `annotations` 合计达 `1,767 / 5,551 = 31.8%`。

### 3. 为什么 `blender-mcp` 会有 6 对 `*_for_cli` 镜像工具？
交互式工具连接运行中的 Blender 插件，而 6 个 `*_for_cli` 镜像接收 `blend_file` 走 `blender --background`。成对拆分将工具数推高到 26 个并复制了全部 Pydantic 元数据。

### 4. Blender MCP 在第二层（`tools/call`）最容易在哪些地方爆上下文？
`get_objects_summary`（集合树）、`get_object_detail_summary`（修改器/约束/材质）、`get_python_api_docs`（最高 32 KB RST）、`search_*_docs`（默认 20 条且可按 `index` 扩至整章），以及 `size_limit_in_bytes=0` 回传的 PNG 截图。

### 5. `hardfence mcp-diet` 折叠后还能保留 `area_ui_type` 的 22 项枚举吗？
可以。`mcp-diet` 平时把 26 个工具从 `5,551` 压至 `387 tok/轮`（`-93.0%`）；调用 `mcp_discover("screenshot area")` 时会按需取回包含全部 22 项 `area_ui_type` 枚举的完整 Schema。

---

## 相关评测延伸
- [50 个 MCP 工具 Token 消耗实测总表](../roundups/50-mcp-token-benchmark.md)
- [视频与创作类 MCP 省 Token 深度横评](../roundups/video-mcp-token-benchmark.md)
- [ComfyUI MCP（`comfy-mcp`）Token 消耗实测](../tools/comfy-mcp.md)
- [Unity MCP Token 消耗评测](../tools/unity.md)
- [Unreal Engine MCP Token 消耗评测](../tools/unreal-engine.md)
- [全部评测索引](../index.md)
