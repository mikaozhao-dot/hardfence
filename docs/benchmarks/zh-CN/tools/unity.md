[English](../../en/tools/unity.md)

# Unity MCP（`CoplayDev/unity-mcp`）Token 消耗深度评测：50 个巨型动作工具、446 处 `anyOf` 包装与第二层场景陷阱

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`；GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。为保证评测的客观实用性，下文对所有 6 套方案均如实列出优势与真实局限，对 `hardfence` 自身短板亦不回避，并附上可纯离线本地复现的审计命令 `uvx hardfence mcp-audit`。

通过 MCP 让 Claude Code、Cursor、Codex CLI 或 Antigravity 直接操控 Unity 编辑器，已经能跑通场景检视、URP/HDRP 体积光调节、物理碰撞矩阵配置、UI Toolkit 排版乃至与 Blender 跨软件联动建模。但接入 [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) 的工程团队很快会发现一个反直觉现象：**哪怕把上百个接口合并成了 50 个工具，常规 Schema 精简依然几乎砍不动它的首轮体积。**

按源码提取核验，这 **50 个工具**每轮冷启动固定占用 **32,856 raw tokens**（单工具均值 **657 tokens**）；即使执行保留契约的 Schema 压缩（minification），体积仍高达 **22,309 tokens（保留率高达 `67.9%`）**。要真正控制账单，必须看透 Pydantic/FastMCP 序列化带来的深层嵌套结构，以及 `batch_execute`、`mcpforunity://` 资源 URI 与截图/层级树返回体背后的两层成本机制。

---

## 一、数据来源边界与核心实测指标

