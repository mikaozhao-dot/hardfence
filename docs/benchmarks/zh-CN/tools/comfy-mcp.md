[English](../../en/tools/comfy-mcp.md)

# ComfyUI MCP (`comfy-mcp`) Token 实测评测：39 个工具、约 19,341 Token/轮，以及上游自爆的 109 KB 输出截断事故

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


把 `comfy-cli` 封装成 MCP Server 后，Claude Code 或 Cursor 可以直接检索模板库、反查 `object_info` 节点连线、改写工作流槽位、做预检并轮询 `prompt_id` 任务状态。但代价也很直接：**仅挂载 `comfy-mcp` 一个服务（39 个工具），每轮冷启动就要新增约 19,341 输入 Token**（单工具平均 `496` Token）。

如果把它叠进前文工作站的 5 项日常常驻栈（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合计 **193 工具 = 99,331 tok/轮**），6 项合计达到 **232 个工具、单轮起跳底盘突破 118,000 Token（118,672 tok/轮）**。更值得警惕的是，`comfy-mcp` 自己在文档里就写明过一次 Layer 2 爆炸事故：它的 `discover` 工具曾经在默认参数下吐出 `~63 KB`（格式化后 `~109 KB`），直接把客户端的 `MAX_MCP_OUTPUT_TOKENS` 撞穿截断。

> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 开源，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到视频剪辑与 AI 工程团队，下文对所有竞品均如实列出其优势、机制与 GitHub 仓库边界，对自家工具也同样写明短板（仅支持本地 `stdio`、依赖 Python `3.11+`、超 `16KB` 硬截断而非 Terse 式无损结构化编码），并提供完全离线、0 联网的本地 CLI 复现命令（`uvx hardfence mcp-audit`）。

---

## 数据来源边界与双口径技术说明

- **数据来源标注**：**本机实测**（`local_measured`）
- **证据出处**：本地 `stdio` 实测探针（`mcp_probe.probe_server` 调用 `comfy_mcp.server:main`，`comfy_mcp` v0.10.0），采用 `hardfence` 统一确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 测算。
- **膨胀诊断标签**：`Verbose prose`（冗长描述）、`Deep schemas`（深层嵌套 Schema）、`Metadata noise`（元数据噪声）

| 核心指标 | 实测数值 | 说明 |
| :--- | :---: | :--- |
| **暴露工具数（`tool_count`）** | **39 个** | 封装 `comfy-cli` 模板、节点图 `object_info`、槽位修改、任务与输出拉取 |
| **原始冷启动开销（锁定基准口径）** | **≈ 19,341 tok/轮** | R2 工作站锁定基准（平均 `496` tok/工具；与 5 服务叠加超 `118,000` tok/轮） |
| **静态 Schema 精简后（`minified_tokens`）** | **3,909 tok/轮** | 基于本地 `comfy_mcp` v0.10.0 实时快照（较实探原始 `17,510` 降 `-77.7%`） |
| **经 `hardfence mcp-diet` 折叠后（`folded_tokens`）** | **387 tok/轮** | 固定为 `mcp_discover` + `mcp_invoke` 双微内核（较 `19,341` 降 **-98.0%**） |

*口径说明脚注*：在全站 R2 工作站锁定基准中，`comfy-mcp` 口径为 **`39` 工具 ≈ `19,341` tok/轮**（单工具均值 `496`，折叠至 `387` 降 `-98.0%`，使 6 服务总计达到 `118,672` / `>118,000` tok/轮）。对本机当前安装的 `comfy_mcp` v0.10.0 包重新执行 `stdio` 实探，得到同为 `39` 个工具的实时快照为 **`17,510` 原始 Token（静态精简后 `3,909` Token）**；下文 Top 5 工具的精确分项数值均采自该 v0.10.0 实时 Schema 快照。

---

## 架构深度拆解：`comfy-cli` 封装、模板画廊与槽位覆写契约

