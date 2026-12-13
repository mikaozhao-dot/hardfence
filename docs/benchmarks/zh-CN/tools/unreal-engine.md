[English](../../en/tools/unreal-engine.md)

# Unreal Engine MCP（`flopperam/unreal-engine-mcp`）Token 消耗深度评测：蓝图文档内嵌 QA 清单、程序化建筑膨胀与节点图倾倒陷阱

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`；GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。为保证评测客观中立，下文对全部 6 套方案均如实呈现技术优势与短板，对 `hardfence` 自身局限亦不回避，并提供可纯离线本地复现的审计命令 `uvx hardfence mcp-audit`。

单看账面数字，[`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) 的 **43 个工具** 共计 **11,588 raw tokens**（单工具均值 **269 tokens**），似乎远没有达芬奇或 Unity 那么惊人。但拆解其提取出的完整 Schema 后，会发现它把两种极具代表性的 MCP 膨胀病集中到了同一个服务里：**蓝图（Blueprint）工具描述中硬塞了大段内部 QA 验收清单**，外加 **十余个单用途程序化建筑生成工具横向铺开**；而在实际运行时，蓝图解析工具默认全开布尔开关又极易在第二层倾倒出数万字节的节点连线 JSON。

使用契约保留式压缩后，Unreal MCP 的首轮 Schema 可压至 **6,193 tokens（保留 `53.4%`）**；若通过按需 BM25 折叠，则进一步收敛至 **387 tokens/轮（降幅 `-96.7%`）**。

---

## 一、数据来源边界与核心实测指标