| 指标维度 | 核验数值 / 来源说明 |
| :--- | :--- |
| **数据来源标注** | **公开仓库实查估算**（`public_repo_extracted`） |
| **证据引用（`evidence_ref`）** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp)（`beta` 分支，commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`，`Server/src/services/tools/*.py`） |
| **暴露工具数（`tool_count`）** | **50 个工具** |
| **原始 Schema 开销（`raw_tokens`）** | **32,856 tokens/轮**（单工具均值 **657 tokens**） |
| **压缩后 Schema（`minified_tokens`）** | **22,309 tokens**（占原始体积 **`67.9%`**，仅削减 `32.1%`） |
| **按需折叠后（`hardfence mcp-diet`）** | **387 tokens/轮**（较原始体积 **`-98.8%`**） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`（冗长说明）、`Deep schemas`（深层嵌套）、`Redundant enums`（冗余枚举） |
| **Token 统一估算公式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **核验边界说明**：本文中的 `unity` 数据属于**公开仓库实查估算**，直接从上述固定 commit 的工具源码提取完整 JSON Schema 后计算得出，区别于本机直接探测运行中进程的「本机实测」。

在真实的多工具工作站里，Unity 往往不是独自运行的。在我们日常 5 项常驻基准测试中（`davinci-resolve` 37 工具 / `39,780` tok、`libtv` 70 工具 / `38,413` tok、`chrome-devtools` 33 工具 / `9,165` tok、`editroom` 44 工具 / `8,502` tok、`gbrain` 9 工具 / `3,471` tok），**193 个工具合计已占用 99,331 tok/轮**（开启 `hardfence mcp-diet` 后折叠为 **387 tok/轮，降幅 `-99.6%`**）；若再叠加上 `comfy-mcp`（**39 工具 ≈ 19,341 tok/轮**，v0.10.0 本机实探约 `17,510` tok）与 Unity MCP 的 `32,856` tok，未发送任何业务指令前上下文就已经过半。

---

## 二、第一层成本拆解：为什么合并成 50 个“巨型工具”依然高达 32,856 Token？

`CoplayDev/unity-mcp` 为了防止工具数量破百，采用了典型的 **Action 分发式巨型工具（Mega-Tool）**架构——把同一子系统的十几种操作塞进单个工具的 `action` 枚举与可选参数里。但实查其 Top 5 重型工具后可以看到，这种聚合只是把“工具数量膨胀”转移成了“单工具参数联合体膨胀”：

| 排名 | 工具名 | 原始 Token | 压缩后 Token | 保留比例 | 核心膨胀成因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2,332** | **2,162** | `92.7%` | 53 个属性字段、**52 个 `anyOf[..., null]` 可空包装**、21 项 `action` 枚举，顶部描述仅 501 字符 |
| 2 | `manage_ui` | **2,081** | **1,246** | `59.9%` | 30 个属性、**29 处 `anyOf`**、14 项 `action` 枚举及 1,469 字符 UI Toolkit 工作流说明 |
| 3 | `manage_graphics` | **1,928** | **1,549** | `80.3%` | 42 个属性、**41 处 `anyOf`**，覆盖 URP/HDRP 体积光、烘焙、天空盒与渲染统计 |
| 4 | `manage_camera` | **1,721** | **903** | `52.5%` | 19 个属性、**18 处 `anyOf`**、2,200 字符 Cinemachine 与多视角截图指南 |
| 5 | `blender_bridge` | **1,592** | **880** | `55.3%` | 20 个属性、**19 处 `anyOf`**、10 项 `action` 枚举与 2,145 字符 Blender Socket 联动说明 |

最典型的信号来自排名第一的 `manage_physics`：它的顶部说明文字本来就不算长，经过 Schema 压缩去除了冗长散文后，仍剩下 **2,162 tokens（保留了 `92.7%`，仅省下 7.3%）**。整套 50 个工具的 Schema 中一共包含 **446 处 `anyOf` 联合类型包装**（仅 `manage_physics`、`manage_graphics`、`manage_ui`、`manage_gameobject`、`blender_bridge`、`manage_camera` 六个工具就占了近两百处）。

根源在于 Python FastMCP/Pydantic 会把所有 `Optional[T]` 字段序列化为 `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}`。只要压缩器必须保留参数契约（键名、类型联合、枚举值与深度 2 的简短参数提示），`22,309` tokens（`67.9%`）的结构骨架就完全压不掉。因此对于 Unity MCP，**静态精简字段描述收效甚微，必须通过按需检索折叠（如 BM25 折叠至 `387` tok/轮，降幅 `-98.8%`）把未用到的巨型工具移出首轮前缀**。

另外值得一提的是 `blender_bridge`（`1,592` raw tokens）：它直接通过本地 Socket（`127.0.0.1:9876`）让 Unity 与运行中的 BlenderMCP 插件通信，支持从 Blender 导出 GLB/FBX、自动生成 AnimatorController 以及输出左右对比截图——如果你同时挂载两套工具，可参考我们的 [Blender MCP 评测](../tools/blender.md)。

---

## 三、第二层成本拆解：Unity MCP 做对了什么？哪些返回体仍会挤爆上下文？

客观而言，`CoplayDev/unity-mcp` 在协议设计上已经主动内置了三项非常优秀的第二层减负机制：

1. **`batch_execute`（`324` raw tokens）**：支持把创建多个对象、批量挂载组件等操作打包进单次 `commands[]` 调用（支持 `parallel`、`fail_fast`、`max_parallelism`），官方文档实测相比逐条调用可将往返延迟与历史重播成本降低 **10–100 倍**。
2. **`find_gameobjects` 分页仅返回 ID（`353` raw tokens）**：默认按 `page_size=50` 和 `cursor` 只返回轻量实例 ID，不直接倾倒全量组件树。
3. **`mcpforunity://` 资源 URI 按需读取**：把详细对象检视拆分到 `mcpforunity://editor/state`、`mcpforunity://path/Assets/...`、`mcpforunity://scene/gameobject/{id}`、`.../components` 等 MCP Resource 中；同时 `manage_scene` 提供 `max_nodes`、`max_depth`、`max_children_per_node` 与分页参数。

即便如此，实战中仍有四类 **第二层（`tools/call`）返回体陷阱** 容易导致上下文滚雪球：

- **`manage_camera` 环绕与网格截图**：开启 `include_image=true` 执行 `batch='surround'`（6 角度）或 `'orbit'` 网格拍照时，多张 base64 图像会直接灌入对话历史。
- **`manage_ui` 的 `render_ui` 与 `get_visual_tree`**：高频拉取 UI Toolkit 完整视觉树或 base64 PNG 渲染图会迅速拉高单轮重播体积。
- **未收紧深度参数的 `manage_scene(action='get_hierarchy')`**：在复杂工程场景里一旦放宽 `max_depth` 或 `max_nodes`，单次返回就是数万字符嵌套 JSON。
- **`manage_profiler` 性能与内存快照**：帧剖析器与内存对象清单包含大量重复键名数组，适合配合压缩或严格截断上限。

---

## 四、6 套主流 MCP 省 Token 方案公平横评

| 方案名称 | 核心治理层级 | 支持客户端与传输协议 | 实测 / 公开节省幅度 | 真实短板与前置门槛 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一层：Schema | 仅 Anthropic API 与 Claude Code | 初始省约 **~85%**（服务端正则/BM25 按需展开） | 绑定 Claude 生态，无法带到 Cursor / Codex / Antigravity；不压缩第二层大 JSON 返回 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`，Apache-2.0） | 第一层 + 可选超长截断 | 全客户端（`stdio`、`streamable-http`、`sse`、OAuth） | 初始省 **70%–97%**（`get_tool_schema` + `invoke_tool`；可选 `--shrinkfit` >20k 字符） | 依赖编译态 Rust/PyO3/napi-rs 原生二进制；无离线会话缓存失效尸检功能 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第一层 + 安全隔离 | 全客户端（`stdio`、`streamable-http`、`sse`） | BM25 按需检索 + 工具投毒攻击（TPA）隔离与 SARIF 扫描 | 常驻 Go 守护进程、Web UI 与审批流对个人开发者偏重；不做第二层无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 工作区级物理隔离 | 全客户端（`stdio`、`streamable-http`、`sse`） | 通过 Web GUI 拆分 Unity 专属 Workspace，消除跨领域闲置工具 | 需运行 Docker / Node.js 与数据库；同一工作区内部不做每轮自动折叠；上游 README 提示维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`，MIT） | **第二层：返回体** | 任意 `stdio` 客户端（可串联叠加） | 结构化 JSON 无损压缩 **40%–80%+**（GitHub API 实测省 `59.1%`） | **完全不折叠第一层 Schema**——单挂 Terse 时 Unity 的 32,856 tok 首轮基础税一分不少 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`，MIT，`v1.1.3`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | 任意 `stdio` MCP 客户端 | **`32,856 → 387` tok/轮（`-98.8%`）**，`<0.2ms` BM25 + `16KB` 护栏 + 离线尸检 | **目前仅支持本地 `stdio`**（无 Web UI、无远程 HTTP/OAuth）；硬性要求 **Python >=3.11**；超长返回体做 `16KB` 硬截断而非 Terse 无损编码 |

---

## 五、60 秒本地自测与场景选型建议

无需修改现有配置，直接在本地终端运行只读审计命令（0 联网、不上传任何项目路径或密钥）：

```bash
# 1. 扫描本机 Unity 及其他常驻 stdio MCP 的首轮 Schema 真实账单
uvx hardfence mcp-audit

# 2. 复盘过去 7 天历史会话：定位钱是烧在缓存失效雪崩还是大 JSON 重播
uvx hardfence autopsy --days 7
```

| 你的 Unity 实际工作流 | 推荐选型组合 |
| :--- | :--- |
| 100% 仅用 Claude Code / Anthropic API，拒绝装任何本地代理 | **Anthropic 原生 `defer_loading: true`** |
| 混用 Cursor / Claude Code / Codex / Antigravity 的本地 `stdio` 工作站 | **`hardfence`**（`387` tok/轮 + `16KB` 截断 + `token-autopsy`）或 **`mcp-compressor`** |
| 需要连接远程 Streamable HTTP / SSE 网关或挂载第三方未知社区插件 | **`Atlassian mcp-compressor`**（HTTP/OAuth）或 **`mcpproxy-go`**（TPA 安全隔离） |
| 高频拉取深层场景层级、Profiler 快照等大体积 JSON 树 | **第一层折叠代理 + `Terse` 无损压缩**，并优先使用 `batch_execute` 与 `mcpforunity://` URI |

---

## 六、高频问答（FAQ）

### 1. 为什么 `CoplayDev/unity-mcp` 明明合并成了 50 个工具，压缩后还剩 22,309 Token？
因为 50 个巨型工具里塞进了 **446 处 `anyOf[..., null]`** 可空类型包装与大量枚举参数（仅 `manage_physics` 就有 53 个属性和 52 处 `anyOf`）。精简散文描述保留了参数类型骨架，只能砍掉 `32.1%`；必须通过 BM25 按需折叠（`387` tok/轮，`-98.8%`）才能彻底消除冷启动税。

### 2. 套上 `mcp-diet` 或 `mcp-compressor` 后，Unity 的 `batch_execute` 和 `mcpforunity://` 还能正常用吗？
可以。折叠代理仅把 `tools/list` 暴露面收敛为极简元工具；当模型通过 `mcp_discover` 召回 `batch_execute` 或 `find_gameobjects` 后，参数会原样透传给 Unity MCP，且 `mcpforunity://scene/gameobject/{id}` 资源读取通道保持完整。

### 3. 在 Unity MCP 场景下，`Terse` 和 `hardfence` 该选谁？
两者解决不同层级的问题：若首轮 **32,856 tokens** 的静态 Schema 税与缓存失效是主因，先上 `hardfence mcp-diet`（或 `mcp-compressor`）将其压到 `387` tok/轮；如果你经常需要让模型无损阅读上万字节的 Profiler 或层级 JSON 且不希望被 `16KB` 硬截断，可以把 **Terse** 串联在折叠代理下游。

### 4. Unity MCP 和 Unreal Engine MCP 的 Token 胃口差距有多大？
`CoplayDev/unity-mcp` 的首轮 Schema 体积（**32,856 tokens** / 50 工具）几乎是 `flopperam/unreal-engine-mcp`（**11,588 tokens** / 43 工具）的 **2.8 倍**，且 Unity 压缩后保留率（`67.9%`）显著高于 Unreal（`53.4%`）。详细对比可查看 [Unreal Engine MCP 评测](../tools/unreal-engine.md)。

---

## 相关阅读与内链导航
- [50 个 MCP 工具实测总表（旗舰总集）](../roundups/50-mcp-token-benchmark.md)
- [视频与创意设计 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- [Unreal Engine MCP Token 评测](../tools/unreal-engine.md)
- [Blender MCP Token 评测](../tools/blender.md)
- [Figma MCP Token 评测](../tools/figma.md)
- [简体中文评测索引](../index.md)