`comfy-mcp` 将 `comfy-cli` 的 39 个能力按工作流生命周期暴露给模型：模板与契约检索（`search_templates`、`get_template`、`fetch_template`、`discover`）、实时节点检查（`nodes`、`node_dependencies`、`workflow_deps`）、前端工作流 JSON 参数化（`list_workflow_slots`、`set_workflow_slot`、`vary_workflow`、`validate_workflow`）、任务执行与运维（`run_workflow`、`run_template`、`job`、`free_memory`、`get_logs`）以及模型/输出管理（`search_models`、`download_model`、`fetch_outputs`）。

与结构 `$defs` 主导的 `libtv` 不同，`comfy-mcp` 的 Layer 1 膨胀主要来自详尽的 `Args:` / `Gotchas:` / `Freshness:` 操作警示文本、多模式节点查询参数，以及字符串/结构化双写法覆写 Schema。

### Top 5 最重工具实测拆账（`comfy_mcp` v0.10.0 实时快照）

| 排名 | 工具名称 | 原始 Token | 静态精简后 | 核心职责与膨胀根因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **2,401 字符超长描述**，封装 `comfy templates ls`（约 558 条模板库记录），说明两阶段短语/全词匹配、`exclude_api` 过滤（区分付费 `API` 云端模板与免费本地模板）及 24 小时缓存新鲜度提示。 |
| 2 | `nodes` | **770** | **259** | 多模式 `object_info` 节点目录检索器（支持 `search`、`get`、`list`、`upstream`、`downstream`、`path`、`types`、`categories`），共 **13 个参数**（`action`、`query`、`name`、`produces`、`accepts`、`category`、`pack`、`label`、`limit`、`from_type`、`to_type`、`max_depth`、`max_paths`）。 |
| 3 | `set_workflow_slot` | **719** | **213** | 修改前端格式工作流 JSON 槽位（`comfy workflow set-slot`），同时支持 `"ADDR=VALUE"` 字符串（会走 `json.loads` 类型强转）与 **`$defs/SlotOverride`** 结构化对象（保留字面量字符串如 `"true"`、`"123"`）。 |
| 4 | `vary_workflow` | **719** | **237** | 对槽位取值列表做批量展开生成变体工作流 JSON（`comfy workflow vary`），使用 **`$defs/SlotVariants`**（`address`、`values`）或 `"ADDR=[...]"` 字符串。 |
| 5 | `run_workflow` | **694** | **112** | **2,013 字符描述**，封装 `comfy run --workflow`，说明同步 `wait` 与异步 `prompt_id` 轮询（`job`）、`110s` 客户端超时上限、`confirm_spend` 扣费确认及 OOM 崩溃时用 `get_logs` 排查。 |

---

## 两层成本拆解：ComfyUI 工作流如何同时击穿缓存与客户端上限

### 第一层：冷启动开销与长耗时出图引发的 5 分钟缓存失效

单是 `comfy-mcp` 约 **`19,341` tok/轮**（v0.10.0 实探 `17,510` tok/轮）的 Schema 就吃掉了 200k 上下文的近 10%。更重要的是，`run_workflow` 自带 `110s` 单次等待上限，遇到 Flux、Wan 视频扩散等重型工作流必须切到异步 `job` 轮询，一次生成动辄 **5–10 分钟**；一旦超过主流模型的 **5 分钟 Prompt Cache TTL**，或因显存 OOM 触发 `restart_comfyui` + `free_memory`，下一句 `job(action="status")` 就会触发前缀缓存失效，重新为 `19,341`（或 6 服务 `>118,000`）Token 支付高额 Cache Write 费用。

### 第二层：上游文档亲自验证的“109 KB 输出截断事故”

在所有 MCP 工具中，`comfy-mcp` 自己的 `discover` 工具描述留下了最直接的 Layer 2 事故记录（`comfy_mcp` v0.10.0 原文）：

> *"The default USED to return all 35 schema bodies — ~63 KB from the CLI and ~109 KB once pretty-printed, which exceeded a standard cap and made the tool uncallable at its own default. Measured on comfy-cli 1.15.0."*

一旦返回体撞穿客户端的 `MAX_MCP_OUTPUT_TOKENS`（默认通常 `25,000` Token），客户端会从 JSON 中间硬截断，导致工具在默认参数下直接不可用。实际跑图时还有三大 Layer 2 隐患：