| 指标维度 | 核验数值 / 来源说明 |
| :--- | :--- |
| **数据来源标注** | **公开仓库实查估算**（`public_repo_extracted`） |
| **证据引用（`evidence_ref`）** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp)（commit `b1b495b7c396002108ecf5fed7853e5799be834c`，`Python/unreal_mcp_server_advanced.py`） |
| **暴露工具数（`tool_count`）** | **43 个工具** |
| **原始 Schema 开销（`raw_tokens`）** | **11,588 tokens/轮**（单工具均值 **269 tokens**） |
| **压缩后 Schema（`minified_tokens`）** | **6,193 tokens**（占原始体积 **`53.4%`**，削减 `46.6%`） |
| **按需折叠后（`hardfence mcp-diet`）** | **387 tokens/轮**（较原始体积 **`-96.7%`**） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`（冗长散文）、`Tool sprawl`（工具蔓延） |
| **Token 统一估算公式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **核验边界说明**：`unreal-engine` 指标为**公开仓库实查估算**，直接从上述固定 commit 的 `Python/unreal_mcp_server_advanced.py` 提取完整工具 Schema 计算得出。

在真实的多工具创作工作站上，我们 5 项常驻基准服务（`davinci-resolve` 37 / `39,780`、`libtv` 70 / `38,413`、`chrome-devtools` 33 / `9,165`、`editroom` 44 / `8,502`、`gbrain` 9 / `3,471`）的 **193 个工具合计已占用 99,331 tok/轮**（经 `hardfence mcp-diet` 折叠后仅 **387 tok/轮，`-99.6%`**），叠加上 `comfy-mcp`（**39 工具 ≈ 19,341 tok/轮**，v0.10.0 实探 `17,510` tok）更突破 11.8 万。Unreal 的 `11,588` tok 会直接叠加在这套已经拥挤的上下文前缀之上。

---

## 二、第一层成本拆解：两大典型膨胀病灶

逐一排查 `unreal-engine.json` 全部 43 个工具，可以明显看到 **仅排名前 3 的蓝图工具就吞掉了 `4,374` tokens，占整套服务原始开销的 `37.7%`**：

| 排名 | 工具名 | 原始 Token | 压缩后 Token | 保留比例 | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1,888** | **522** | `27.6%` | 4,823 字符文档内嵌内部 QA 验收清单（`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`）+ 23 属性（20 处 `anyOf`） |
| 2 | `add_node` | **1,277** | **201** | `15.7%` | 3,771 字符文档内联罗列 6 大类共 23 种 `K2Node` 节点类型 |
| 3 | `set_node_property` | **1,209** | **304** | `25.1%` | 3,157 字符文档详述 Phase 1–3 语义动作与 4 段代码示例 + 14 属性（10 处 `anyOf`） |
| 4 | `create_suspension_bridge` | **548** | **296** | `54.0%` | 960 字符说明 + 13 个建筑参数（`span_length`、`cable_sag_ratio`、`dry_run` 等） |
| 5 | `create_aqueduct` | **529** | **277** | `52.4%` | 963 字符说明 + 13 个高架渠结构参数（`arches`、`tiers`、`pier_width`、`dry_run` 等） |

### 病灶 1：把内部 QA 测试记录与 `K2Node` 手册直接写进 `description`
与 Unity `manage_physics`（散文压缩仅砍掉 7.3%）不同，Unreal 前三大蓝图工具的臃肿几乎全来自超大篇幅说明文本。尤其是 `set_blueprint_variable_properties`，把面向开发者的版本验收日志（包含 `✅ PASS`、`⚠️ NOT returned by get_variable_details()`、`❌ UNRESOLVED` 以及完整的 `/Script/...` 引擎枚举路径）全部塞进工具描述，导致每轮对话都要被迫重播近两千 Token。经过压缩后，这 3 个工具从 **4,374 tok 骤降至 1,027 tok（`-76.5%`）**；但其余 40 个工具仍使全服留存 **6,193 tokens（`53.4%`）**。

### 病灶 2：十余个程序化建筑工具横向蔓延 + 历史遗留字段
43 个工具中包含十几个高度细分的世界搭建生成器：`create_pyramid`、`create_wall`、`create_tower`、`create_staircase`、`construct_house`、`construct_mansion`、`create_arch`、`create_maze`、`create_town`、`create_castle_fortress`、`create_suspension_bridge`（`548` raw）与 `create_aqueduct`（`529` raw）——部分描述里甚至带着 `"perfect for dramatic TikTok reveals"` 这类演示文案；此外，`get_actors_in_level` 中还残留了早期版本遗留的无用参数 `random_string`。当团队只在调 UE5 蓝图逻辑、组件绑定或角色移动时，每轮都在为“造金字塔/悬索桥/高架渠”的 Schema 买单。使用 BM25 按需折叠后，全服降至 **387 tokens/轮（`-96.7%`）**，只有明确造场景时才会按需检索建筑工具。

---

## 三、第二层成本拆解：蓝图图谱工具的“默认全开”陷阱

在 UE5 实际开发会话中，比首轮 `11,588` tok 更致命的是 **`tools/call` 返回体倾倒**：

- **`read_blueprint_content`（`322` raw tokens）**：暴露的 5 个开关参数——`include_event_graph`、`include_functions`、`include_variables`、`include_components`、`include_interfaces`——**全部默认为 `true`**。只要不显式关掉不需要的分支，模型一调就会把整张蓝图连同事件图节点全量吐入上下文。
- **`analyze_blueprint_graph`（`287` raw tokens）**：`include_node_details`、`include_pin_connections`、`trace_execution_flow` **同样全部默认 `true`**。复杂工程蓝图动辄上百个 `K2Node` 与密集引脚连线数组，单次返回就是巨型重复结构 JSON，随后每一轮提问都在会话历史里滚雪球重播。
- **`get_blueprint_function_details`（默认 `include_graph=true`）与未分页的 `get_actors_in_level`**：在大型关卡中不加过滤直接拉取 Actor 列表，同样会瞬间塞满窗口。

**实操治理建议**：在 Prompt 或工作流规则里要求只读取目标分支（如 `include_event_graph=false`，或按 `function_name` 精确查询），并配合 **Terse** 对重复 `K2Node`/引脚数组做 `40%–80%+` 无损压缩，或启用 **`hardfence mcp-diet` 的 `16KB`（`16,384 B`）硬截断护栏**，防止单次蓝图读取直接打穿上下文窗口。

---

## 四、6 套主流 MCP 省 Token 方案公平横评

| 方案名称 | 核心治理层级 | 支持客户端与传输协议 | 实测 / 公开节省幅度 | 真实短板与前置门槛 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一层：Schema | 仅 Anthropic API 与 Claude Code | 初始省约 **~85%**（`defer_loading: true`） | 绑定 Claude 生态，无法用于 Cursor / Codex / Antigravity；不压缩第二层蓝图大返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`，Apache-2.0） | 第一层 + 可选超长截断 | 全客户端（`stdio`、`streamable-http`、`sse`、OAuth） | 初始省 **70%–97%**（`get_tool_schema` + `invoke_tool`；可选 `--shrinkfit` >20k 字符） | 依赖 Rust/PyO3/napi-rs 原生编译组件；缺乏离线会话缓存雪崩账单尸检能力 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第一层 + 安全隔离 | 全客户端（`stdio`、`streamable-http`、`sse`） | BM25 按需检索 + 工具投毒攻击（TPA）隔离与 SARIF 扫描 | 常驻 Go 守护进程、Web UI 与审批流对单兵开发者偏重；不做第二层无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 工作区级物理隔离 | 全客户端（`stdio`、`streamable-http`、`sse`） | 通过 Web GUI 将 UE5 隔离为独立 Workspace | 需 Docker / Node.js 与数据库支撑；工作区内部不做每轮折叠；上游 README 提示维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`，MIT） | **第二层：返回体** | 任意 `stdio` 客户端（可串联叠加） | 重复结构 JSON 无损压缩 **40%–80%+**（GitHub API 实测 `59.1%`） | **不折叠第一层 Schema**——单用时 Unreal 的 `11,588` tok 首轮基础税一分不减 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`，MIT，`v1.1.3`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | 任意 `stdio` MCP 客户端 | **`11,588 → 387` tok/轮（`-96.7%`）**，`<0.2ms` BM25 + `16KB` 护栏 + 离线尸检 | **仅支持本地 `stdio`**（无 Web UI、无远程 HTTP/OAuth）；强制要求 **Python >=3.11**；超长返回做 `16KB` 硬截断而非 Terse 无损编码 |