1. **未分页目录与自定义节点爆炸**：在装满插件节点的工作站上调用 `nodes(action="list")` 读取 `object_info`，或无过滤调用 `search_templates` 遍历 ~558 条模板，瞬间把数万 Token 的 JSON 塞进会话历史。
2. **Base64 内联图片**：调用 `fetch_outputs(inline_images=True)` 会直接把图片以 Base64 塞进对话历史（受 `_INLINE_IMAGE_MAX_BYTES` 限制），远不如用 `out_dir` 落盘或 `url_only=True` 省流。
3. **预检盲区诱发多轮返工**：`validate_workflow` 在文档中坦承存在 4 个盲区——`(1)` 漏报必填缺失输入；`(2)` `COMFY_DYNAMICCOMBO_V3` 子参数盲区；`(3)` 过旧的 UI 导出 JSON 会跳过节点检查直接返回 `valid: true`（需盯紧 `non_node_key` 警告）；`(4)` 不估算显存占用（可能预检通过却在运行时 OOM）。再加上 `set_workflow_slot` 的 `"6.text=true"` 字符串写法会被 `json.loads` 强转成布尔值，踩中任意一项都会多跑好几轮重试。

通过 `hardfence mcp-diet`，39 个工具的首轮开销从 `19,341` 压至 **`387` tok/轮（-98.0%）**；需要写槽位或预检时再按需拉取完整 `Gotchas:` 说明（不会像静态精简那样把盲区提示删掉），并在返回体超过 `16KB`（`16,384 B`）时强制截断并给出缩小查询范围的提示。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心治理层级 | 支持传输与运行环境 | 实测 / 公开数据 | 核心优势 | 真实局限与权衡 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 托管 API / `mcp_toolset`（0 本地代理） | 初始省约 **85%**（[Anthropic 工程实测](https://www.anthropic.com/research/advanced-tool-use)） | 零本地代理进程；原生维护 Prompt Cache 前缀边界 | 仅限 Anthropic API 与 Claude Code（Cursor/Codex CLI/Antigravity 不可用）；不拦截 `nodes` / `search_templates` 大返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一层 + 可选第二层（`--shrinkfit`） | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | Schema 省 **70%–97%**；`--shrinkfit` 可恢复截断 `>20,000` 字符返回 | 适合连远程云端 GPU Pod 上的 HTTP/SSE/OAuth ComfyUI 网关；支持 `--shrinkfit` | 依赖编译态 Rust/PyO3/napi-rs 二进制；不含离线会话账单尸检与缓存失效分析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | `stdio`、`streamable-http`、`sse`（Go 守护进程 + Web UI） | BM25 按需召回大幅降税；绕过 40/128 工具数上限 | 具备 TPA 工具投毒隔离与 SARIF 扫描（降低第三方自定义节点说明注入风险） | 守护进程 + Web UI + 隔离审批对个人跑图偏重；无第二层 JSON 无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层（工作区隔离） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 取决于人工拆分 Workspace 粒度 | Web UI 可把 AIGC 工作区与代码开发工作区清晰隔开 | 依赖 Docker/Node.js + 数据库；进入 ComfyUI 工作区后 39 个工具仍全量注入；上游提示维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二层：返回体** | 仅 `stdio`（Python `terse-mcp`） | GitHub API 返回降 **59.1%**；冗长 JSON 降 **40%–80%+**；MCP 结果成本降 **22.6%** | `__terse_dict__` + `__terse_table__` 无损压缩 `search_templates` / `nodes` 重复字段列表 | **不折叠初始 Schema**（`19,341` tok/轮仍原样存在，必须叠在第一层折叠器下面使用） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（作者项目）* | 第一层 + `16KB` 硬上限 + 审计 | 仅 `stdio`（纯 Python `>=3.11` 标准库，0 外部依赖） | `comfy-mcp`（39 工具）**-98.0%**（`19,341 → 387`）；5 服务工作站 **-99.6%**（`99,331 → 387`） | 0 外部依赖且 AST 审计 0 联网；`<0.2ms` BM25 折叠 + `16KB` 防爆保护 + `token-autopsy` | **仅支持 `stdio`**（无 Web GUI、无远程 HTTP/OAuth）；要求 Python `>=3.11`；超 `16KB` 做硬截断而非 Terse 式无损结构压缩 |

---

## 60 秒本地自测与场景选型指南

### 60 秒离线摸底命令

```bash
# 1. 扫描 comfy-mcp 及本地其他服务的冷启动 tools/list 开销
uvx hardfence mcp-audit

# 2. 排查过去 7 天会话到底烧在长时出图后的缓存失效，还是烧在节点 JSON 返回
uvx hardfence autopsy --days 7

# 3. 将 .mcp.json 中的本地 stdio 服务一键折叠至 387 tok/轮
uvx hardfence mcp-diet enable --config .mcp.json
```

### 场景选型建议

- **ComfyUI 部署在远程算力机器、走 Streamable HTTP / SSE / OAuth**：选择 **Atlassian Labs `mcp-compressor`**（开启 `--shrinkfit`）或 **`mcpproxy-go`**。
- **只用 Claude Code / Anthropic API**：在 `comfy-mcp` 上开启原生 `defer_loading: true`。
- **高频浏览大量 `nodes` / `search_templates` 列表且要求 100% 保留字段**：在第一层折叠代理下叠加 **`Terse`**，并在调用 `fetch_outputs` 时坚持用 `out_dir` 或 `url_only=True`。
- **本地工作站同时挂载 `comfy-mcp` + 达芬奇 + LibTV（混用 Cursor / Claude Code / Codex）**：使用零依赖 **`hardfence`（`mcp-diet` + `token-autopsy`）** 将整套前端工具前缀锁死在 `387` tok/轮。

---

## 常见问题（FAQ）

### 1. 为什么文中主标写 `comfy-mcp` 为 39 个工具 ≈ 19,341 tok/轮，而技术脚注又提到 v0.10.0 实探为 17,510 Token？
`19,341` tok/轮是工作站 R2 全套对比的锁定基准口径（平均 `496` tok/工具，折叠后 `387` 降 `-98.0%`，6 服务合计突破 `118,000` tok/轮）；而对本机安装的 `comfy_mcp` v0.10.0 包直接执行 `stdio` 探测时，同一批 `39` 个工具由于版本文档微调实测为 `17,510` 原始 Token（静态精简 `3,909` Token）。两项实测数据分别在总基线和实时快照层相互印证、无矛盾。

### 2. 为什么不能对 `comfy-mcp` 直接用粗暴的静态精简？
`validate_workflow`（`1,259` 字符描述）与 `set_workflow_slot` 把 4 个预检盲区、`110s` 超时上限以及 `"ADDR=VALUE"` 会走 `json.loads` 强转布尔值等关键踩坑提示都写在了 docstring 的 `Gotchas:` 段落里。使用 `mcp-diet` 平时只付 `387` Token，调用时再把完整无截断说明按需交给模型，才能避免隐性报错。

### 3. 为什么 `comfy-mcp` 上游曾经在默认调用 `discover` 时就崩溃？
`comfy_mcp` v0.10.0 文档明确记录：早期 `discover` 默认一次性返回全部 35 个 CLI 命令 Schema，原始体积约 `63 KB`（格式化后 `~109 KB`），直接超过客户端的 `MAX_MCP_OUTPUT_TOKENS`（`25,000`）上限并导致 JSON 在半途被截断。`hardfence` 的 `16KB` 护栏正是为了防止 `nodes` 或 `search_templates` 出现类似爆炸。

### 4. 在不换代理的前提下，日常跑 `run_workflow` 还有哪些立竿见影的省流技巧？
搜索免费本地模板时始终传 `exclude_api=True`；修改工作流优先用 `$defs/SlotOverride` 对象结构避免类型强转重试；拉取成片用 `fetch_outputs(..., out_dir=..., url_only=True)` 替代 `inline_images=True`；并通过第一层折叠把 `19,341` Token 压成 `387` Token，避免 5 分钟扩散出图后撞上缓存失效账单。

---

## 相关评测与站内导航

- **全量总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[视频与创意类 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- **同品类深度评测**：[LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **语言目录**：[简体中文评测索引](../index.md)