---

## 五、60 秒本地自测与场景选型建议

```bash
# 1. 纯离线扫描本机 Unreal 及全部 stdio MCP 的首轮 Schema 开销
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话日志：分清账单是烧在缓存失效还是蓝图大 JSON 重播
uvx hardfence autopsy --days 7
```

| 你的 Unreal Engine 开发场景 | 推荐选型组合 |
| :--- | :--- |
| 仅使用 Claude Code / Anthropic API，不想装任何本地代理 | **Anthropic 原生 `defer_loading: true`**（同时手动限制蓝图查询开关） |
| 混用 Cursor / Claude Code / Codex / Antigravity 的本地 `stdio` 工作流 | **`hardfence`**（`387` tok/轮 + `16KB` 护栏 + `token-autopsy`）或 **`mcp-compressor`** |
| 需要频繁读取完整复杂蓝图节点图与关卡 Actor 列表，且不能丢尾节点 | **第一层折叠代理（`mcp-diet` / `mcp-compressor`）+ `Terse` 无损压缩** |
| 团队共享远程 HTTP/SSE 网关，或混挂未知第三方 MCP 插件 | **`Atlassian mcp-compressor`**（HTTP/OAuth）或 **`mcpproxy-go`**（TPA 隔离） |

---

## 六、高频问答（FAQ）

### 1. 为什么仅仅 3 个蓝图工具就占了 `unreal-engine-mcp` 37.7% 的原始 Token？
`set_blueprint_variable_properties`（`1,888` raw）、`add_node`（`1,277` raw）与 `set_node_property`（`1,209` raw）在描述字段里内嵌了数千字符的内部 QA 状态标记（`✅ PASS` / `⚠️ NOT returned`）、`K2Node` 分类手册与多段代码范例，三者合计高达 `4,374` tokens（占 `11,588` 的 `37.7%`）。

### 2. 折叠了第一层 Schema 之后，为什么查一张 UE5 蓝图还是会挤爆上下文？
因为 `read_blueprint_content` 的 5 个开关和 `analyze_blueprint_graph` 的 3 个追踪开关全部默认 `true`，单次调用就会把完整事件图节点和引脚连接数组吐进对话历史。必须配合显式关闭无关布尔参数，并在返回链路叠加 **Terse** 或 `hardfence` 的 `16KB` 截断上限。

### 3. Unreal Engine MCP 和 Unity MCP、Blender MCP 相比体量如何？
在第一层原始 Schema 体积上，`unreal-engine`（**11,588** tok / 43 工具）居于 [Blender MCP](../tools/blender.md)（**5,551** tok / 26 工具）与 [Unity MCP](../tools/unity.md)（**32,856** tok / 50 工具）之间；经过 `hardfence mcp-diet` 折叠后，三者均收敛为统一的 **387 tokens/轮**。

### 4. 用 `uvx hardfence mcp-audit` 审计 Unreal MCP 时需要打开 UE5 编辑器吗？
若你的本地配置直接拉起 `unreal_mcp_server_advanced.py` 并在启动阶段就完成工具注册，审计命令无需等待编辑器即可读取 `tools/list`；若你使用的服务端改版需连接 UE5 Socket 后才动态注册工具，则需先启动对应项目编辑器。

---

## 相关阅读与内链导航
- [50 个 MCP 工具实测总表（旗舰总集）](../roundups/50-mcp-token-benchmark.md)
- [视频与创意设计 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token 评测](../tools/unity.md)
- [Blender MCP Token 评测](../tools/blender.md)
- [After Effects MCP Token 评测](../tools/after-effects.md)
- [简体中文评测索引](../index.md)
